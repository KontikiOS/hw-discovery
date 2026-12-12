# Power Management & Wakeup

**`VERIFIED_DEVICE`:** Stock config enables `CONFIG_SUSPEND`, `PM_AUTOSLEEP`, `PM_WAKELOCKS`, `CPU_IDLE`, and `MSM_PM`; sysfs exposes `state`, `autosleep`, `wakeup_count`, `system_sleep/`, `wake_lock`, and `wake_unlock` (most attributes and debugfs `wakeup_sources` are denied to UID 2000; `mem_sleep` is absent). Kernel config flags do not confirm reliable suspend-to-RAM or deep sleep behavior. No suspend/resume cycles were triggered in M0.

**`VERIFIED_DEVICE`:** `cpuidle` uses `msm_idle` / `qcom` governor with `wfi`, `ret`, and `pc` states on CPU0 (`42/63/376 µs` latency) and CPU4 (`39/60/324 µs` latency, `power.txt`); `pc` counters increment while `ret` was `0` during snapshot (core idle only, not proof of XO shutdown or full SoC suspend). Runtime PM attributes show `onyx-hall` with `control=auto`, `runtime_status=unsupported`, `wakeup=enabled`. Active kernel wakelock names were not captured to avoid leaking installed package activity.

**`VERIFIED_DEVICE` (Charging & Battery):** PM660 SMB2 charger and Gen3 fuel gauge bound (`supplement.txt`). `dumpsys battery` reports USB powered, `level=72/100`, `status=2` (charging), `health=2` (good), `4118 mV`, `250` tenths °C, Li-ion, charge counter `2,161,643 µAh`, max charging current `500,000 µA` (limit, not measured draw). Live DT contains a `3150mah` battery profile, though actual cell SKU and rated capacity remain `UNKNOWN`.

**`VERIFIED_DEVICE` (Passive CPU/Mem Check):** Two passive samples of `/proc/stat` and `/proc/meminfo` spaced `2.22 s` apart showed `1.13%` busy CPU jiffies (excluding idle+iowait), `MemFree` `513,568 → 513,436 KiB`, `MemAvailable` `1,451,720 → 1,451,596 KiB`, and `1,048,572 KiB` completely unused swap (USB-connected idle snapshot only, not power draw).

**`UNKNOWN`:** Mandatory vendor services for Wi-Fi/BT runtime PM, deep sleep XO shutdown (achieved on Note Air 1 in a separate mainline port — `COMMUNITY_REPORTED`, unverified on Kon-Tiki 2), cover open/close wake timing, and real power draw with frontlight/radios.

**`INFERRED` (KontikiOS Design Target):** Use a single suspend policy owner (`systemd-logind` with short delay inhibitors to quiesce display flushes) paired with `kon-powerd` managing Hall cover, frontlight channels, and hardware events. Keep auto-suspend off on initial RAM bring-up, isolate USB dev-mode SSH with explicit timeouts, and measure dark/battery current offline without USB attached. See [Proposed Architecture](https://github.com/KontikiOS/kontikios/blob/main/docs/architecture/proposed-architecture.md).
