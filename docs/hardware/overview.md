# Аппаратная спецификация исследованного экземпляра

Срез **2026‑12‑11**, [локальные источники](../research/sources.md). Привязка: `Kon_Tiki2`,
Android 10 / API 29, `2024-10-30_09-16_3.3.2-mc_a370d79c6`, `user/dev-keys`,
security patch `2019-09-05` — **VERIFIED_DEVICE** (`identity.txt`). Дата сборки
системы не является датой исправлений безопасности. Заводской образ не перепрошивался.

| Узел | Результат и уверенность |
|---|---|
| Плата | **VERIFIED_DEVICE**: DT `Qualcomm Technologies, Inc. SDM 636 PM660 + PM660L MTP Nova3 V01`, `qcom,sdm636-mtp`, MSM ID `0x159`, board-id `8,0`. **UNKNOWN**: маркировка и ревизия физической PCB; `Nova3 V01` — имя профиля DT. |
| SoC/CPU | **VERIFIED_DEVICE**: Qualcomm SDM636 ревизии 1.0, ARM64/ARMv8, 8 CPU, два кластера до 1.6128/1.8048 ГГц. `sdm660` — семейство BSP, не фактический SKU. |
| GPU | **VERIFIED_DEVICE**: KGSL и `/dev/kgsl-3d0`; **INFERRED**: Adreno 509 по SKU и сопоставимому Note Air; прямое чтение `gpu_model` запрещено shell. |
| ОЗУ | **VERIFIED_DEVICE**: `MemTotal=2808028 KiB`, DT memory около 3049.75 MiB. **INFERRED**: nominal ~3 GiB; точный DRAM part number/тип **UNKNOWN**. |
| Накопитель | **VERIFIED_DEVICE**: eMMC `DX68MB`, manufacturer ID `0x15` (Samsung по драйверным ID — **VERIFIED_SOURCE**), 31 268 536 320 B в user area; 512 B/сектор, RPMB виден. |
| Wi‑Fi | **VERIFIED_DEVICE**: `wlan0 → icnss`, загружен `wlan`, DT `qcom,icnss`; **INFERRED**: WCN3990 по общей платформе и профилю Note Air. Точный WLAN firmware/board config не извлечены. |
| Bluetooth | **VERIFIED_DEVICE**: DT `qca,wcn3990`, `bt_power` привязан, QTI BT HAL присутствует; радио не переключалось; физический транспорт и нативный BlueZ **UNKNOWN**. |
| PMIC | **VERIFIED_DEVICE**: DT PM660 + PM660L; PM660 charger SMB2 и fuel gauge `qcom,fg-gen3` привязаны. |
| E-Ink | **VERIFIED_DEVICE**: панель `ED078KH4` по DT, 1872×1404; `onyx_epdc_fb` (`onyx,sepdc`), TC358762, MAX17135. **INFERRED**: программный TCON, дискретный bridge и питание, не отдельный контроллер waveform; сверить шлейф при наличии сервисной документации. |
| Touch | **VERIFIED_DEVICE**: FocalTech `fts_ts`, I²C `4-0008`, evdev multitouch. Точный IC **UNKNOWN**. Wacom-узел `6-0009` не привязан, события пера не обнаружены. |
| Подсветка | **VERIFIED_DEVICE**: LM3630A `6-0038`, отдельные `warm`/`white`, шкала 0…255. |
| Обложка | **VERIFIED_DEVICE**: `onyx-hall` в evdev, `KEY_LEFTALT/KEY_POWER/KEY_WAKEUP`, нет `EV_SW/SW_LID`; `power/wakeup=enabled`. Полярность, реальные пары событий и пробуждение **UNKNOWN**. |
| Батарея | **VERIFIED_DEVICE**: Android health сообщает Li-ion, 72%, 4.118 В, 25.0 °C при USB; DT содержит профиль 3150 mAh. Паспортная ёмкость установленного pack и фактический ток **UNKNOWN**. |
| USB | **VERIFIED_DEVICE**: Qualcomm DWC3 `a800000.dwc3`, dual-role собран; текущий gadget link high-speed, контроллер сообщает maximum super-speed. SuperSpeed по разъёму, host role и USB Ethernet не проверены. |
| Audio | **VERIFIED_DEVICE**: `sdm660-snd-card-skush`, I²C `aw881xx_smartpa` @ `0x34`; **UNKNOWN** точный amp SKU, работа DSP/ALSA из Debian. |

[SoC](soc.md) · [Дисплей](display.md) · [Ввод](touch.md) · [Накопитель](storage.md) · [Питание](power.md)
