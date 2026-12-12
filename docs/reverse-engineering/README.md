# Reverse Engineering — ONYX BOOX Kon-Tiki 2

**Target release:** Android 10, `3.3.2-mc` (build `13752`), Qualcomm SDM636. Findings apply to this specific build and inspected unit rather than all ONYX BOOX hardware.
**Goal:** Support native Debian 13 ARM64 on **KontikiOS** without replacing the stock Qualcomm boot chain.

| Subsystem | Documentation | Verification Boundary |
|---|---|---|
| SoC, memory, storage, power, display, touch | [Hardware Overview](../hardware/overview.md) · [M0 Report](../milestones/M0-report.md) | Live Android sysfs/DT inventory and static bindings; does not prove mainline peripheral operation. |
| Boot chain, Android boot v0, ABL, OTA, signatures | [Boot Chain](boot-chain.md) · [OTA Verification & Recovery Reconstruction](../milestones/M1-report.md#stock-recovery-reconstructed-offline-from-signed-ota-verified_source) | Full OTA verified against device certificate store (`CMS Verification successful`); ABL RAM boot behavior further probed in `kernel`. |
| eMMC, GPT & partitions | [Partition Layout](partition-layout.md) · [M1 Report](../milestones/M1-report.md) | Live sysfs geometry matched `48` partitions (`61,071,360` sectors). Live EDL GPT/backup/write validation is in [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery). |
| Vendor kernel, DT, USB & RAM boot | [Stock Kernel](kernel.md) · [Mainline Feasibility (`kernel`)](https://github.com/KontikiOS/kernel/blob/main/docs/research/mainline-feasibility.md) | ABL passes DT `chosen` args and initrd bounds (`skip_initramfs` active on stock boot). |
| E-Ink pipeline, WBF & thermal policy | [E-Ink Stack](eink-stack.md) · [Display Hardware](../hardware/display.md) | Static framework/SurfaceFlinger/kernel chain traced; OTA `/waveform/eink_waveform.wbf` extracted & CRC-verified. Active runtime WBF/VCOM unprobed. |
| Android dependencies & Debian compatibility | [Android Dependencies](android-dependencies.md) · [Debian Feasibility (`kontikios`)](https://github.com/KontikiOS/kontikios/blob/main/docs/research/debian-feasibility.md) | Baseline glibc ABI floor verified offline; full systemd/udev/radio stack unverified on device. |

## Reproducing Offline Analysis

- See [Sources & Evidence Criteria](https://github.com/KontikiOS/kontikios/blob/main/docs/research/sources.md), [External Projects](https://github.com/KontikiOS/kontikios/blob/main/docs/research/external-projects.md), [Open Questions](https://github.com/KontikiOS/kontikios/blob/main/docs/research/unknowns.md), and [Roadmap](https://github.com/KontikiOS/kontikios/blob/main/docs/milestones/ROADMAP.md).
- **M0:** Collect allowlisted attributes via `tools/discovery/collect.py`; replay OTA/kernel analysis offline with `inspect_ota.py` and `inspect_boot.py`.
- **M1:** Reconstruct `stock-recovery.img` from signed OTA via `tools/root/rebuild_stock_recovery.py` and verify boot headers with `tools/root/inspect_image.py`.
- Keep raw captures, decompilations, and live dumps strictly in gitignored `artifacts/`.
