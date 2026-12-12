# Stock Vendor Kernel (`4.4.194-perf`)

**`VERIFIED_DEVICE`** (`identity.txt`, `kernel.txt`, `files/proc/config.gz`):
`4.4.194-perf-g59cec5a-dirty #240 SMP PREEMPT`, ARM64, built `2023-07-12 19:24:02 CST`. (`-dirty` indicates unrecoverable local diff against short SHA; exact tree origin `UNKNOWN`.)
**`VERIFIED_SOURCE`:** OTA `boot` `Image` carries the same kernel banner and GCC 4.9.x prerelease (`20150123`). `/proc/config.gz` is readable; only out-of-tree `wlan` appears in loaded modules (`CONFIG_MODULE_SIG_FORCE=y`, SHA-512 — arbitrary external `.ko` modules cannot be loaded without matching key).

| Area | M0 Status (`VERIFIED_DEVICE` / `VERIFIED_SOURCE`) |
|---|---|
| Cmdline & FDT | `/proc/cmdline`, `/sys/firmware/fdt`, `/proc/iomem`, and `firmware/android` returned `Permission denied` under UID 2000; `697` `compatible` files readable under `/sys/firmware/devicetree`. OTA provides exact release DTB and header cmdline. |
| Platform & Buses | Platform, I2C, SPI, SPMI, MMC, USB, and PCI driver/instance inventories captured (`kernel.txt`, `supplement.txt`). Driver registration does not prove attached silicon. |
| Filesystems | `ext2/3/4`, `vfat`/`msdos`, `exfat`, `FUSE`, `eCryptfs`, `sdcardfs`, `tmpfs`, `configfs`, `tracefs`, `debugfs`, `pstore` enabled; `OverlayFS`, `squashfs`, `NFS` disabled. |
| Cgroups & Namespaces | `cgroup v1` active (`/dev/cpuctl`, `/dev/stune`); `cgroup2` registered; `PIDS`, `MEMCG`, `BPF` syscall off. `NET_NS=y`, while `USER_NS`, `PID_NS`, `UTS_NS`, and `SYSVIPC` are disabled (blocks standard rootless/full Android containers). |
| Seccomp | `SECCOMP=y`, `SECCOMP_FILTER=y`; `actions_avail` absent. |
| `initrd` & Boot | `BLK_DEV_INITRD=y`, `INITRAMFS_SOURCE=""`, gzip/bzip2/lzma enabled; XZ/LZO/LZ4 off. Stock boot passes `skip_initramfs`. |
| Graphics / USB / PM | `fbdev` MDSS + `onyx_epdc_fb`, `evdev` (`CONFIG_DRM=n`). DWC3 dual-role (`mtp,adb`; `ncm` & `qcrndis` enabled, `ecm`/`rndis` off). `SUSPEND=y`, `CPU_IDLE=y`, `PM_AUTOSLEEP=y`, `HIBERNATION=n`. |

## Debian Compatibility & Kernel Source Status

- **`VERIFIED_SOURCE`:** [`systemd v257`](https://github.com/systemd/systemd/blob/v257/README#L31) requires kernel `>= 3.15` (recommending `>= 5.4`) plus **`DEVTMPFS`** and **`FHANDLE`** — **both are disabled (`n`) in stock `4.4.194`**, and `FW_LOADER_USER_HELPER=y` conflicts with standard udev expectations. See [Debian Feasibility](https://github.com/KontikiOS/kontikios/blob/main/docs/research/debian-feasibility.md).
- **`VERIFIED_SOURCE`:** Related Qualcomm SDM660 4.4 Android 10 baseline is [`LA.UM.8.2.r1-07200-sdm660.0`](https://git.codelinaro.org/clo/la/kernel/msm-4.4/-/tree/LA.UM.8.2.r1-07200-sdm660.0) (plus [`AOSP kernel/msm`](https://android.googlesource.com/kernel/msm/+refs) and [LineageOS sdm660](https://github.com/LineageOS/android_kernel_xiaomi_sdm660)). Public `onyx-intl/ak98_kernel` targets unrelated hardware; exact ONYX `4.4.194` source drop for Kon-Tiki 2 (`EPDC`/Hall/LM3630A patches) remains `UNKNOWN` unless released by the vendor.
