# Заводское ядро

**VERIFIED_DEVICE** (`identity.txt`, `kernel.txt`, `files/proc/config.gz`):
`4.4.194-perf-g59cec5a-dirty #240 SMP PREEMPT`, arm64, сборка `2023-07-12 19:24:02 CST`,
SMP/PREEMPT. `dirty` означает неповторимый по одному short SHA локальный diff;
принадлежность SHA конкретному открытому дереву **UNKNOWN**. **VERIFIED_SOURCE**:
в boot Image официального релиза та же строка ядра и GCC 4.9.x prerelease
20150123; получен локальный ELF с реконструированными kallsyms (не подлинный
build ELF). `/proc/config.gz`
доступен; среди загруженных модулей виден только out-of-tree `wlan`, его
адрес замаскирован самим ядром. `CONFIG_MODULE_SIG_FORCE=y`, SHA512:
произвольный внешний `.ko` без подходящего доверия планировать нельзя.

| Тема | M0 |
|---|---|
| Cmdline / FDT | **VERIFIED_DEVICE**: `/proc/cmdline`, `/sys/firmware/fdt` и `/proc/iomem` получили `Permission denied`. 697 доступных файлов `compatible` live DT, по одной строке на путь; поддерево `firmware/android` недоступно. Записаны allowlist свойств и имена `chosen`, без seed/bootargs. **VERIFIED_SOURCE**: отдельный DTB и default cmdline получены из OTA. |
| Платформа | **VERIFIED_DEVICE**: агрегатный список platform устройств и drivers, I²C/SPI/SPMI/MMC/USB/PCI drivers в `kernel.txt`; `supplement.txt` отдельно показывает связанные экземпляры. Строка зарегистрированного драйвера сама по себе не доказывает binding или физический IC. |
| ФС | **VERIFIED_DEVICE**: ext2/3/4, vfat/msdos, exfat, FUSE, eCryptfs, sdcardfs, tmpfs, configfs, tracefs, debugfs, pstore. OverlayFS, squashfs, NFS выключены. Выбирать ext4 с совместимыми feature flags; не переносить дефолты нового `mkfs` вслепую. |
| Cgroups | **VERIFIED_DEVICE**: v1 активен (`/dev/cpuctl` и `/dev/stune`), в `/proc/filesystems` есть `cgroup2`. `CGROUPS`, freezer, CPUACCT, schedtune; без PIDS/DEVICE, MEMCG, BPF syscall. Практически полезный unified v2, набор контроллеров и unit sandbox **UNKNOWN**. |
| Namespaces | **VERIFIED_DEVICE**: видны `mnt`, `net`; `NET_NS=y`, но `USER_NS`, `PID_NS`, `UTS_NS` и `SYSVIPC` выключены. Rootless-контейнер и типичный полный Android container на этом ядре не базовое предположение. |
| Seccomp | **VERIFIED_DEVICE**: `SECCOMP=y`, `SECCOMP_FILTER=y`, `actions_avail` отсутствует. Реальные фильтры и syscall backports не выполнялись. |
| initrd | **VERIFIED_DEVICE**: `BLK_DEV_INITRD=y`, `INITRAMFS_SOURCE=""`, gzip/bzip2/lzma; XZ, LZO, LZ4 выключены. **VERIFIED_SOURCE**: boot точного OTA без ramdisk, восстановленный recovery — с gzip ramdisk. В [M2](../milestones/M2-ram-bringup.md) ABL передал в DT диапазон размером с собственный ramdisk и `skip_initramfs`; запуск собственного `/init` на stock не доказан. |
| Графика | **VERIFIED_DEVICE**: fbdev MDSS + `onyx_epdc_fb`, evdev; DRM выключён; GPU KGSL не заменит DRM/KMS. |
| USB | **VERIFIED_DEVICE**: DWC3/dual-role, configfs/FunctionFS/MTP, NCM и QCRNDIS; стандартные ECM и RNDIS выключены. Android `mtp,adb`. **UNKNOWN**: native USB Ethernet, стабильность после resume. |
| PM | **VERIFIED_DEVICE**: CPUidle и autosleep/wakelocks, PSCI platform config, suspend включён, hibernation выключена. **UNKNOWN**: реальный SoC sleep, wakeup sources и draw. |

## Debian и источники

**VERIFIED_SOURCE**: [`systemd v257 README`](https://github.com/systemd/systemd/blob/v257/README#L31)
задаёт ≥3.15 минимум и ≥5.4 рекомендуемый, а также обязательные `DEVTMPFS`
и `FHANDLE`. Здесь **оба выключены**; наличие tmpfs `/dev` в Android не выполняет
контракт stock Debian udev. `FW_LOADER_USER_HELPER` включён (upstream
рекомендует выключить); no userns и BPF ограничивают hardening. См.
[сопоставление libc и systemd](../research/debian-feasibility.md).

**VERIFIED_SOURCE**: ветка Qualcomm downstream
[`LA.UM.8.2.r1-07200-sdm660.0`](https://git.codelinaro.org/clo/la/kernel/msm-4.4/-/tree/LA.UM.8.2.r1-07200-sdm660.0)
— линия для сопоставления с Android 10; также полезны [`AOSP kernel/msm refs`](https://android.googlesource.com/kernel/msm/+refs)
и [LineageOS sdm660](https://github.com/LineageOS/android_kernel_xiaomi_sdm660).
Это не исходники сборки ONYX. **UNKNOWN**: соответствующий source drop,
точные ONYX EPDC/Hall/backlight патчи, конфигурация toolchain, доверенный
ключ модулей. Публичный `onyx-intl/ak98_kernel` относится к другой платформе.
Запросить у ONYX/поставщика complete corresponding source, DTS, defconfig,
toolchain/build guide; сравнивать символы и config offline, не прошивать donor kernel.
