# KontikiOS — `hw-discovery`

Аппаратное исследование, Device Tree, карта разделов, реверс-инжиниринг Android/OTA и read-only утилиты сбора данных для **ONYX BOOX Kon-Tiki 2** (Qualcomm SDM636).

- [Аппаратная спецификация](docs/hardware/overview.md): [SoC](docs/hardware/soc.md) · [Display](docs/hardware/display.md) · [Touch](docs/hardware/touch.md) · [Power](docs/hardware/power.md) · [Storage](docs/hardware/storage.md)
- [Документация реверс-инжиниринга](docs/reverse-engineering/README.md): [Boot Chain](docs/reverse-engineering/boot-chain.md) · [Partition Layout](docs/reverse-engineering/partition-layout.md) · [E-Ink Stack](docs/reverse-engineering/eink-stack.md) · [Android Dependencies](docs/reverse-engineering/android-dependencies.md) · [Kernel](docs/reverse-engineering/kernel.md)
- [Отчёты этапов M0 / M1](docs/milestones/M0-report.md) · [M1 Report](docs/milestones/M1-report.md) · [M1 Root & Recovery](docs/milestones/M1-root-and-recovery.md)

## Утилиты (`tools/discovery/`, `tools/root/`)

- `tools/discovery/collect.py` / `derive.py` — безопасный read-only сбор метаданных по ADB (UID 2000) и обезличенная агрегация.
- `tools/discovery/inspect_ota.py` / `inspect_boot.py` — офлайн-инспекция официального OTA и boot-образов.
- `tools/root/inspect_image.py` / `rebuild_stock_recovery.py` — инспекция и реконструкция образов `boot`/`recovery`.

```sh
python3 -m unittest discover -s tools/discovery -v
python3 -m unittest discover -s tools/root -v
```

Часть организации [KontikiOS](https://github.com/KontikiOS): [`kontikios`](https://github.com/KontikiOS/kontikios) · [`edl-discovery`](https://github.com/KontikiOS/edl-discovery) · [`kernel`](https://github.com/KontikiOS/kernel).
