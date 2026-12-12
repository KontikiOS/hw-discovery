# M1 — Access & Recovery Gate Plan (Historical Baseline)

> [!NOTE]
> Actual observed M1 execution results — including stock RAM boot, offline OTA CMS verification, and recovery reconstruction — are recorded in [M1 Report](M1-report.md). Full Sahara/Firehose validation and eMMC backup/write testing live in [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery).

This document defines the original pre-EDL recovery and root safety gates independent of temporary `fastboot boot` bring-up:

1. **Offline verification (no root):** Confirm exact OTA fingerprint match, extract `boot.img` and DTB, verify full OTA CMS signatures against device `otacerts.zip`, and reconstruct `stock-recovery.img` from the signed delta.
2. **Owner readiness:** Confirm stable USB cable/power, encrypted local backup storage off-host, and explicit consent before any bootloader/EDL mode transition. Do not alter secure boot or lock state.
3. **Return path verification:** Confirm clean entry/exit from EDL (`adb -d reboot edl` + forced Power reset) before testing any Firehose programmer. Never blindly test unknown loaders, auth bypasses, or hardware PCB shorts.
4. **Read-only backup & structural verification:** Capture non-personal boot/GPT images first with duplicate-read verification; exclude RPMB, keys, and per-device radio/calibration data from public artifacts.
5. **Go/no-go boundary:** Never overwrite `XBL`, `ABL`, `GPT`, or `vbmeta` without verified recovery infrastructure on target hardware.

See [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery), [Boot Chain](../reverse-engineering/boot-chain.md), and [Open Questions (`kontikios`)](https://github.com/KontikiOS/kontikios/blob/main/docs/research/unknowns.md).
