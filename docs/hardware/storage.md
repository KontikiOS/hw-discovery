# Встроенный накопитель

**VERIFIED_DEVICE** (`storage.txt`): `mmcblk0` на `c0c4000.sdhci`, eMMC
`DX68MB`, `manfid=0x15`, `oemid=0x0100`, `hwrev=0`, non-removable, логический
и физический sector size 512 B. 61 071 360 секторов = 31 268 536 320 B ≈
29.12 GiB. Доступен инвентарь `mmcblk0rpmb` (4 MiB по `/proc/partitions`),
но его содержимое и протокол не исследовались; eMMC boot0/boot1 в этом
срезе не экспонированы. Само наличие RPMB не позволяет его клонировать.

**VERIFIED_SOURCE**: [`drivers/mmc/core/mmc.c`](https://github.com/torvalds/linux/blob/v6.12/drivers/mmc/core/mmc.c)
и [Linux MMC subsystem](https://docs.kernel.org/driver-api/mmc/index.html)
различают user area, аппаратные boot areas и RPMB. Размер user area не
доказывает геометрию скрытых областей. **UNKNOWN**: EXT_CSD, режим шины, ресурс,
способ чтения скрытых областей и restore для этой платы.

**VERIFIED_DEVICE**: есть mapper `system`, `vendor`, `userdata`; root `/`
на ext4 `/dev/root`, `/vendor` на `dm-1`. Конфигурация `fstab.qcom` содержит
`forceencrypt=footer` для Android `/data`; это отдельно от AVB. **INFERRED**:
переиспользование зашифрованного Android userdata как Debian rootfs не механизм
установки. Не монтировали его и не читали флаги/ключи device-mapper.

[Таблица разделов](../reverse-engineering/partition-layout.md) · [Резервирование и EDL](../reverse-engineering/edl.md)
