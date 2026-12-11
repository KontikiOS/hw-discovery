# Реверс-инжиниринг ONYX BOOX Kon‑Tiki 2

Исследуемая сборка: Android 10, 3.3.2-mc (13752), SDM636. Результаты
относятся к этой сборке и исследованному экземпляру, не ко всем BOOX.
Цель — запустить Debian 13 ARM64 без замены штатной загрузочной цепочки.

| Подсистема | Где искать | Граница доказанного |
|---|---|---|
| SoC, память, хранилище, питание, панель и тач | [Аппаратный инвентарь](../hardware/overview.md), [отчёт M0](../milestones/M0-report.md) | Инвентарь Android и статические связи, не работоспособность периферии под mainline. |
| Boot chain, Android boot v0, ABL, OTA, подписи | [Цепочка загрузки](boot-chain.md), [проверка OTA и реконструкция recovery](../milestones/M1-report.md#stock-recovery-восстановлен-офлайн-из-подписанного-ota) | Полный OTA сверён с сертификатом из Android. Это эталон релиза, не бэкап установленных разделов; политика PBL, откат и live `vbmeta` не проверены. |
| eMMC, GPT, recovery, EDL | [Карта разделов](partition-layout.md), [EDL и малый бэкап](edl.md), [журнал M1](../milestones/M1-report.md) | Есть геометрия из sysfs, штатный recovery и возврат из EDL без programmer. Ни одной live GPT или копии раздела пока нет. |
| Ядро, DT, USB и RAM-only загрузка | [Vendor kernel](kernel.md), [оценка mainline](../research/mainline-feasibility.md), [журнал M2](../milestones/M2-ram-bringup.md) | На устройстве ABL передал параметры пробы и диапазон initrd; Android загрузился с `skip_initramfs`. Встроенный `/init` и Debian `dash` работают в QEMU, не на плате. |
| E-Ink, WBF и температурные зависимости | [Стек E-Ink](eink-stack.md), [панель](../hardware/display.md) | Статическая цепочка до драйвера, извлечённый из OTA WBF и его интервалы проверены. Активный WBF, VCOM и порядок питания в runtime не подтверждены. |
| Зависимости от Android и минимальный Debian | [Android-зависимости](android-dependencies.md), [оценка Debian](../research/debian-feasibility.md) | Первый shell smoke не проверяет systemd, SSH, APT, обновление экрана или suspend. |

## Как читать и воспроизводить результаты

- [Источники и критерии достоверности](../research/sources.md),
  [внешние проекты и версии](../research/external-projects.md),
  [открытые вопросы](../research/unknowns.md) и [дорожная карта](../milestones/ROADMAP.md).
- **M0:** читать только разрешённые атрибуты через `tools/discovery`; разбор OTA,
  заголовков и ядра можно повторить отдельно, без устройства.
- **M1:** `tools/recovery/unpack_system.py`, `tools/root/rebuild_stock_recovery.py`
  и `tools/root/inspect_image.py` работают с локальными файлами. Инструмент
  `tools/recovery/verify_backup.py` проверяет уже полученные копии и не умеет
  читать устройство, прошивать или восстанавливать разделы.
- **M2:** [сборка и QEMU](../milestones/M2-ram-bringup.md#воспроизведение-mainline-на-хосте)
  работают на хосте. `tools/boot/sdm636-onyx-kontiki2-review.dts` — только
  заготовка для сверки DT, не готовый образ и не инструкция по загрузке.

В отчётах фиксируются версии, команды, ошибки, контрольные суммы публичных
входов и границы выводов. Успешный ответ протокола не равен выполнению кода;
данные из OTA не равны readback. Дампы, сырые логи и декомпиляция остаются
локально в `artifacts/`; уникальные идентификаторы и хэши live-бэкапов
не публикуются.
