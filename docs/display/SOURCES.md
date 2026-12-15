# Display Research Sources

Source URLs are pinned where the upstream project exposes stable commit references. A source tag describes what the cited source establishes; it does not elevate a sibling-board fact to Kon-Tiki 2 evidence.

## Local Kon-Tiki 2 records

| Source | Evidence used |
|---|---|
| [`docs/hardware/display.md`](../hardware/display.md) | **`VERIFIED_DEVICE`:** panel name/timings, I²C identities, framebuffers, stock DRM absence, frontlight. |
| [`docs/reverse-engineering/eink-stack.md`](../reverse-engineering/eink-stack.md) | **`VERIFIED_DEVICE` / `VERIFIED_SOURCE`:** stock app-to-EPDC path, ioctl copy sizes, OTA WBF metadata and hash, known ABI gaps. |
| Local allowlisted stock boot image and embedded FDT (details/hashes in [research report](EINK_RESEARCH_REPORT.md)) | **`VERIFIED_SOURCE`:** static factory `/eink-timings`, `sepdc`, MDSS profile, TC358762/MAX17135 nodes, GPIOs and supply phandles; no runtime claim. |
| [`docs/reverse-engineering/kernel.md`](../reverse-engineering/kernel.md) | **`VERIFIED_DEVICE` / `VERIFIED_SOURCE`:** stock kernel/config findings and limits. |
| `kernel/docs/milestones/M2-evidence.md` and `kernel/tools/boot/sdm636-onyx-kontiki2-review.dts` | **`VERIFIED_SOURCE`:** current GPIO safety investigation and review-DTS policy; not stock panel GPIO evidence. |

## GlassineOS Note Air reference

| Source | Evidence used |
|---|---|
| [GlassineOS Linux, commit `9737e10c1c8511b147fc5183e4f3d90ac1494c86`](https://github.com/GlassineOS/linux/tree/9737e10c1c8511b147fc5183e4f3d90ac1494c86) | **`VERIFIED_SOURCE`:** public SDM636/660 mainline-oriented board work; Note Air values are specific to that board. |
| [Note Air e-ink driver](https://github.com/GlassineOS/linux/blob/9737e10c1c8511b147fc5183e4f3d90ac1494c86/drivers/gpu/drm/panel/panel-onyx-na1-link.c) | **`VERIFIED_SOURCE`:** DSI command mode, two-lane 285×1423 RGB888 transport, TC358762 register table, MAX17135 safety checks and default-off HV parameter. |
| [Note Air DTS](https://github.com/GlassineOS/linux/blob/9737e10c1c8511b147fc5183e4f3d90ac1494c86/arch/arm64/boot/dts/qcom/sdm636-onyx-noteair.dts) | **`VERIFIED_SOURCE`:** Note Air GPIO/regulator/DSI/bridge/PMIC wiring; not Kon-Tiki 2 wiring. |
| [Note Air e-ink DT binding](https://github.com/GlassineOS/linux/blob/9737e10c1c8511b147fc5183e4f3d90ac1494c86/Documentation/devicetree/bindings/display/panel/onyx%2Cnoteair-eink-link.yaml) | **`VERIFIED_SOURCE`:** public schema and property names for the Note Air link. |
| [GlassineOS/epd, commit `5b29835`](https://github.com/GlassineOS/epd/tree/5b29835) | **`VERIFIED_SOURCE`:** userspace waveform engine, DRM streamer, fixed geometry, parser and tests. Its README cautions that the project is hobby-grade and not subsystem-reviewed. |

## Public sibling-device stock artifacts

| Source | Evidence used |
|---|---|
| [Onyx Leaf stock DTS release `w1`](https://codeberg.org/farooqkz/onyx-boox-leaf-thingies/releases/tag/w1) (`device.dts`) | **`COMMUNITY_REPORTED`:** released SDM636 Leaf DTS with `onyx,tc358762`, `Maxim,max17135`, `eink-timings`, and `onyx,sepdc` nodes. Leaf resolution differs from Kon-Tiki 2. |
| [Leaf kernel config](https://codeberg.org/farooqkz/onyx-boox-leaf-thingies/src/branch/main/config) | **`COMMUNITY_REPORTED`:** Leaf stock config uses `CONFIG_FB_ONYX_SOFTWARE_EPDC_SDM660_PERF` and disables DRM. |
| [Nura Eco Onyx Boox Leaf page](https://wiki.nura.eco/wiki/Onyx_Boox_Leaf) | **`COMMUNITY_REPORTED`:** sibling SoC, panel, bridge/PMIC and mainline status overview; page warns some findings may be incomplete. |

## WBF format references

| Source | Evidence used |
|---|---|
| [GlassineOS `epd-engine.c`](https://github.com/GlassineOS/epd/blob/5b29835/src/epd-engine.c) | **`VERIFIED_SOURCE`:** WBF header offsets, mode/temp pointer tables, RLE toggle/end markers, 2-bit phase unpacking. |
| [fread-ink/inkwave, commit `ebc27ae`](https://github.com/fread-ink/inkwave/tree/ebc27ae) | **`VERIFIED_SOURCE`:** public WBF inspection code/header fields; `.wrf` data offset note is format-specific and not assumed by this repo's parser. |
| [yobert/swtcon, commit `f0fde05`](https://github.com/yobert/swtcon/tree/f0fde05) | **`VERIFIED_SOURCE`:** an independent Rust WBF parser for reMarkable 2. Its panel-specific assumptions are not transferred to ONYX. |

## MAX17135 public series

| Source | Evidence used |
|---|---|
| [MAX17135 v2 cover letter, LKML mirror](https://lore-kernel.gnuweeb.org/lkml/20261209-max17135-v2-0-83c7d4e04dba@gmail.com/T/) | **`VERIFIED_SOURCE`:** December 2026 series description and stated Leaf test coverage. |
| [MAX17135 v2 regulator driver patch](https://lore-kernel.gnuweeb.org/lkml/20261209-max17135-v2-2-83c7d4e04dba@gmail.com/raw) | **`VERIFIED_SOURCE`:** proposed regulator implementation; it includes volatile DVR/timing writes and resume restore. Review code before any reuse. |
| [MAX17135 v2 binding patch](https://lore-kernel.gnuweeb.org/lkml/20261209-max17135-v2-1-83c7d4e04dba@gmail.com/raw) | **`VERIFIED_SOURCE`:** proposed regulators, GPIOs and optional sequencing DT properties. |
| [MAX17135 datasheet (Analog Devices)](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX17135.pdf) | **`VERIFIED_SOURCE`:** electrical/register semantics. The datasheet does not identify this panel's calibrated VCOM. |

## Linux 6.12 references inspected locally

The paths below are in the local source tree at `kernel/artifacts/analysis/m3/inputs/linux-6.12`, version 6.12.0. Their presence is **`VERIFIED_SOURCE`**, not a claim of runtime success:

- `arch/arm64/boot/dts/qcom/sdm636.dtsi`, `sdm660.dtsi`, `pm660.dtsi`, `pm660l.dtsi`
- `drivers/gpu/drm/bridge/tc358762.c`
- `drivers/gpu/drm/msm/dsi/dsi_host.c`, `drivers/gpu/drm/msm/dsi/dsi_manager.c`
- `drivers/video/backlight/lm3630a_bl.c`
- `drivers/gpu/drm/panel/Kconfig`, `drivers/gpu/drm/panel/Makefile`
- `drivers/regulator/` and `drivers/hwmon/` contain no MAX17135 driver in this source version.

## Source availability caveat

**`VERIFIED_SOURCE`:** An allowlisted local stock boot image and its embedded FDT were analyzed offline; the extracted binary and full decompilation are not committed. The local `KonOS-edl/artifacts/external/update.upx` is present but was not decrypted because doing so would require accessing key material; no key was retrieved or inspected. No standalone K2 WBF or loose display module was found in the inspected allowed paths. No raw eMMC/user-area image or unrelated partition dump was opened. The public Leaf artifact remains sibling-only evidence.
