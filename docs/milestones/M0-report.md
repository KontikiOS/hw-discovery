# M0 — Hardware Discovery & Porting Research

Один Kon‑Tiki 2, `2026‑12‑11`, Android 10, сборка 3.3.2‑mc от 2024‑10‑30.
M0 остановился на исследовании. Использовался ADB shell UID 2000, SELinux
Enforcing; не выполнялись root, reboot, EDL/fastboot/recovery, flash/remount,
записи sysfs, app/settings changes или аппаратные тесты. APK/JAR/ELF — только
штатные системные файлы, не содержимое приложений пользователя.

1. **Спецификация — VERIFIED_DEVICE.** SDM636 ревизии 1.0, ARM64 4+4,
   1.6128/1.8048 ГГц, профиль платы Nova3 V01, PM660+PM660L, `MemTotal`
   2 808 028 KiB, eMMC Samsung ID 0x15 `DX68MB` 31.27 GB, дисплей
   ED078KH4 1872×1404, TC358762/MAX17135, FocalTech touch, LM3630A warm/white,
   Hall без `SW_LID`, fuel gauge Gen3, Qualcomm DWC3. GPU Adreno 509 и
   WLAN WCN3990 — **INFERRED**; DT BT WCN3990 — **VERIFIED_DEVICE**.
   Подробности и границы: [hardware](../hardware/overview.md).
2. **Boot — VERIFIED_DEVICE / INFERRED.** `orange` + `flash.locked=0`,
   `veritymode=enforcing`, 48 разделов, `boot/recovery/vbmeta`, A-only/
   non-dynamic по layout. Qualcomm PBL → XBL → ABL → boot/recovery →
   Linux+DT → Android. **VERIFIED_SOURCE**: точный официальный OTA содержит
   boot v0, page 4096, gzip kernel + DTB, без ramdisk. Installed boot hash,
   recovery ramdisk, fuses и RAM boot не подтверждены.
   [Boot chain](../reverse-engineering/boot-chain.md), [layout](../reverse-engineering/partition-layout.md).
3. **E-Ink — VERIFIED_DEVICE, статический анализ.** ONYX SDK → расширенный
   Android View → Binder SurfaceFlinger; redraw отдельным Surface JNI путём.
   В `libsurfaceflinger` найден прямой fb0 ioctl; OTA ядро подтверждает
   обработку update и ожидание по marker. Kernel SEPDC, MDSS/DSI, bridge и
   panel; WBF path и thermal sources найдены, но WBF закрыт для shell.
   Alignment, ownership и power sequencing неизвестны.
   [Цепочка, modes и ABI](../reverse-engineering/eink-stack.md).
4. **Совместимость — INFERRED / VERIFIED_SOURCE.** glibc ABI floor Linux 3.7
   подтверждён ELF note выбранного arm64 пакета. Stock 4.4.194 без DEVTMPFS и
   FHANDLE не штатная цель для Debian systemd 257/udev. Путь B — headless на
   временном init после M1, C лишь при нужной зависимости, D — целевой.
   [Матрица A/B/C/D по компонентам](../research/debian-feasibility.md).
5. **P0 блокеры:** не подтверждён безопасный возврат; неизвестны RAM boot и
   соответствующие исходники stock; panel-specific LUT/температура/VCOM и полный refresh ABI;
   ограниченный stock kernel и потенциальные vendor firmware/daemon
   зависимости. [Android dependency map](../reverse-engineering/android-dependencies.md).
6. **Нерешённое — UNKNOWN.** Kernel cmdline/raw DTB недоступны, полная
   геометрия/метаданные GPT и policy AVB не извлечены. Нативный Wi‑Fi/BT,
   USB Ethernet, реальный suspend и wake крышкой не тестировались.
   [Приоритеты](../research/unknowns.md).
7. **Root и восстановление.** **COMMUNITY_REPORTED** Magisk, вход в
   recovery и EDL-чтение Kon‑Tiki 2. Для этого экземпляра root и
   восстановление **UNKNOWN**, полного подтверждённого восстановления
   той же модели не найдено. [Таблица EDL](../reverse-engineering/edl.md).
8. **Архитектура — INFERRED.** Debian arm64/SSH, два независимых display
   backend, пользовательские Rust сервисы, `logind` только с пригодным
   ядром, `kon-powerd` для lid/light, маленький Bionic sidecar лишь при
   доказанной необходимости. [Схема](../architecture/proposed-architecture.md).
9. **Milestones.** M1 readiness → M2 headless → M3 E-Ink → M4 power →
   M5 mainline → M6 release; дерево GlassineOS Note Air 1 (иная панель и
   touch) — ближайшая основа для исходников, не бинарный донор.
   [Дорожная карта](ROADMAP.md), [внешние источники](../research/external-projects.md).

## Когда владелец вернётся домой

1. Оставить читалку в текущем рабочем Android: не делать update/factory reset,
   не загружать чужой `boot`/`recovery`, не пытаться вручную входить в EDL.
2. Сохранить личные книги и заметки самостоятельно привычным штатным способом,
   вне `KonOS`. Подготовить стабильное питание, проверенный data-кабель и место
   на локальном носителе (не менее ~35 GB на один user-area backup, больше на
   повторное чтение и OTA).
3. Сверить в Android версию 3.3.2‑mc и модель, не публикуя фото с серийником.
   Boot из официального OTA уже извлечён; полный OTA можно сохранить на ПК
   как архив с хэшем, не копируя на читалку. Запросить у поддержки прошивку
   восстановления и инструкции именно для Kon‑Tiki 2 (в OTA нет recovery/vbmeta).
4. Решить, допустим ли **отдельный** контролируемый M1 и есть ли запасная
   плата/сервис для проверки восстановления. До согласования не давать
   согласия на запись, root или вход в сервисные режимы. Без безопасного
   возврата продолжать офлайн-проверки, а не угадывать loader или pinout.

[Источники, команды, stderr и локальные артефакты](../research/sources.md).
