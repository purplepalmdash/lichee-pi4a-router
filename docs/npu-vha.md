# NPU（VHA）设备节点排查记录

> 日期：2026-12-22 · 设备：Lichee Pi 4A（TH1520，内核 6.6.137-th1520）

## 现象

系统启动后 `/dev` 下没有任何 `npu*` 设备节点；dmesg 中看不到 NPU probe 信息。

## 排查过程

| 检查项 | 结果 |
| --- | --- |
| 设备树节点 | `/soc/vha@fffc800000` 存在，`compatible = "img,ax3386-nna"`，`status = "okay"` |
| 内核配置 | `CONFIG_VHA=m`、`CONFIG_VHA_XUANTIE_TH1520=y`（**模块，非内建**） |
| 驱动文件 | `/lib/modules/6.6.137-th1520/kernel/drivers/soc/xuantie/nna/vha/vha.ko.xz`（依赖 `img_mem.ko.xz`），另有 `vha_info`、`vha_monitor` |
| 模块别名 | `modinfo -F alias vha.ko.xz` 为空；`modules.alias` 中无 `ax3386` 条目 |
| 自动加载配置 | `/etc/modules-load.d/` 无 vha；`/etc/modules` 为空 |
| 加载状态 | `lsmod` 无 `vha` / `img_mem` |

结论：驱动模块缺少设备别名，udev/kmod 无法在设备树枚举时自动加载；系统也没有 `modules-load.d` 配置，导致驱动从未 probe，因此没有 `/dev/vha0`。

## 手动加载验证

```bash
sudo modprobe vha
```

结果正常：

```
vha_plat_probe: Version: VHA DT driver version : REL_3.8-cl6140200
registers 0xfffc800000-0xfffc8fffff
Product id: 0x8470000   Core id: 0x1c0004190005de
MMU version:3 (40bit)   Devices: DUMMY:0 CNN:1
vha_devfreq_init: Success to register the NPU to DevFreq.
Measured core clock frequency[kHz]: 404880
```

`lsmod` 出现 `vha`（依赖 `img_mem`），设备节点：

```
crw------- 1 root root 10, 260 /dev/vha0
```

dmesg 里的 `no vdmabuf_reserved_memory node` / `virtio-vdmabuf: carveout buf not setup -22` 属于 virtio-vdmabuf，不影响 VHA 加载。

## 持久化与权限

```bash
# 开机自动加载模块
echo vha | sudo tee /etc/modules-load.d/vha.conf

# 如需非 root 用户访问
echo 'KERNEL=="vha0", MODE="0660", GROUP="video"' | sudo tee /etc/udev/rules.d/60-vha.rules
```

## 仍未完成

- **用户态 NPU 运行时/SDK 未安装**（`/usr/lib`、`ldconfig` 中无 libvha/HHB 等），仅有 `/dev/vha0` 还不能跑模型推理。
- 是否在软路由上使用 NPU 待评估，见 Issue `#0012`。

> AI生成
