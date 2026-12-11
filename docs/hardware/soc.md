# SDM636, память и радиочасть

**VERIFIED_DEVICE** (`soc.txt`, DT): SoC `345` (`0x159`), raw ID 204, revision 1.0,
platform `MTP`, `platform_version=65536`. ARM `0x51`, части `0x801` (CPU 0–3)
и `0x800` (CPU 4–7), `fp asimd evtstrm aes pmull sha1 sha2 crc32`; флаг `atomics`
не виден. Собирать код для общего arm64 baseline; не требовать LSE.
**VERIFIED_SOURCE**: Qualcomm называет ядра Kryo 260 ([SDM636](https://www.qualcomm.com/products/mobile/snapdragon/smartphones/snapdragon-600-series-mobile-platforms/snapdragon-636-mobile-platform)); разграничение A53/A73-class соответствует отчёту Note Air, не маркировка ARM на всех ядрах.

| Policy | CPU | Реализованные частоты, MHz (**VERIFIED_DEVICE**) |
|---|---|---|
| 0 | 0–3 | 633.6, 902.4, 1113.6, 1401.6, 1536, 1612.8 |
| 4 | 4–7 | 1113.6, 1401.6, 1747.2, 1804.8 |

Драйвер `msm`, выбран `interactive` (доступны также `conservative`, `ondemand`,
`userspace`, `powersave`, `performance`); все восемь CPU online — **VERIFIED_DEVICE**.
Одиночное чтение frequency не служит бенчмарком или оценкой энергопотребления.

**VERIFIED_DEVICE** (`dt-targets.txt`, `sample-a.txt`): `/memory/reg` содержит диапазоны
`0x40000000 + 0x60000000` и `0xa0000000 + 0x5e9c0000`.
`reserved-memory` содержит, в частности, modem 126 MiB, ADSP 30 MiB, splash 35 MiB,
removed regions 55 MiB, PIL MBA 2 MiB, pstore 0.5 MiB, WLAN по 1 MiB ×2;
это заявленные reg, не бухгалтерия фактической RAM. Разность DT и `MemTotal`
около 307.54 MiB (**INFERRED**, арифметика), не размер одного carveout. Пулы
без `reg`, возможное перекрытие, резерв boot firmware и часть ядра не следует смешивать.
**UNKNOWN**: точная карта из `/proc/iomem` (отказ), физический DRAM SKU.

**VERIFIED_DEVICE**: DT KGSL, `/sys/class/kgsl/kgsl-3d0`, GPU sysfs атрибуты закрыты;
WLAN через `icnss`, DT BT WCN3990 и kernel `CONFIG_BTFM_SLIM_WCN3990=y`.
`hci0` не найден в момент среза; SDIO/SPI без видимых устройств. Наличие SLIM
опции не доказывает HCI транспорт (на Note Air он UART — **COMMUNITY_REPORTED**).
В `/vendor/etc/wifi` есть `WCNSS_qcom_cfg.ini`; `/vendor/firmware*` закрыт или
виден только mount. Не читались MAC/NVM/per-unit calibration.
