#!/usr/bin/env python3
"""Lichee Pi 4A 软路由状态面板（LuCI 风格，只读，默认端口 2018）。

数据来源全部在本机采集：
- /proc/stat, /proc/meminfo, /proc/net/dev, /proc/<pid>/status, /sys/class/thermal, /sys/class/hwmon
- dnsmasq leases, hostapd_cli status/all_sta/sta, ip neigh, /proc/net/nf_conntrack
- v2rayA core StatsService（v2raya_core api statsquery --server=127.0.0.1:35729），只做直连/代理聚合
"""
from __future__ import annotations

import argparse
import base64
import copy
import glob
import hmac
import ipaddress
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INDEX_HTML = BASE_DIR / "index.html"
CONFIG_HTML = BASE_DIR / "config.html"

HOSTAPD_CLI = "/usr/sbin/hostapd_cli"
V2RAYA_CORE = "/usr/bin/v2raya_core"
LEASES_FILE = "/var/lib/misc/dnsmasq.leases"

LUCI_CONF_DIR = Path("/etc/luci-lite")
AUTH_FILE = LUCI_CONF_DIR / "admin_password"
PF_JSON = LUCI_CONF_DIR / "port-forwards.json"
PF_NFT = Path("/etc/nftables.d/port-forwards.nft")
DNSMASQ_CONF = Path("/etc/dnsmasq-lan.conf")
NFT_BASE_CONF = Path("/etc/nftables.conf")
HOSTAPD_CONF = Path("/etc/hostapd/lan.conf")
DEFAULTS_JSON = LUCI_CONF_DIR / "defaults.json"
NFT_CMD = shutil.which("nft") or "/usr/sbin/nft"
SERVICE_CMD = shutil.which("service") or "/usr/sbin/service"
NMCLI_CMD = shutil.which("nmcli") or "/usr/bin/nmcli"
PING_CMD = shutil.which("ping") or "/usr/bin/ping"
FORBIDDEN_WAN_PORTS = {22, 53, 67, 68, 2017, 2018, 52345, 52353, 20170, 20171, 20172}

IFACE_ROLES = [
    ("end1", "WAN（上游）"),
    ("br0", "LAN（网桥）"),
    ("wlan0", "WiFi AP"),
    ("end0", "LAN 口"),
]

STATE: dict = {}
STATE_LOCK = threading.Lock()


# --------------------------------------------------------------------------- #
# 基础读取工具
# --------------------------------------------------------------------------- #
def read_text(path: str, default: str = "") -> str:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace").strip()
    except Exception:
        return default


def read_int(path: str, default=None):
    txt = read_text(path, "")
    try:
        return int(float(txt))
    except Exception:
        return default


def run_cmd(args: list[str], timeout: float = 2.0) -> str:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


def parse_kv(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def pfloat(value):
    try:
        return float(value)
    except Exception:
        return None


def norm_rate(value):
    """hostapd_cli 的 bitrate 可能是 Mbps / kbps / bps，做量级归一化到 Mbps。"""
    if value is None:
        return None
    if value > 10000:
        value = value / 1_000_000
    elif value > 1000:
        value = value / 1000
    return round(value, 1)


# --------------------------------------------------------------------------- #
# 系统 / 内存 / 存储 / 温度 / 风扇
# --------------------------------------------------------------------------- #
def read_cpu_stat():
    result = {}
    for ln in read_text("/proc/stat").splitlines():
        if not ln.startswith("cpu"):
            continue
        parts = ln.split()
        vals = [int(x) for x in parts[1:]]
        while len(vals) < 8:
            vals.append(0)
        idle_all = vals[3] + vals[4]
        total = sum(vals[:8])
        result[parts[0]] = (total, idle_all)
    return result


def compute_cpu(prev, cur):
    def pct(a, b):
        dt = b[0] - a[0]
        di = b[1] - a[1]
        if dt <= 0:
            return 0.0
        return round(max(0.0, min(100.0, (dt - di) * 100.0 / dt)), 1)

    overall = pct(prev["cpu"], cur["cpu"]) if ("cpu" in prev and "cpu" in cur) else 0.0
    cores = []
    for k in sorted(k for k in cur if k != "cpu"):
        cores.append(pct(prev.get(k, cur[k]), cur[k]))
    return overall, cores


def read_memory():
    info = {}
    for line in read_text("/proc/meminfo").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            try:
                info[k.strip()] = int(v.strip().split()[0]) * 1024
            except Exception:
                pass
    total = info.get("MemTotal", 0)
    avail = info.get("MemAvailable", 0)
    cached = info.get("Cached", 0) + info.get("Buffers", 0) + info.get("SReclaimable", 0)
    swap_total = info.get("SwapTotal", 0)
    return {
        "total": total,
        "used": max(0, total - avail),
        "available": avail,
        "cached": cached,
        "buffers": info.get("Buffers", 0),
        "swap_total": swap_total,
        "swap_used": max(0, swap_total - info.get("SwapFree", 0)),
    }


def read_storage():
    out = {}
    for key, path in (("root", "/"), ("boot", "/boot")):
        try:
            st = os.statvfs(path)
            total = st.f_blocks * st.f_frsize
            free = st.f_bavail * st.f_frsize
            used = max(0, total - free)
            out[key] = {
                "path": path,
                "total": total,
                "used": used,
                "available": free,
                "percent": round(used * 100.0 / total, 1) if total else 0.0,
            }
        except Exception:
            out[key] = {"path": path, "total": 0, "used": 0, "available": 0, "percent": 0}
    return out


def read_temps():
    temps = {}
    for z in sorted(glob.glob("/sys/class/thermal/thermal_zone*")):
        name = read_text(z + "/type", os.path.basename(z))
        val = read_int(z + "/temp")
        if val is not None:
            temps[name] = round(val / 1000.0, 1)
    return temps


def read_fan():
    pwm = enable = None
    for hw in glob.glob("/sys/class/hwmon/hwmon*"):
        if read_text(hw + "/name") == "pwmfan":
            pwm = read_int(hw + "/pwm1")
            enable = read_int(hw + "/pwm1_enable")
    rpm = None
    for hw in glob.glob("/sys/class/hwmon/hwmon*"):
        for f in glob.glob(hw + "/fan*_input"):
            v = read_int(f)
            if v is not None:
                rpm = v
                break
    state = max_state = None
    for cd in glob.glob("/sys/class/thermal/cooling_device*"):
        if read_text(cd + "/type") == "pwm-fan":
            state = read_int(cd + "/cur_state")
            max_state = read_int(cd + "/max_state")
            break
    percent = round(pwm * 100.0 / 255.0) if pwm is not None else None
    return {
        "pwm": pwm,
        "pwm_max": 255,
        "enable": enable,
        "percent": percent,
        "rpm": rpm,
        "state": state,
        "max_state": max_state,
    }


# --------------------------------------------------------------------------- #
# 网络
# --------------------------------------------------------------------------- #
def read_netdev():
    out = {}
    lines = read_text("/proc/net/dev").splitlines()
    for line in lines[2:]:
        if ":" not in line:
            continue
        name, rest = line.split(":", 1)
        name = name.strip()
        f = rest.split()
        if len(f) < 16:
            continue
        out[name] = {"rx_bytes": int(f[0]), "tx_bytes": int(f[8])}
    return out


def read_ip_info():
    addrs = {}
    out = run_cmd(["ip", "-j", "-4", "addr", "show"])
    try:
        for link in json.loads(out):
            name = link.get("ifname")
            lst = []
            for a in link.get("addr_info", []):
                if a.get("family") == "inet":
                    lst.append("%s/%s" % (a.get("local"), a.get("prefixlen")))
            if name:
                addrs[name] = ",".join(lst)
    except Exception:
        pass
    gw = ""
    rt = run_cmd(["ip", "route", "show", "default"])
    m = re.search(r"\bvia\s+(\S+)", rt)
    if m:
        gw = m.group(1)
    return addrs, gw


def collect_interfaces(rates: dict, addrs: dict, gateway: str):
    ifaces = []
    for name, role in IFACE_ROLES:
        state = read_text("/sys/class/net/" + name + "/operstate", "unknown")
        speed = read_int("/sys/class/net/" + name + "/speed")
        mac = read_text("/sys/class/net/" + name + "/address", "")
        r = rates.get(name, {})
        ifaces.append({
            "name": name,
            "role": role,
            "operstate": state,
            "speed": speed,
            "mac": mac,
            "ipv4": addrs.get(name, ""),
            "rx_bps": r.get("rx_bps", 0),
            "tx_bps": r.get("tx_bps", 0),
            "rx_bytes": r.get("rx_bytes", 0),
            "tx_bytes": r.get("tx_bytes", 0),
        })
    return ifaces, gateway


# --------------------------------------------------------------------------- #
# 客户端 / 无线 / conntrack
# --------------------------------------------------------------------------- #
def read_leases(now: float) -> list[dict]:
    leases = []
    for line in read_text(LEASES_FILE).splitlines():
        p = line.split()
        if len(p) < 4:
            continue
        try:
            exp = int(p[0])
        except Exception:
            continue
        leases.append({
            "mac": p[1].lower(),
            "ip": p[2],
            "hostname": "" if p[3] == "*" else p[3],
            "expires_in": max(0, exp - int(now)),
        })
    return leases


def read_neighbors() -> dict:
    out = {}
    for line in run_cmd(["ip", "neigh", "show", "dev", "br0"]).splitlines():
        p = line.split()
        if len(p) >= 5 and p[1] == "lladdr":
            out[p[0]] = {"mac": p[2].lower(), "state": p[-1]}
    return out


def read_conntrack(lan_net_str=None):
    total = 0
    per_ip: dict[str, int] = {}
    try:
        net = ipaddress.ip_network(lan_net_str, strict=False) if lan_net_str else ipaddress.ip_network("10.171.172.0/24")
    except Exception:
        net = ipaddress.ip_network("10.171.172.0/24")
    try:
        with open("/proc/net/nf_conntrack", "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.search(r"\bsrc=(\d{1,3}(?:\.\d{1,3}){3})\b", line)
                if not m:
                    continue
                try:
                    ip_obj = ipaddress.ip_address(m.group(1))
                except Exception:
                    continue
                if ip_obj not in net:
                    continue
                ip = m.group(1)
                per_ip[ip] = per_ip.get(ip, 0) + 1
                total += 1
    except Exception:
        pass
    return total, per_ip


def read_int_value(v):
    try:
        return int(float(v))
    except Exception:
        return None


def collect_wifi(leases: list[dict]) -> dict:
    by_mac = {x["mac"]: x for x in leases}
    st = parse_kv(run_cmd([HOSTAPD_CLI, "-i", "wlan0", "status"]))
    all_sta = run_cmd([HOSTAPD_CLI, "-i", "wlan0", "all_sta"])
    macs = []
    for ln in all_sta.splitlines():
        s = ln.strip()
        if re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", s):
            macs.append(s.lower())
    stations = []
    for mac in macs:
        info = parse_kv(run_cmd([HOSTAPD_CLI, "-i", "wlan0", "sta", mac]))
        lease = by_mac.get(mac)
        stations.append({
            "mac": mac,
            "hostname": lease["hostname"] if lease else "",
            "ip": lease["ip"] if lease else "",
            "signal": pfloat(info.get("signal")),
            "noise": pfloat(info.get("noise")),
            "rx_bitrate": norm_rate(pfloat(info.get("rx_bitrate"))),
            "tx_bitrate": norm_rate(pfloat(info.get("tx_bitrate"))),
            "connected_time": pfloat(info.get("connected_time")),
            "rx_bytes": pfloat(info.get("rx_bytes")),
            "tx_bytes": pfloat(info.get("tx_bytes")),
        })
    freq = read_int_value(st.get("freq"))
    channel = read_int_value(st.get("channel"))
    return {
        "state": st.get("state", "UNKNOWN"),
        "ssid": st.get("ssid[0]", ""),
        "bssid": st.get("bssid[0]", ""),
        "freq": freq,
        "channel": channel,
        "encryption": "WPA2-PSK (CCMP)",
        "radio": "Realtek RTL8723DS (802.11n, 2.4GHz)",
        "associations": len(stations),
        "stations": stations,
    }


def ping_clients(leases: list[dict]) -> dict:
    """对租约 IP 做一次轻量 ICMP 探测，用于判断在线状态（每 15 秒一次）。"""
    result = {}
    for ls in leases:
        ip = ls.get("ip")
        if not ip:
            continue
        try:
            r = subprocess.run(
                ["/usr/bin/ping", "-c", "1", "-W", "1", "-I", "br0", ip],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2.0,
            )
            result[ip] = (r.returncode == 0)
        except Exception:
            result[ip] = False
    return result


def build_clients(leases: list[dict], neighbors: dict, wifi: dict, conn_per_ip: dict, pings: dict | None = None):
    pings = pings or {}
    wifi_by_mac = {x["mac"]: x for x in wifi.get("stations", [])}
    online_states = {"REACHABLE", "DELAY", "PROBE", "PERMANENT", "STALE"}
    clients = []
    for ls in leases:
        mac = ls["mac"]
        st = wifi_by_mac.get(mac)
        nb = neighbors.get(ls["ip"], {})
        pinged = pings.get(ls["ip"])
        online = bool(st) or pinged is True or nb.get("state") in online_states
        if st:
            kind = "WiFi"
        elif pinged is True or nb:
            kind = "有线"
        else:
            kind = "未知"
        clients.append({
            "hostname": ls["hostname"] or "未命名设备",
            "ip": ls["ip"],
            "mac": mac,
            "expires_in": ls["expires_in"],
            "kind": kind,
            "online": online,
            "ping": pinged,
            "neighbor": nb.get("state", ""),
            "signal": st.get("signal") if st else None,
            "rx_bitrate": st.get("rx_bitrate") if st else None,
            "tx_bitrate": st.get("tx_bitrate") if st else None,
            "conns": conn_per_ip.get(ls["ip"], 0),
        })
    clients.sort(key=lambda x: tuple(int(p) for p in re.findall(r"\d+", x["ip"])))
    return clients


# --------------------------------------------------------------------------- #
# v2rayA 统计（通过本地 core StatsService 聚合，仅暴露 direct / proxy 两组）
# --------------------------------------------------------------------------- #
def find_pid(comm: str):
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                if Path("/proc/%s/comm" % d).read_text().strip() == comm:
                    return int(d)
            except Exception:
                pass
    return None


def proc_info(pid):
    if not pid:
        return None
    try:
        status = Path("/proc/%d/status" % pid).read_text()
        m = re.search(r"^VmRSS:\s+(\d+)\s+kB", status, re.M)
        rss = int(m.group(1)) * 1024 if m else None
        stat = Path("/proc/%d/stat" % pid).read_text()
        rest = stat.rsplit(")", 1)[1].split()
        start_ticks = float(rest[19])
        uptime = float(read_text("/proc/uptime").split()[0])
        elapsed = max(0.0, uptime - start_ticks / os.sysconf("SC_CLK_TCK"))
        return {"pid": pid, "rss": rss, "uptime": round(elapsed)}
    except Exception:
        return None


def query_v2_stats():
    try:
        out = subprocess.check_output(
            [V2RAYA_CORE, "api", "statsquery", "--server=127.0.0.1:35729"],
            timeout=3, text=True, stderr=subprocess.DEVNULL,
        )
        data = json.loads(out)
    except Exception:
        return None
    direct = {"up": 0, "down": 0}
    proxy = {"up": 0, "down": 0}
    for item in data.get("stat", []):
        name = item.get("name", "")
        try:
            value = int(item.get("value", 0))
        except Exception:
            continue
        p = name.split(">>>")
        if len(p) >= 4 and p[0] == "outbound" and p[2] == "traffic" and p[3] in ("uplink", "downlink"):
            d = "up" if p[3] == "uplink" else "down"
            tag = p[1]
            if tag == "direct":
                direct[d] += value
            elif tag in ("block", "dns-out", "api-out"):
                continue
            else:
                proxy[d] += value
    return {"direct": direct, "proxy": proxy}


# --------------------------------------------------------------------------- #
# 采样线程
# --------------------------------------------------------------------------- #
class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.prev_cpu = read_cpu_stat()
        self.prev_net = read_netdev()
        self.prev_t = time.time()
        self.tick_n = 0
        self.slow_cache = {
            "wifi": {"state": "UNKNOWN", "ssid": "", "bssid": "", "associations": 0, "stations": []},
            "leases": [], "neighbors": {}, "addrs": {}, "gateway": "",
            "conn_total": 0, "conn_per_ip": {}, "pings": {},
        }
        self.v2_prev = None
        self.v2_prev_t = None
        self.v2 = {
            "core_running": False, "core_pid": None, "core_rss": None, "core_uptime": None,
            "panel_running": False, "panel_pid": None, "panel_rss": None,
            "stats_ok": False, "error": None,
            "proxy": {"rx_bps": 0, "tx_bps": 0, "rx_total": 0, "tx_total": 0},
            "direct": {"rx_bps": 0, "tx_bps": 0, "rx_total": 0, "tx_total": 0},
        }

    def poll_v2(self, now):
        cur = query_v2_stats()
        if cur is None:
            self.v2["stats_ok"] = False
            self.v2["error"] = "v2rayA core 统计接口不可用"
        else:
            self.v2["stats_ok"] = True
            self.v2["error"] = None
            if self.v2_prev is not None:
                dt = now - self.v2_prev_t
                if dt > 0:
                    for grp in ("proxy", "direct"):
                        for k, out_key in (("up", "tx_bps"), ("down", "rx_bps")):
                            newv = cur[grp][k]
                            oldv = self.v2_prev[grp][k]
                            bps = (newv - oldv) * 8.0 / dt if newv >= oldv else 0.0
                            self.v2[grp][out_key] = round(max(0.0, bps), 0)
            for grp in ("proxy", "direct"):
                self.v2[grp]["rx_total"] = cur[grp]["down"]
                self.v2[grp]["tx_total"] = cur[grp]["up"]
            self.v2_prev = cur
            self.v2_prev_t = now
        core_pid = find_pid("v2raya_core")
        panel_pid = find_pid("v2raya")
        ci = proc_info(core_pid) if core_pid else None
        pi = proc_info(panel_pid) if panel_pid else None
        self.v2["core_running"] = core_pid is not None
        self.v2["core_pid"] = core_pid
        self.v2["core_rss"] = ci["rss"] if ci else None
        self.v2["core_uptime"] = ci["uptime"] if ci else None
        self.v2["panel_running"] = panel_pid is not None
        self.v2["panel_pid"] = panel_pid
        self.v2["panel_rss"] = pi["rss"] if pi else None

    def tick(self):
        now = time.time()
        dt = max(now - self.prev_t, 0.001)

        cpu = read_cpu_stat()
        cpu_pct, cpu_cores = compute_cpu(self.prev_cpu, cpu)
        self.prev_cpu = cpu

        net = read_netdev()
        rates = {}
        for name in (n for n, _ in IFACE_ROLES):
            cur = net.get(name)
            prev = self.prev_net.get(name)
            if cur and prev:
                rx = max(0, cur["rx_bytes"] - prev["rx_bytes"])
                tx = max(0, cur["tx_bytes"] - prev["tx_bytes"])
                rates[name] = {
                    "rx_bps": round(rx / dt, 0),
                    "tx_bps": round(tx / dt, 0),
                    "rx_bytes": cur["rx_bytes"],
                    "tx_bytes": cur["tx_bytes"],
                }
            elif cur:
                rates[name] = {"rx_bps": 0, "tx_bps": 0, "rx_bytes": cur["rx_bytes"], "tx_bytes": cur["tx_bytes"]}
        self.prev_net = net
        self.prev_t = now
        self.tick_n += 1

        if self.tick_n == 1 or self.tick_n % 3 == 0:
            leases = read_leases(now)
            neighbors = read_neighbors()
            wifi = collect_wifi(leases)
            addrs, gw = read_ip_info()
            lan_net = None
            br0_addr = addrs.get("br0", "")
            try:
                if br0_addr:
                    lan_net = str(ipaddress.ip_interface(br0_addr).network)
            except Exception:
                lan_net = None
            conn_total, conn_per_ip = read_conntrack(lan_net)
            if self.tick_n == 3 or self.tick_n % 15 == 0:
                pings = ping_clients(leases)
            else:
                pings = self.slow_cache.get("pings", {})
            self.slow_cache = {
                "wifi": wifi, "leases": leases, "neighbors": neighbors,
                "addrs": addrs, "gateway": gw, "conn_total": conn_total,
                "conn_per_ip": conn_per_ip, "pings": pings,
            }
        if self.tick_n == 1 or self.tick_n % 2 == 0:
            self.poll_v2(now)

        slow = self.slow_cache
        leases = slow["leases"]
        wifi = slow["wifi"]
        clients = build_clients(leases, slow["neighbors"], wifi, slow["conn_per_ip"], slow.get("pings"))
        ifaces, gateway = collect_interfaces(rates, slow["addrs"], slow["gateway"])

        try:
            uptime = float(read_text("/proc/uptime").split()[0])
        except Exception:
            uptime = 0

        with STATE_LOCK:
            old_storage = STATE.get("storage")
            state = {
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "system": {
                    "hostname": socket.gethostname(),
                    "model": read_text("/proc/device-tree/model", "Sipeed Lichee Pi 4A").replace("\x00", ""),
                    "arch": platform.machine(),
                    "os": "Debian 13 (trixie) · revyos",
                    "kernel": platform.release(),
                    "uptime": round(uptime),
                    "load": [float(x) for x in read_text("/proc/loadavg").split()[:3]],
                    "cpu_percent": cpu_pct,
                    "cpu_cores": cpu_cores,
                    "cpu_count": len(cpu_cores) or os.cpu_count() or 4,
                    "temps": read_temps(),
                    "fan": read_fan(),
                },
                "memory": read_memory(),
                "storage": old_storage if (self.tick_n % 5 != 1 and old_storage) else read_storage(),
                "network": {
                    "ifaces": ifaces,
                    "gateway": gateway,
                    "conntrack_total": slow["conn_total"],
                },
                "v2raya": copy.deepcopy(self.v2),
                "wifi": wifi,
                "clients": clients,
            }
            STATE.clear()
            STATE.update(state)

    def run(self):
        while True:
            try:
                self.tick()
            except Exception as e:
                print("sampler error:", repr(e), file=sys.stderr, flush=True)
            time.sleep(1)


# --------------------------------------------------------------------------- #
# 配置管理（LAN / DHCP / 端口转发，供 2018 面板“网络设置”使用）
# --------------------------------------------------------------------------- #
def atomic_write(path: Path, text: str, mode: int = 0o644):
    tmp = path.with_name(path.name + ".luci-tmp")
    tmp.write_text(text, encoding="utf-8")
    os.chmod(tmp, mode)
    os.replace(tmp, path)


def prefix_from_mask(mask) -> int:
    s = str(mask).strip().lstrip("/")
    if s.isdigit():
        p = int(s)
    else:
        p = ipaddress.IPv4Network("0.0.0.0/" + s).prefixlen
    if not 8 <= p <= 30:
        raise ValueError("子网掩码前缀需在 /8 到 /30 之间")
    return p


def mask_from_prefix(prefix: int) -> str:
    return str(ipaddress.IPv4Network("0.0.0.0/%d" % prefix).netmask)


def iface_ipv4(name: str):
    out = run_cmd(["ip", "-j", "-4", "addr", "show", "dev", name])
    try:
        arr = json.loads(out)
        for link in arr:
            if link.get("ifname") == name:
                for a in link.get("addr_info", []):
                    if a.get("family") == "inet":
                        return a.get("local"), int(a.get("prefixlen"))
    except Exception:
        pass
    return None, None


def read_dnsmasq_conf():
    text = DNSMASQ_CONF.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^dhcp-range=([^,\s]+),([^,\s]+),([^,\s]+),([^\s#]+)", text, re.M)
    start = m.group(1) if m else ""
    end = m.group(2) if m else ""
    netmask = m.group(3) if m else ""
    lease_raw = m.group(4) if m else ""
    mr = re.search(r"^dhcp-option=option:router,([^\s#]+)", text, re.M)
    router = mr.group(1).strip() if mr else ""
    return {"text": text, "start": start, "end": end, "netmask": netmask, "lease_raw": lease_raw, "router": router}


def lease_to_hours(raw: str):
    s = (raw or "").strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)([smhdw]?)$", s)
    if not m:
        return None
    v = float(m.group(1))
    factor = {"": 1.0 / 3600, "s": 1.0 / 3600, "m": 1.0 / 60, "h": 1.0, "d": 24.0, "w": 168.0}[m.group(2)]
    h = round(v * factor, 2)
    return int(h) if h == int(h) else h


def read_pf_rules():
    try:
        data = json.loads(PF_JSON.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def pf_protos(proto: str):
    return ["tcp", "udp"] if proto == "both" else [proto]


def render_pf_nft(rules: list[dict]) -> str:
    lines = [
        "#!/usr/sbin/nft -f",
        "# 端口转发规则（由 2018 状态面板维护，请勿手工编辑）",
        "table ip port_forward",
        "delete table ip port_forward",
        "table ip port_forward {",
        "    chain prerouting {",
        "        type nat hook prerouting priority dstnat; policy accept;",
    ]
    for r in rules:
        if not r.get("enabled"):
            continue
        name = re.sub(r"[^A-Za-z0-9 _.-]", "", str(r.get("name", "rule")))[:32] or "rule"
        for proto in pf_protos(r["proto"]):
            lines.append(
                '        iifname "end1" %s dport %d dnat ip to %s:%d comment "%s"'
                % (proto, int(r["wan_port"]), r["lan_ip"], int(r["lan_port"]), name)
            )
    lines += ["    }", "}", ""]
    return "\n".join(lines)


def validate_pf_rules(rules, lan_net, lan_gateway):
    if not isinstance(rules, list):
        raise ValueError("规则格式错误")
    if len(rules) > 50:
        raise ValueError("端口转发规则过多（上限 50 条）")
    out = []
    seen = {}
    for i, r in enumerate(rules):
        if not isinstance(r, dict):
            raise ValueError("规则格式错误")
        name = str(r.get("name", "")).strip() or ("rule-%d" % (i + 1))
        if not re.fullmatch(r"[A-Za-z0-9 _.\-]{1,32}", name):
            raise ValueError("规则名称只能包含字母/数字/空格/下划线/点/短横线，最长 32 字符")
        proto = str(r.get("proto", "tcp")).lower()
        if proto not in ("tcp", "udp", "both"):
            raise ValueError("协议必须是 tcp / udp / both")
        try:
            wan_port = int(r.get("wan_port"))
            lan_port = int(r.get("lan_port"))
        except Exception:
            raise ValueError("端口必须是整数")
        if not (1 <= wan_port <= 65535) or not (1 <= lan_port <= 65535):
            raise ValueError("端口范围必须是 1–65535")
        if wan_port in FORBIDDEN_WAN_PORTS:
            raise ValueError("WAN 端口 %d 为板子保留端口（管理/面板/代理/DNS），禁止映射" % wan_port)
        try:
            lan_ip = ipaddress.IPv4Address(str(r.get("lan_ip", "")).strip())
        except Exception:
            raise ValueError("LAN 目标 IP 不是合法 IPv4 地址")
        if lan_ip not in lan_net or lan_ip in (lan_net.network_address, lan_net.broadcast_address):
            raise ValueError("LAN 目标 IP %s 不在 LAN 子网 %s 内" % (lan_ip, lan_net))
        if str(lan_ip) == str(lan_gateway):
            raise ValueError("不能转发到板子自身的 LAN 网关地址 %s" % lan_ip)
        enabled = bool(r.get("enabled", True))
        if enabled:
            for p in pf_protos(proto):
                key = (p, wan_port)
                if key in seen:
                    raise ValueError("WAN %s/%d 已被规则「%s」占用" % (p, wan_port, seen[key]))
                seen[key] = name
        rid = str(r.get("id") or uuid.uuid4().hex[:8])
        out.append({
            "id": rid, "name": name, "proto": proto,
            "wan_port": wan_port, "lan_ip": str(lan_ip), "lan_port": lan_port,
            "enabled": enabled,
        })
    return out


def read_hostapd_conf():
    text = HOSTAPD_CONF.read_text(encoding="utf-8", errors="replace")
    ms = re.search(r"^ssid=(.*)$", text, re.M)
    mp = re.search(r"^wpa_passphrase=(.*)$", text, re.M)
    return {"text": text, "ssid": ms.group(1).strip() if ms else "", "password": mp.group(1).strip() if mp else ""}


def get_config_snapshot():
    lan_ip, prefix = iface_ipv4("br0")
    if not lan_ip:
        raise RuntimeError("无法读取 br0 的 IPv4 地址")
    iface = ipaddress.ip_interface("%s/%d" % (lan_ip, prefix))
    net = iface.network
    ds = read_dnsmasq_conf()
    lease_hours = lease_to_hours(ds["lease_raw"])
    wc = read_hostapd_conf()
    gw = ""
    rt = run_cmd(["ip", "route", "show", "default"])
    m = re.search(r"\bvia\s+(\S+)", rt)
    if m:
        gw = m.group(1)
    return {
        "lan": {
            "iface": "br0", "address": str(iface.ip), "prefix": prefix,
            "netmask": mask_from_prefix(prefix), "network": str(net.network_address),
            "broadcast": str(net.broadcast_address),
            "mac": read_text("/sys/class/net/br0/address", ""),
            "wan_gateway": gw,
        },
        "dhcp": {
            "start": ds["start"], "end": ds["end"],
            "lease_hours": lease_hours if lease_hours is not None else 12,
            "lease_raw": ds["lease_raw"],
            "router": ds["router"] or str(iface.ip),
        },
        "portforwards": read_pf_rules(),
        "wifi": {
            "iface": "wlan0",
            "ssid": wc["ssid"],
            "password": wc["password"],
            "encryption": "WPA2-PSK (CCMP)",
        },
    }


def attach_wlan0_to_bridge():
    """nmcli 重新激活 lan-bridge 后 wlan0 可能被移出网桥；恢复其桥接成员关系。"""
    if Path("/sys/class/net/wlan0").exists():
        r = subprocess.run(["ip", "link", "set", "wlan0", "master", "br0"],
                           capture_output=True, text=True, timeout=5)
        return r.returncode == 0 or "already" in (r.stderr + r.stdout).lower()
    return True


def kick_clients_for_dhcp():
    """强制已连接客户端重新走 DHCP：WiFi 关联终端重认证（掉线重连）+ 有线口 end0 链路重置 1 秒。"""
    wifi_macs = []
    out = run_cmd([HOSTAPD_CLI, "-i", "wlan0", "all_sta"])
    for ln in out.splitlines():
        s = ln.strip()
        if re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", s):
            wifi_macs.append(s.lower())
    deauth = 0
    for mac in wifi_macs:
        r = subprocess.run([HOSTAPD_CLI, "-i", "wlan0", "deauthenticate", mac],
                           capture_output=True, text=True, timeout=3)
        if r.returncode == 0:
            deauth += 1
    wired_bounced = False
    if Path("/sys/class/net/end0").exists():
        r1 = subprocess.run(["ip", "link", "set", "dev", "end0", "down"], capture_output=True, text=True, timeout=3)
        time.sleep(1.0)
        r2 = subprocess.run(["ip", "link", "set", "dev", "end0", "up"], capture_output=True, text=True, timeout=3)
        wired_bounced = (r1.returncode == 0 and r2.returncode == 0)
        time.sleep(1.0)
    return deauth, wired_bounced


def apply_dhcp_config(data):
    cur = get_config_snapshot()
    lan = cur["lan"]
    net = ipaddress.ip_network("%s/%d" % (lan["address"], lan["prefix"]), strict=False)

    def check_addr(ip_s, label):
        try:
            a = ipaddress.IPv4Address(str(ip_s).strip())
        except Exception:
            raise ValueError("%s 不是合法 IPv4 地址" % label)
        if a not in net:
            raise ValueError("%s %s 不在 LAN 子网 %s 内" % (label, a, net))
        if a in (net.network_address, net.broadcast_address):
            raise ValueError("%s 不能是网络地址或广播地址" % label)
        if str(a) == lan["address"]:
            raise ValueError("%s 不能与 LAN 网关地址相同" % label)
        return a

    start = check_addr(data.get("start", ""), "DHCP 起始地址")
    end = check_addr(data.get("end", ""), "DHCP 结束地址")
    if int(start) > int(end):
        raise ValueError("DHCP 起始地址不能大于结束地址")
    try:
        hours_f = float(data.get("lease_hours"))
    except Exception:
        raise ValueError("租期必须是数字（小时）")
    if hours_f != int(hours_f) or not (1 <= hours_f <= 87600):
        raise ValueError("租期必须为 1–87600 的整数小时（60 天=1440，360 天=8640，500 天=12000）")
    lease_raw = "%dh" % int(hours_f)

    text = DNSMASQ_CONF.read_text(encoding="utf-8", errors="replace")
    new_text, n1 = re.subn(
        r"^dhcp-range=.*$",
        "dhcp-range=%s,%s,%s,%s" % (start, end, lan["netmask"], lease_raw),
        text, flags=re.M,
    )
    new_text2, n2 = re.subn(
        r"^dhcp-option=option:router,.*$",
        "dhcp-option=option:router,%s" % lan["address"],
        new_text, flags=re.M,
    )
    if n1 == 0 or n2 == 0:
        raise RuntimeError("DNSMasq 配置缺少 dhcp-range 或 router 配置行")
    if new_text2 == text:
        return cur, ["配置未变化，未重启服务"]
    atomic_write(DNSMASQ_CONF, new_text2, 0o644)
    r = subprocess.run([SERVICE_CMD, "dnsmasq-lan", "restart"], capture_output=True, text=True, timeout=15)
    if r.returncode != 0:
        raise RuntimeError("dnsmasq-lan 重启失败: " + (r.stderr or r.stdout).strip()[:200])
    return get_config_snapshot(), []


def apply_pf_rules(rules):
    snap = get_config_snapshot()
    lan = snap["lan"]
    net = ipaddress.ip_network("%s/%d" % (lan["address"], lan["prefix"]), strict=False)
    clean = validate_pf_rules(rules, net, lan["address"])
    nft_text = render_pf_nft(clean)
    PF_NFT.parent.mkdir(parents=True, exist_ok=True)
    tmp = PF_NFT.with_name(PF_NFT.name + ".luci-tmp")
    tmp.write_text(nft_text, encoding="utf-8")
    chk = subprocess.run([NFT_CMD, "-c", "-f", str(tmp)], capture_output=True, text=True, timeout=5)
    if chk.returncode != 0:
        tmp.unlink(missing_ok=True)
        raise ValueError("nft 规则校验失败: " + (chk.stderr or chk.stdout).strip()[:200])
    os.replace(tmp, PF_NFT)
    os.chmod(PF_NFT, 0o644)
    r = subprocess.run([NFT_CMD, "-f", str(PF_NFT)], capture_output=True, text=True, timeout=5)
    if r.returncode != 0:
        raise RuntimeError("nft 加载失败: " + (r.stderr or r.stdout).strip()[:200])
    LUCI_CONF_DIR.mkdir(parents=True, exist_ok=True)
    atomic_write(PF_JSON, json.dumps(clean, ensure_ascii=False, indent=2) + "\n", 0o644)
    return clean


def apply_lan_config(data):
    new_ip = str(data.get("address", "")).strip()
    mask = str(data.get("netmask", "")).strip() or "255.255.255.0"
    if not new_ip:
        raise ValueError("缺少 LAN IPv4 地址")
    try:
        prefix = prefix_from_mask(mask)
        iface = ipaddress.IPv4Interface("%s/%d" % (new_ip, prefix))
    except Exception as e:
        raise ValueError("LAN 地址或子网掩码不合法: %s" % e)
    new_net = iface.network
    if iface.ip in (new_net.network_address, new_net.broadcast_address):
        raise ValueError("LAN 地址不能是网络地址或广播地址")
    wan_ip, wan_prefix = iface_ipv4("end1")
    if wan_ip and wan_prefix:
        wan_net = ipaddress.ip_network("%s/%d" % (wan_ip, wan_prefix), strict=False)
        if new_net.overlaps(wan_net):
            raise ValueError("LAN 子网 %s 与 WAN 子网 %s 重叠" % (new_net, wan_net))

    old = get_config_snapshot()
    old_lan = old["lan"]
    old_net = ipaddress.ip_network("%s/%d" % (old_lan["address"], old_lan["prefix"]), strict=False)
    new_lan = "%s/%d" % (iface.ip, prefix)
    if new_lan == "%s/%d" % (old_lan["address"], old_lan["prefix"]):
        return old, ["LAN 配置未变化，未重载网络"]

    old_ds = read_dnsmasq_conf()
    text = old_ds["text"]
    lease_raw = old_ds["lease_raw"] or "12h"
    gw_int = int(iface.ip)
    base = int(new_net.network_address)
    top = int(new_net.broadcast_address) - 1

    def shifted(addr_s):
        try:
            off = int(ipaddress.IPv4Address(addr_s)) - int(old_net.network_address)
            return base + off
        except Exception:
            return None

    s_int, e_int = shifted(old_ds["start"]), shifted(old_ds["end"])

    def valid_range(s, e):
        return (s is not None and e is not None and base + 1 <= s <= e <= top
                and not (s <= gw_int <= e))

    if not valid_range(s_int, e_int):
        # 回退：给网关一侧分配默认范围
        if gw_int - base - 1 >= 2:
            s_int, e_int = base + 1, gw_int - 1
        elif top - gw_int >= 2:
            s_int, e_int = gw_int + 1, top
        else:
            raise ValueError("新子网可用地址不足，无法安排 DHCP 范围")
    new_start = str(ipaddress.IPv4Address(s_int))
    new_end = str(ipaddress.IPv4Address(e_int))
    new_netmask = mask_from_prefix(prefix)

    new_ds, n1 = re.subn(
        r"^dhcp-range=.*$",
        "dhcp-range=%s,%s,%s,%s" % (new_start, new_end, new_netmask, lease_raw),
        text, flags=re.M,
    )
    new_ds, n2 = re.subn(
        r"^dhcp-option=option:router,.*$",
        "dhcp-option=option:router,%s" % iface.ip,
        new_ds, flags=re.M,
    )
    if n1 == 0 or n2 == 0:
        raise RuntimeError("DNSMasq 配置缺少 dhcp-range 或 router 配置行")

    # 准备并校验新的 nftables.conf（masquerade 使用新 LAN 网段）
    nft_old = NFT_BASE_CONF.read_text(encoding="utf-8", errors="replace")
    nft_new, nn = re.subn(
        r"(ip saddr )\S+( masquerade)",
        r"\g<1>%s\g<2>" % new_net.with_prefixlen,
        nft_old,
    )
    if nn == 0:
        raise RuntimeError("未在 /etc/nftables.conf 找到 masquerade 规则")
    tmp_nft = NFT_BASE_CONF.with_name("nftables.conf.luci-tmp")
    tmp_nft.write_text(nft_new, encoding="utf-8")
    chk = subprocess.run([NFT_CMD, "-c", "-f", str(tmp_nft)], capture_output=True, text=True, timeout=5)
    if chk.returncode != 0:
        tmp_nft.unlink(missing_ok=True)
        raise ValueError("新 nftables 配置校验失败: " + (chk.stderr or chk.stdout).strip()[:200])

    warnings = []
    # 1) NetworkManager: 修改 lan-bridge 地址并应用
    r = subprocess.run([NMCLI_CMD, "connection", "modify", "lan-bridge", "ipv4.addresses", new_lan],
                       capture_output=True, text=True, timeout=10)
    if r.returncode != 0:
        tmp_nft.unlink(missing_ok=True)
        raise RuntimeError("nmcli 修改 lan-bridge 失败: " + (r.stderr or r.stdout).strip()[:200])
    r = subprocess.run([NMCLI_CMD, "connection", "up", "lan-bridge"], capture_output=True, text=True, timeout=25)
    if r.returncode != 0:
        # 回滚 NM 地址
        subprocess.run([NMCLI_CMD, "connection", "modify", "lan-bridge", "ipv4.addresses",
                        "%s/%d" % (old_lan["address"], old_lan["prefix"])], capture_output=True, text=True, timeout=10)
        subprocess.run([NMCLI_CMD, "connection", "up", "lan-bridge"], capture_output=True, text=True, timeout=25)
        attach_wlan0_to_bridge()
        tmp_nft.unlink(missing_ok=True)
        raise RuntimeError("nmcli 应用 lan-bridge 失败: " + (r.stderr or r.stdout).strip()[:200])
    if not attach_wlan0_to_bridge():
        warnings.append("wlan0 重新加入 br0 失败，请检查无线桥接（ip link set wlan0 master br0）")

    # 2) 写入 DNSMasq 配置并应用 nftables
    force_clients = bool(data.get("force_clients", True))
    try:
        if new_net != old_net:
            # 跨网段：清空旧租约，避免旧地址租约继续占用/干扰
            try:
                Path(LEASES_FILE).write_text("", encoding="utf-8")
            except Exception:
                pass
        atomic_write(DNSMASQ_CONF, new_ds, 0o644)
        os.replace(tmp_nft, NFT_BASE_CONF)
        r = subprocess.run([NFT_CMD, "-f", str(NFT_BASE_CONF)], capture_output=True, text=True, timeout=5)
        if r.returncode != 0:
            warnings.append("nftables 重载失败: " + (r.stderr or r.stdout).strip()[:160])
        for svc in ("dnsmasq-lan", "v2raya"):
            sr = subprocess.run([SERVICE_CMD, svc, "restart"], capture_output=True, text=True, timeout=20)
            if sr.returncode != 0:
                warnings.append("%s 重启失败: %s" % (svc, (sr.stderr or sr.stdout).strip()[:120]))
        if force_clients:
            deauth, wired_bounced = kick_clients_for_dhcp()
            part = []
            if deauth:
                part.append("WiFi 重认证 %d 台" % deauth)
            if wired_bounced:
                part.append("有线口 end0 链路重置")
            if part:
                warnings.append("已强制客户端重新获取 DHCP：" + "、".join(part) + "；客户端会在几秒内重新获取地址")
            else:
                warnings.append("未发现在线 WiFi 终端；已尝试有线口链路重置")
    except Exception as e:
        raise RuntimeError("LAN 配置写入/服务重载失败: %r" % e)

    # 3) 检查端口转发规则是否还落在新子网
    for pf in read_pf_rules():
        try:
            ip_obj = ipaddress.IPv4Address(pf.get("lan_ip", ""))
            if ip_obj not in new_net:
                warnings.append("端口转发规则「%s」目标 %s 不在新 LAN 子网内，请更新" % (pf.get("name"), ip_obj))
        except Exception:
            pass
    warnings.append("LAN/WiFi 客户端需要重新获取地址；面板在旧 LAN 地址上的访问会失效（WAN 侧 192.168.1.80 不变）")
    return get_config_snapshot(), warnings


def apply_wifi_config(data):
    cur = read_hostapd_conf()
    ssid = str(data.get("ssid", "")).strip()
    password = str(data.get("password", ""))
    if not ssid:
        raise ValueError("SSID 不能为空")
    if any(ord(ch) < 32 for ch in ssid):
        raise ValueError("SSID 不能包含控制字符")
    if len(ssid.encode("utf-8")) > 32:
        raise ValueError("SSID 最长 32 字节（UTF-8）")
    if not re.fullmatch(r"[\x20-\x7E]{8,63}", password):
        raise ValueError("WiFi 密码需为 8–63 个可打印 ASCII 字符")
    if ssid == cur["ssid"] and password == cur["password"]:
        return get_config_snapshot(), ["WiFi 配置未变化，未重启 hostapd"]
    text = cur["text"]
    new_text = re.sub(r"^ssid=.*$", lambda m: "ssid=" + ssid, text, flags=re.M)
    new_text = re.sub(r"^wpa_passphrase=.*$", lambda m: "wpa_passphrase=" + password, new_text, flags=re.M)
    if not re.search(r"^utf8_ssid=", new_text, re.M):
        new_text = new_text.rstrip("\n") + "\nutf8_ssid=1\n"
    elif any(ord(ch) > 127 for ch in ssid):
        new_text = re.sub(r"^utf8_ssid=.*$", "utf8_ssid=1", new_text, flags=re.M)
    atomic_write(HOSTAPD_CONF, new_text, 0o600)
    r = subprocess.run([SERVICE_CMD, "hostapd-lan", "restart"], capture_output=True, text=True, timeout=20)
    st = {}
    deadline = time.time() + 15.0
    while time.time() < deadline:
        time.sleep(0.5)
        st = parse_kv(run_cmd([HOSTAPD_CLI, "-i", "wlan0", "status"]))
        if st.get("state") == "ENABLED":
            break
    if r.returncode != 0 or st.get("state") != "ENABLED" or st.get("ssid[0]", ssid) != ssid:
        atomic_write(HOSTAPD_CONF, text, 0o600)
        subprocess.run([SERVICE_CMD, "hostapd-lan", "restart"], capture_output=True, text=True, timeout=20)
        raise RuntimeError("hostapd-lan 重启/校验失败，已回滚配置: " + (r.stderr or r.stdout).strip()[:160])
    attach_wlan0_to_bridge()
    return get_config_snapshot(), ["WiFi SSID/密码已更新，客户端需要重新连接"]


def read_defaults():
    try:
        d = json.loads(DEFAULTS_JSON.read_text(encoding="utf-8"))
    except Exception as e:
        raise RuntimeError("缺少或无法读取默认配置 /etc/luci-lite/defaults.json: %r" % e)
    for k in ("lan", "dhcp", "wifi"):
        if k not in d:
            raise RuntimeError("defaults.json 缺少 %s 配置" % k)
    return d


def apply_factory_reset(data):
    if str(data.get("confirm", "")).upper() != "RESET":
        raise ValueError("需要 confirm=RESET 才能执行恢复出厂设置")
    d = read_defaults()
    cur = get_config_snapshot()
    warnings = []
    lan_changed = (
        cur["lan"]["address"] != d["lan"]["address"]
        or cur["lan"]["prefix"] != prefix_from_mask(d["lan"].get("netmask", "255.255.255.0"))
    )
    if lan_changed:
        cur, w = apply_lan_config({
            "address": d["lan"]["address"],
            "netmask": d["lan"].get("netmask", "255.255.255.0"),
            "force_clients": True,
        })
        warnings += w
    dhcp_changed = (
        cur["dhcp"]["start"] != d["dhcp"]["start"]
        or cur["dhcp"]["end"] != d["dhcp"]["end"]
        or float(cur["dhcp"]["lease_hours"]) != float(d["dhcp"]["lease_hours"])
    )
    if dhcp_changed:
        cur, w = apply_dhcp_config(d["dhcp"])
        warnings += w
    wifi_changed = (
        cur["wifi"]["ssid"] != d["wifi"]["ssid"]
        or cur["wifi"]["password"] != d["wifi"]["password"]
    )
    if wifi_changed:
        cur, w = apply_wifi_config(d["wifi"])
        warnings += w
    if read_pf_rules():
        apply_pf_rules([])
        warnings.append("已清空全部端口转发规则")
    if (lan_changed or dhcp_changed) and not lan_changed:
        deauth, wired = kick_clients_for_dhcp()
        part = []
        if deauth:
            part.append("WiFi 重认证 %d 台" % deauth)
        if wired:
            part.append("有线口 end0 链路重置")
        if part:
            warnings.append("已强制客户端重新获取 DHCP：" + "、".join(part))
    if not warnings:
        warnings.append("配置已经是出厂默认状态")
    else:
        warnings.append("Factory Reset 完成：LAN 10.171.172.1/24、DHCP 默认范围/租期、WiFi 默认 SSID/密码、端口转发已清空（v2rayA 订阅/节点、管理密码、SSH 未改动）")
    return get_config_snapshot(), warnings


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = "LuciLite/1.0"

    def log_message(self, fmt, *args):
        return

    def send_bytes(self, code, ctype, data):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_bytes(code, "application/json; charset=utf-8", body)

    def auth_ok(self):
        try:
            pwd = AUTH_FILE.read_text(encoding="utf-8").strip()
        except Exception:
            pwd = ""
        if not pwd:
            return False
        hdr = self.headers.get("Authorization", "")
        if not hdr.startswith("Basic "):
            return False
        try:
            raw = base64.b64decode(hdr[6:]).decode("utf-8", "replace")
            user, sep, pw = raw.partition(":")
            if not sep:
                return False
            return user in ("admin", "root") and hmac.compare_digest(pw, pwd)
        except Exception:
            return False

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            try:
                html = INDEX_HTML.read_bytes()
            except Exception:
                html = b"<h1>index.html missing</h1>"
            self.send_bytes(200, "text/html; charset=utf-8", html)
        elif path in ("/config", "/config.html"):
            try:
                html = CONFIG_HTML.read_bytes()
            except Exception:
                html = b"<h1>config.html missing</h1>"
            self.send_bytes(200, "text/html; charset=utf-8", html)
        elif path == "/api/status":
            with STATE_LOCK:
                snap = copy.deepcopy(STATE)
            body = json.dumps(snap, ensure_ascii=False).encode("utf-8")
            self.send_bytes(200, "application/json; charset=utf-8", body)
        elif path == "/api/config":
            if not self.auth_ok():
                self.send_json(401, {"ok": False, "error": "需要管理密码"})
                return
            try:
                self.send_json(200, {"ok": True, "config": get_config_snapshot()})
            except Exception as e:
                self.send_json(500, {"ok": False, "error": str(e)})
        elif path == "/favicon.ico":
            self.send_bytes(204, "image/x-icon", b"")
        else:
            self.send_bytes(404, "text/plain; charset=utf-8", b"not found")

    def do_POST(self):
        path = self.path.split("?", 1)[0]
        if not self.auth_ok():
            self.send_json(401, {"ok": False, "error": "需要管理密码"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0 or length > 65536:
                self.send_json(400, {"ok": False, "error": "请求体为空或过大"})
                return
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception as e:
            self.send_json(400, {"ok": False, "error": "JSON 解析失败: %s" % e})
            return

        try:
            if path == "/api/dhcp":
                cfg, warnings = apply_dhcp_config(data)
                self.send_json(200, {"ok": True, "config": cfg, "warnings": warnings})
            elif path == "/api/lan":
                cfg, warnings = apply_lan_config(data)
                self.send_json(200, {"ok": True, "config": cfg, "warnings": warnings})
            elif path == "/api/portforwards":
                rules = data.get("rules", [])
                clean = apply_pf_rules(rules)
                self.send_json(200, {"ok": True, "config": get_config_snapshot(), "rules": clean, "warnings": []})
            elif path == "/api/wifi":
                cfg, warnings = apply_wifi_config(data)
                self.send_json(200, {"ok": True, "config": cfg, "warnings": warnings})
            elif path == "/api/factory-reset":
                cfg, warnings = apply_factory_reset(data)
                self.send_json(200, {"ok": True, "config": cfg, "warnings": warnings})
            else:
                self.send_json(404, {"ok": False, "error": "未知接口"})
        except ValueError as e:
            self.send_json(400, {"ok": False, "error": str(e)})
        except Exception as e:
            self.send_json(500, {"ok": False, "error": str(e)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=2018)
    ap.add_argument("--listen", default="0.0.0.0")
    args = ap.parse_args()

    sampler = Sampler()
    sampler.tick()
    sampler.start()

    httpd = ThreadingHTTPServer((args.listen, args.port), Handler)
    httpd.daemon_threads = True
    print("luci-lite dashboard listening on %s:%d" % (args.listen, args.port), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()