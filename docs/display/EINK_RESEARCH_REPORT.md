# Kon-Tiki 2 E-Ink: Mainline Linux Research Report

## Executive summary

**`VERIFIED_DEVICE`:** The Kon-Tiki 2 uses an ED078KH4-class E-Ink display path exposed by stock Android as a 1872×1404 panel, with a TC358762 at I²C `8-000b`, a MAX17135 at `8-0048`, and ONYX's `onyx_epdc_fb` software EPDC. Stock config has `CONFIG_DRM=n`; the panel is not a normal self-refreshing DRM panel.

**`VERIFIED_SOURCE`:** Linux 6.12 has the Qualcomm SDM636/660 display stack, the generic TC358762 DPI bridge, and the LM3630A backlight driver. The generic TC358762 driver configures a video/DPI output and is not the custom command-mode e-paper wire transport used by the public GlassineOS Note Air implementation.

**`INFERRED`:** A mainline path is technically plausible: MSM DPU/DSI command mode transports software-generated waveforms through TC358762 to the panel, while userspace computes the waveform frames. GlassineOS provides a substantial reference for this architecture, but its tested board is Note Air 1 and its panel/PMIC configuration must not be copied as Kon-Tiki 2 hardware truth.

**`UNKNOWN`:** The exact Kon-Tiki 2 GPIO map, DSI wire mode, TC358762 register table, PMIC preset/timing values, waveform binary, scanout format, and safe high-voltage sequence are not available in the local workspace. No panel operation was attempted.

## Evidence boundary

| Label | Evidence in this report |
|---|---|
| `VERIFIED_DEVICE` | Existing Kon-Tiki 2 discovery records: [`display.md`](../hardware/display.md), [`eink-stack.md`](../reverse-engineering/eink-stack.md), and the root README. Facts are from the captured stock device/OTA analysis already in this repository. |
| `VERIFIED_SOURCE` | Versioned Linux 6.12 source, public upstream sources, or public source code/patches. This means the source says so; it does not mean Kon-Tiki 2 runtime behavior was tested. |
| `COMMUNITY_REPORTED` | Public sibling-device artifacts or community documentation, including the Leaf stock DTS and GlassineOS's Note Air work. |
| `INFERRED` | An architectural conclusion derived from the above evidence, not a confirmed Kon-Tiki 2 implementation detail. |
| `UNKNOWN` | Not established by available artifacts or source evidence. |

No boot, I²C transaction, GPIO operation, register write, voltage measurement, refresh, or physical-device test was performed for this research.

## Confirmed Kon-Tiki 2 display facts

- **`VERIFIED_DEVICE`:** Active stock timing properties include `panel_name=ED078KH4`, `xres=1872`, `yres=1404`, `frame_rate=90`, `sdclk-frequency=40000000`, `panel_width=16`, and porches/sync values recorded in [`display.md`](../hardware/display.md).
- **`VERIFIED_DEVICE`:** Stock uses `onyx,sepdc` / `onyx_epdc_fb`, with `CONFIG_FB_ONYX_SOFTWARE_EPDC_SDM660_PERF`, `…USE_MIPI_SDM660`, and `…TCON_TYPE_LCDIF`; `CONFIG_DRM=n`.
- **`VERIFIED_DEVICE`:** TC358762 and MAX17135 are present at I²C addresses `8-000b` and `8-0048`; they are not the waveform TCON.
- **`VERIFIED_DEVICE`:** Stock exposes `fb0` as 1872×2808 virtual, 32 bpp, stride 7552 bytes and `fb1` as 640×960, 32 bpp, stride 2560 bytes. Exact page/plane ownership and pixel encoding are `UNKNOWN`; do not treat these values as a ready mainline scanout ABI.
- **`VERIFIED_SOURCE`:** The signed OTA analysis records a 284,075-byte WBF with 8 mode indices, 14 temperature intervals, and SHA-256 `4860192fc9a670fae8cc5f3db4e7fd7f49aa6db5c8f127eef31688d0ebcb0589`. The OTA itself is not present locally; no waveform was staged into this repository.
- **`UNKNOWN`:** The WBF selected at runtime, its panel-lot match, its checksum semantics beyond the recorded header, the active PMIC VCOM preset, and safe panel temperature fallback have not been independently re-derived from local stock artifacts.

## Architecture and reuse conclusion

**`VERIFIED_SOURCE`:** GlassineOS's Note Air 1 driver describes a software-TCON link: CPU-generated frames are sent over MIPI-DSI command mode through a TC358762, whose parallel outputs drive panel data/control pins. Its `epd` userspace engine parses WBF transition tables and emits one transport frame at a time. Its README explicitly warns that the software is hobby-grade, largely AI-assisted, not reviewed by subsystem experts, runs as root, and controls panel high voltage.

**`INFERRED`:** This architecture is the strongest candidate for Kon-Tiki 2 because its stock driver is also a software EPDC and the verified components include SDM636, TC358762, and MAX17135. The likely reuse boundary is the MSM/DSI transport and a software waveform engine—not the Note Air panel timings, GPIOs, PMIC values, or waveform.

**`VERIFIED_SOURCE`:** Upstream Linux 6.12 `drivers/gpu/drm/bridge/tc358762.c` sets up a DSI-to-DPI video bridge, uses video-mode DSI flags, and exposes a DPI connector. It is not a drop-in for GlassineOS's command-mode e-paper link.

**`VERIFIED_SOURCE`:** A public MAX17135 regulator/hwmon series posted in December 2026 targets an Onyx Leaf and explicitly describes the VCOM and sequencing values as few-write NVM presets. The series includes code paths that write volatile DVR (`0x08`) and timing registers. This differs from GlassineOS's conservative Note Air link driver, which only writes ENABLE (`0x09`) bits 0/1 and refuses mismatched VCOM/timing values. Neither implementation is automatically safe for Kon-Tiki 2.

## Public sibling-board evidence (not Kon-Tiki 2 values)

- **`COMMUNITY_REPORTED`:** The public Onyx Leaf release contains a stock SDM636/PM660 DTS. Its e-ink nodes use TC358762 and MAX17135 at the same I²C addresses and a `timing_index` of `10`; its display is reported as 1680×1264, so it is not the Kon-Tiki 2 panel configuration.
- **`VERIFIED_SOURCE`:** GlassineOS's Note Air DTS and link driver identify a separate 1872×1404 e-ink transport profile and include a TC358762 table named `tc358762_reg_1872x1404_es103_90hz`. Those are Note Air source facts only.
- **`COMMUNITY_REPORTED`:** The Leaf stock DTS and Note Air mainline DTS show matching signal GPIO numbers for the bridge and MAX17135 on those sibling boards. This convergence is useful for prioritizing future read-only verification, but it does not establish those GPIOs for Kon-Tiki 2.
- **`UNKNOWN`:** The Kon-Tiki 2's stock DTB is not locally available. Its own GPIO mapping and whether the TC358762 timing table matches the Note Air table remain unresolved.

See [GPIO map](GPIO_MAP.md) for the per-signal evidence and [source list](SOURCES.md) for versioned references.

## Blockers to safe first pixel

1. **`UNKNOWN`:** No local stock Kon-Tiki 2 DTB or driver image to recover the exact link/power properties.
2. **`UNKNOWN`:** No local Kon-Tiki 2 WBF or exact waveform-selected temperature source. Do not substitute a Leaf or Note Air WBF.
3. **`UNKNOWN`:** No confirmed Kon-Tiki 2 TLMM pin mapping or ownership safe to enable in the current kernel DTS.
4. **`UNKNOWN`:** No verified Kon-Tiki 2 TC358762 mode/register table or mainline MSM command-mode configuration.
5. **`UNKNOWN`:** No verified MAX17135 pre-flight expectations (VCOM, timing registers, fault state) for this panel. Do not bind a generic PMIC driver that can alter these values.
6. **`UNKNOWN`:** The stock framebuffer's actual ioctl structure field layout, queue/fence semantics, and buffer ownership have not been recovered; the 40-byte and 4-byte copy sizes alone do not define an ABI.
7. **`VERIFIED_DEVICE`:** The current KontikiOS mainline-review DTS keeps `&mdss` disabled and retains `gpio-reserved-ranges = <0 114>` due earlier TLMM safety investigations. This mask must not be changed as part of display work.

## Recommended implementation boundary

- **`INFERRED`:** Keep host-side waveform inspection, image conversion, test-pattern generation, and opaque ABI dumps entirely offline and deterministic.
- **`INFERRED`:** Keep a future kernel link driver opt-in and its high-voltage path disabled by default; do not instantiate a Kon-Tiki 2 DTS node until every pin, rail, mode, and guard has a Kon-Tiki 2 evidence source.
- **`INFERRED`:** Reuse Linux 6.12 MSM/DSI and LM3630A support only after checking the exact board wiring. Treat the upstream TC358762 DPI driver as a different use case.
- **`INFERRED`:** Evaluate GlassineOS `epd` as a waveform/transport reference, not as production-ready software and not as proof of Kon-Tiki 2 compatibility. Its fixed transport geometry, row mapping, WBF assumptions, and root/HV model need independent review.
- **`UNKNOWN`:** Whether the Kon-Tiki 2 panel's software-TCON wire geometry is the Note Air's 285×1423 RGB888 stream is unverified.

## Current output

This research branch adds the display documents and host-only tools indexed in the root [README](../../README.md). The separate `kernel` worktree, branch `eink-bringup`, records why no K2-specific panel driver/DTS patch is staged yet: the required K2 bridge mode/table and GPIO/power data are unknown, and copying the Note Air implementation would cause unverified bridge writes. The existing upstream TC358762 and LM3630A objects compile in the local Linux 6.12 build, but that is not a K2 panel validation.
