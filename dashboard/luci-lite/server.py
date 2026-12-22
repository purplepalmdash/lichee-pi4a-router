#!/usr/bin/env python3
"""Lichee Pi 4A 软路由状态面板（LuCI 风格，只读，默认端口 2018）。

数据来源全部在本机采集：
- /proc/stat, /proc/meminfo, /proc/net/dev, /proc/<pid>/status, /sys/class/thermal, /sys/class/hwmon
- dnsmasq leases, hostapd_cli status/all_sta/sta, ip neigh, /proc/net/nf_conntrack
- v2rayA core StatsService（v2raya_core api statsquery --server=127.0.0.1:35729），只做直连/代理聚合
"""
from __future__ import annotations

import argparse
import copy
import glob
import json
import os
import platform
import re
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INDEX_HTML = BASE_DIR / "index.html"

HOSTAPD_CLI = "/usr/sbin/hostapd_cli"
V2RAYA_CORE = "/usr/bin/v2raya_core"
LEASES_FILE = "/var/lib/misc/dnsmasq.leases"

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


def read_conntrack():
    total = 0
    per_ip: dict[str, int] = {}
    try:
        with open("/proc/net/nf_conntrack", "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if "src=10.171.172." not in line:
                    continue
                m = re.search(r"src=(10\.171\.172\.\d+)", line)
                if not m:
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
            conn_total, conn_per_ip = read_conntrack()
            if self.tick_n == 1 or self.tick_n % 15 == 1:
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

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            try:
                html = INDEX_HTML.read_bytes()
            except Exception:
                html = b"<h1>index.html missing</h1>"
            self.send_bytes(200, "text/html; charset=utf-8", html)
        elif path == "/api/status":
            with STATE_LOCK:
                snap = copy.deepcopy(STATE)
            body = json.dumps(snap, ensure_ascii=False).encode("utf-8")
            self.send_bytes(200, "application/json; charset=utf-8", body)
        elif path == "/favicon.ico":
            self.send_bytes(204, "image/x-icon", b"")
        else:
            self.send_bytes(404, "text/plain; charset=utf-8", b"not found")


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