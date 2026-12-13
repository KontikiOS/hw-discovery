# Kon-Tiki 2 E-Ink: Mainline Linux Research Report

> **Update:** The local OTA and factory kernel have since been analysed offline.
> Waveform extraction, bridge-table recovery, VCOM/temperature paths and the
> revised patch decision are in
> [K2_FACTORY_STATIC_ANALYSIS.md](K2_FACTORY_STATIC_ANALYSIS.md). Statements
> below that call the OTA opaque or the bridge table unrecovered are superseded.

## Executive summary

**`VERIFIED_DEVICE`:** The Kon-Tiki 2 uses an ED078KH4-class E-Ink display path exposed by stock Android as a 1872×1404 panel, with a TC358762 at I²C `8-000b`, a MAX17135 at `8-0048`, and ONYX's `onyx_epdc_fb` software EPDC. Stock config has `CONFIG_DRM=n`; the panel is not a normal self-refreshing DRM panel.

**`VERIFIED_SOURCE`:** Linux 6.12 has the Qualcomm SDM636/660 display stack, the generic TC358762 DPI bridge, and the LM3630A backlight driver. The generic TC358762 driver configures a video/DPI output and is not the custom command-mode e-paper wire transport used by the public GlassineOS Note Air implementation.

**`INFERRED`:** A mainline path is technically plausible: MSM DPU/DSI command mode transports software-generated waveforms through TC358762 to the panel, while userspace computes the waveform frames. GlassineOS provides a substantial reference for this architecture, but its tested board is Note Air 1 and its panel/PMIC configuration must not be copied as Kon-Tiki 2 hardware truth.

**`UNKNOWN`:** The active K2 DSI/TC358762 transport mode, TC358762 register table, actual PMIC VCOM preset, exact GPIO sequencing, waveform binary, and scanout format remain unresolved. Static GPIO/supply and timing properties were recovered from a local factory boot artifact, but no panel operation was attempted.

## Evidence boundary

| Label | Evidence in this report |
|---|---|
| `VERIFIED_DEVICE` | Existing Kon-Tiki 2 discovery records: [`display.md`](../hardware/display.md), [`eink-stack.md`](../reverse-engineering/eink-stack.md), and the root README. Facts are from the captured stock device/OTA analysis already in this repository. |
| `VERIFIED_SOURCE` | Versioned Linux 6.12 source, public upstream sources, or public source code/patches. This means the source says so; it does not mean Kon-Tiki 2 runtime behavior was tested. |
| `COMMUNITY_REPORTED` | Public sibling-device artifacts or community documentation, including the Leaf stock DTS and GlassineOS's Note Air work. |
| `INFERRED` | An architectural conclusion derived from the above evidence, not a confirmed Kon-Tiki 2 implementation detail. |
| `UNKNOWN` | Not established by available artifacts or source evidence. |

No boot, I²C transaction, GPIO operation, register write, voltage measurement, refresh, or physical-device test was performed. The boot image and DTB were examined offline only.

## Confirmed Kon-Tiki 2 display facts

- **`VERIFIED_DEVICE`:** Active stock timing properties include `panel_name=ED078KH4`, `xres=1872`, `yres=1404`, `frame_rate=90`, `sdclk-frequency=40000000`, `panel_width=16`, and porches/sync values recorded in [`display.md`](../hardware/display.md).
- **`VERIFIED_DEVICE`:** Stock uses `onyx,sepdc` / `onyx_epdc_fb`, with `CONFIG_FB_ONYX_SOFTWARE_EPDC_SDM660_PERF`, `…USE_MIPI_SDM660`, and `…TCON_TYPE_LCDIF`; `CONFIG_DRM=n`.
- **`VERIFIED_DEVICE`:** TC358762 and MAX17135 are present at I²C addresses `8-000b` and `8-0048`; they are not the waveform TCON.
- **`VERIFIED_SOURCE`:** The stock boot DTB confirms both nodes are `okay` on `/soc/i2c@c1b8000`; the TC node carries `timing_index = 3`. The corresponding K2 GPIO/supply tuples are in [GPIO_MAP.md](GPIO_MAP.md).
- **`VERIFIED_DEVICE`:** Stock exposes `fb0` as 1872×2808 virtual, 32 bpp, stride 7552 bytes and `fb1` as 640×960, 32 bpp, stride 2560 bytes. Exact page/plane ownership and pixel encoding are `UNKNOWN`; do not treat these values as a ready mainline scanout ABI.
- **`VERIFIED_SOURCE`:** Earlier signed-OTA analysis records a 284,075-byte WBF with 8 mode indices, 14 temperature intervals, and SHA-256 `4860192fc9a670fae8cc5f3db4e7fd7f49aa6db5c8f127eef31688d0ebcb0589`. This pass did not re-extract or parse those bytes.
- **`UNKNOWN`:** The WBF selected at runtime, its panel-lot match, its checksum semantics beyond the recorded header, the active PMIC VCOM preset, and safe panel temperature fallback have not been independently re-derived from local stock artifacts.

## Factory boot / DTB findings (static source only)

- **`VERIFIED_SOURCE`:** The allowlisted local `small_safe_backup/boot.img` is a legacy Android boot image (header v0, 4 KiB page, no ramdisk), SHA-256 `c7ca649bd58b234359d5d9fd68ce95eeb155a749f7f20c6ff51a1635e9010fc4`. Offline extraction found one 300,808-byte FDT, SHA-256 `f41ce09a488883e0ec7df9433340e401c29bb9b4562c26edbe38330a796d4f12`. These are static artifact facts, not runtime verification.
- **`VERIFIED_SOURCE`:** The FDT confirms `/eink-timings`: `ED078KH4`, 1872×1404, 90 Hz, 40 MHz SDCLK, horizontal margins 10/70, vertical margins 4/14, and sync 15/1. `/sepdc` is `okay` with `panel-pwrdown-delay = 100`.
- **`VERIFIED_SOURCE`:** The bridge node is `onyx,tc358762` at I²C `8-000b`, `status = okay`, `timing_index = 3`; the PMIC node is `Maxim,max17135` at `8-0048`. GPIO and regulator tuples are recorded in [GPIO_MAP.md](GPIO_MAP.md).
- **`VERIFIED_SOURCE`:** The DTB contains an MDSS profile named `nt35695b truly fhd command mode`: 1872×1404 at 90 Hz, two data lanes, HFP/HBP/HSW 96/1/16 and VFP/VBP/VSW 4/1/1. The profile's active connection to the `sepdc`/TC358762 path is **not established**. The DSI PHY values and the bridge table selected by `timing_index = 3` are not a validated mainline configuration.
- **`VERIFIED_SOURCE`:** The stock kernel image contains legacy MAX17135 helper/property strings for timing1–8, V3P3 power-up/down and power-good wait, as well as the WBF filename. This does not reveal the vendor driver's exact call order or the TC358762 table.

## Current local-artifact availability

- **`VERIFIED_SOURCE`:** `KonOS-edl/artifacts/external/update.upx` is present and 1,933,152,345 bytes, matching the pinned OTA length in `tools/discovery/inspect_ota.py`, but it remains opaque/encrypted. That extractor fetches key material over the network; it was not run and no key was retrieved or inspected.
- **`VERIFIED_SOURCE`:** Targeted filename searches outside excluded dump trees found no standalone K2 WBF or loose display module. The historical WBF metadata above cannot be freshly checked with the local parser until an already-decrypted, allowlisted waveform is available.
- **`VERIFIED_SOURCE`:** No raw eMMC/user-area image, user data, keys, or unique identifiers were inspected. The only partition image read was the explicitly allowlisted boot image; the OTA candidate was checked only for format/size metadata. Unrelated dumps were excluded.

## Architecture and reuse conclusion

**`VERIFIED_SOURCE`:** GlassineOS's Note Air 1 driver describes a software-TCON link: CPU-generated frames are sent over MIPI-DSI command mode through a TC358762, whose parallel outputs drive panel data/control pins. Its `epd` userspace engine parses WBF transition tables and emits one transport frame at a time. Its README explicitly warns that the software is hobby-grade, largely AI-assisted, not reviewed by subsystem experts, runs as root, and controls panel high voltage.

**`INFERRED`:** This architecture is the strongest candidate for Kon-Tiki 2 because its stock driver is also a software EPDC and the verified components include SDM636, TC358762, and MAX17135. The likely reuse boundary is the MSM/DSI transport and a software waveform engine—not the Note Air panel timings, GPIOs, PMIC values, or waveform.

**`VERIFIED_SOURCE`:** Upstream Linux 6.12 `drivers/gpu/drm/bridge/tc358762.c` sets up a DSI-to-DPI video bridge, uses video-mode DSI flags, and exposes a DPI connector. It is not a drop-in for GlassineOS's command-mode e-paper link.

**`VERIFIED_SOURCE`:** The K2 DTB has a vendor I²C `onyx,tc358762` node with `timing_index = 3`; GlassineOS's Note Air driver uses a separately programmed table at index 10. The common chip and GPIO numbering do not make those register tables interchangeable.

**`VERIFIED_SOURCE`:** A public MAX17135 regulator/hwmon series posted in December 2026 targets an Onyx Leaf and explicitly describes the VCOM and sequencing values as few-write NVM presets. The series includes code paths that write volatile DVR (`0x08`) and timing registers. This differs from GlassineOS's conservative Note Air link driver, which only writes ENABLE (`0x09`) bits 0/1 and refuses mismatched VCOM/timing values. Neither implementation is automatically safe for Kon-Tiki 2.

## Public sibling-board evidence (not Kon-Tiki 2 values)

- **`COMMUNITY_REPORTED`:** The public Onyx Leaf release contains a stock SDM636/PM660 DTS. Its e-ink nodes use TC358762 and MAX17135 at the same I²C addresses and a `timing_index` of `10`; its display is reported as 1680×1264, so it is not the Kon-Tiki 2 panel configuration.
- **`VERIFIED_SOURCE`:** GlassineOS's Note Air DTS and link driver identify a separate 1872×1404 e-ink transport profile and include a TC358762 table named `tc358762_reg_1872x1404_es103_90hz`. Those are Note Air source facts only.
- **`COMMUNITY_REPORTED`:** The Leaf stock DTS and Note Air mainline DTS show matching signal GPIO numbers for the bridge and MAX17135 on those sibling boards. This convergence is useful for prioritizing future read-only verification, but it does not establish those GPIOs for Kon-Tiki 2.
- **`VERIFIED_SOURCE`:** The local K2 boot DTB independently confirms the matching bridge/MAX17135 GPIO numbers and the GPIO-35 I/O rail switch. The K2 values are recorded separately from sibling evidence in [GPIO_MAP.md](GPIO_MAP.md).
- **`UNKNOWN`:** Whether the K2 TC358762 table at index 3 shares any register values with Note Air index 10 remains unknown; do not substitute the Note Air table.

See [GPIO map](GPIO_MAP.md) for the per-signal evidence, [reuse matrix](DRIVER_REUSE_MATRIX.md) for concrete source/API findings, and [source list](SOURCES.md) for versioned references.

## Blockers to safe first pixel

1. **`UNKNOWN`:** No real K2 WBF or exact runtime-selected waveform/temperature source. Do not substitute a Leaf or Note Air WBF.
2. **`UNKNOWN`:** No K2 TC358762 register table corresponding to `timing_index = 3`, nor evidence proving which MDSS DSI profile is active for E-Ink.
3. **`UNKNOWN`:** Although GPIOs and rails are recorded from the factory DTB, active pinctrl ownership and the stock driver's sequencing/error rollback are not recovered. The current review DTS reserves GPIOs 0–113; that mask must remain unchanged.
4. **`UNKNOWN`:** The actual MAX17135 VCOM calibration and fault/preflight policy are not in the DTB. Do not bind the v2 proposal with the K2 legacy VCOM constraints or write any PMIC value.
5. **`UNKNOWN`:** The stock framebuffer's actual ioctl structure field layout, queue/fence semantics, and buffer ownership have not been recovered; the 40-byte and 4-byte copy sizes alone do not define an ABI.
6. **`VERIFIED_DEVICE`:** The current KontikiOS mainline-review DTS keeps `&mdss` disabled and retains `gpio-reserved-ranges = <0 114>` due earlier TLMM safety investigations. This mask must not be changed as part of display work.

## Recommended implementation boundary

- **`INFERRED`:** Keep host-side waveform inspection, image conversion, test-pattern generation, and opaque ABI dumps entirely offline and deterministic.
- **`INFERRED`:** Keep a future kernel link driver opt-in and its high-voltage path disabled by default; do not instantiate a Kon-Tiki 2 DTS node until every pin, rail, mode, and guard has a Kon-Tiki 2 evidence source.
- **`INFERRED`:** Reuse Linux 6.12 MSM/DSI and LM3630A support only after checking the exact board wiring. Treat the upstream TC358762 DPI driver as a different use case.
- **`INFERRED`:** Evaluate GlassineOS `epd` as a waveform/transport reference, not as production-ready software and not as proof of Kon-Tiki 2 compatibility. Its fixed transport geometry, row mapping, WBF assumptions, and root/HV model need independent review.
- **`UNKNOWN`:** Whether the Kon-Tiki 2 panel's software-TCON wire geometry is the Note Air's 285×1423 RGB888 stream is unverified.

## Current output

This research branch records the static factory-boot findings and host-only tools indexed in the root [README](../../README.md). No K2-specific driver/DTS patch was prepared: GPIOs are now known, but the K2 bridge table, active DSI path, actual VCOM, and waveform remain unavailable. The separate kernel worktree was not changed; existing upstream TC358762/LM3630A compilation is not K2 panel validation.
