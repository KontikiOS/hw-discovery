# Питание и wakeup

**VERIFIED_DEVICE**: `CONFIG_SUSPEND`, `PM_AUTOSLEEP`, `PM_WAKELOCKS`,
`CPU_IDLE`, `MSM_PM`; есть `state`, `autosleep`, `wakeup_count`, `system_sleep/`,
`wake_lock`, `wake_unlock`. Shell не читает `state`, `autosleep`, `wakeup_count`,
debugfs `wakeup_sources` и значительную часть PM sysfs. `mem_sleep` не найден.
Поддержка suspend в конфиге не подтверждает, что suspend-to-RAM или deep sleep
надёжны на этой сборке. Никто не инициировал suspend/resume в M0.

**VERIFIED_DEVICE**: cpuidle `msm_idle` / governor `qcom`, `wfi`, `ret`, `pc`
для CPU0 и CPU4. Latency CPU0: 42/63/376 µs; CPU4: 39/60/324 µs
(см. `power.txt`); `pc` имеет ненулевые счётчики, `ret` — 0 в срезе.
Это idle ядер, не доказательство выключения XO или SoC suspend. Runtime PM
виден по атрибутам; Hall — `control=auto`, `runtime_status=unsupported`,
`wakeup=enabled`. Список активных wake locks не собирался: произвольные теги
могут содержать информацию о приложениях; счётчик токенов не даёт атрибуции.

**VERIFIED_DEVICE**: SMB2 charger и PM660 Gen3 fuel gauge (`supplement.txt`);
shell не читает большинство `power_supply` атрибутов. Из разрешённых полей
`dumpsys battery`: USB powered, level 72/100, status=2 (charging),
health=2 (good), 4118 mV, 250 десятых °C, Li-ion, charge counter 2 161 643 µAh.
Max charging current 500 000 µA — лимит, не измеренный ток; заряд батареи
сейчас не следует делить на процент, чтобы получить паспортную ёмкость.
Live DT содержит battery profile с меткой `3150mah` (**VERIFIED_DEVICE**),
но точный физический pack и его фактическая ёмкость **UNKNOWN**.

**VERIFIED_DEVICE**: два пассивных чтения `/proc/stat` и `/proc/meminfo`,
2.22 с по `/proc/uptime`; 1.13% busy по суммарным jiffies, исключая idle+iowait.
`MemFree` 513 568→513 436 KiB, `MemAvailable` 1 451 720→1 451 596 KiB,
swap 1 048 572 KiB, свободна полностью. Это только два отсчёта USB-connected,
не постоянный polling, не фон без ADB, не измерение мощности.

**UNKNOWN**: какие vendor-сервисы обязательны для Wi‑Fi/BT runtime PM и
перехода в глубокий сон, фактическое wake от открытия, power draw и эффект
подсветки/радио. Note Air 1 достигает XO shutdown на отдельном mainline-порте
(**COMMUNITY_REPORTED**), не доказано для Kon‑Tiki 2.

**INFERRED**, проект Debian: один владелец политики suspend; `logind` и
delay inhibitors для сброса транзакций приложений и остановки display queue;
`kon-powerd` для Hall, frontlight и событий оборудования. На bring-up с
временным PID 1 — без автосна, затем отдельно проверить suspend/readable wake
stats, dark current/wake на отключённом USB, radio и крышку. Dev mode —
осознанный inhibit с ключевым SSH по USB; не обещать непрерывную SSH-сессию
через настоящий suspend. См. [архитектуру](../architecture/proposed-architecture.md).
