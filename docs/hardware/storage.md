# Storage (eMMC)

**`VERIFIED_DEVICE`** (`storage.txt`): `mmcblk0` on `c0c4000.sdhci`, Samsung eMMC `DX68MB` (`manfid=0x15`, `oemid=0x0100`, `hwrev=0`), non-removable, logical and physical sector size `512 B`. User data area (LUN 0) = `61,071,360` sectors = `31,268,536,320 B` (~`29.12 GiB`). `/proc/partitions` also lists `mmcblk0rpmb` (`4 MiB`). Note: M0 ADB UID 2000 did not expose `boot0`/`boot1` or `EXT_CSD` registers (subsequent EDL validation in [`edl-discovery`](https://github.com/KontikiOS/edl-discovery) confirmed `boot0` and `boot1` are `4,194,304 B` each and 100% `0x00`; `RPMB` remains unread and non-clonable).

**`VERIFIED_SOURCE`:** [`drivers/mmc/core/mmc.c`](https://github.com/torvalds/linux/blob/v6.12/drivers/mmc/core/mmc.c) and the [Linux MMC subsystem](https://docs.kernel.org/driver-api/mmc/index.html) treat user area, hardware boot partitions, and RPMB separately. Bus speed mode, `EXT_CSD` wear/health attributes remain `UNKNOWN` from M0.

**`VERIFIED_DEVICE`:** Device-mapper exposes `system`, `vendor`, and `userdata` (`/` ext4 on `/dev/root`, `/vendor` on `dm-1`). `fstab.qcom` configures `forceencrypt=footer` for `/data` (independent from AVB). `INFERRED`: Encrypted Android `userdata` should never be reused as a Debian rootfs without explicit formatting consent.

See [Partition Layout](../reverse-engineering/partition-layout.md) and [EDL Recovery (`KontikiOS/edl-discovery`)](https://github.com/KontikiOS/edl-discovery).
