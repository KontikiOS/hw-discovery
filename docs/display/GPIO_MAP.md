# E-Ink GPIO Map and Evidence

## Kon-Tiki 2: currently verified

| Signal / device | Kon-Tiki 2 evidence | Status |
|---|---|---|
| TC358762 I²C client | I²C `8-000b` | **`VERIFIED_DEVICE`** |
| MAX17135 I²C client | I²C `8-0048` | **`VERIFIED_DEVICE`** |
| Bridge oscillator enable, mode, reset, core rail enable | No Kon-Tiki 2 stock DTB locally available | **`UNKNOWN`** |
| MAX17135 power-good, wakeup, VCOM control | No Kon-Tiki 2 stock DTB locally available | **`UNKNOWN`** |
| Bridge I/O/core/PMIC input supply mapping | No locally available Kon-Tiki 2 stock DTB / schematic | **`UNKNOWN`** |
| TLMM reserved ranges | Current KontikiOS review DTS retains `<0 114>` based on the separate M2 safety investigation | **`VERIFIED_SOURCE`** for the current review DTS; not a panel GPIO map |

**Do not place sibling-board GPIO numbers or supply values into the Kon-Tiki 2 DTS.** The current `gpio-reserved-ranges = <0 114>` mask is out of scope and must remain unchanged.

## Public sibling references (not Kon-Tiki 2 values)

The following values are recorded only to compare public SDM636 Onyx designs:

| Function | Leaf stock DTS raw value | Note Air mainline DTS | Evidence for those boards | K2 status |
|---|---:|---:|---|---|
| TC358762 core-enable GPIO | TLMM 45 (`vddc_12v_en_gpio`) | TLMM 45 (`vddc-gpios`) | **`COMMUNITY_REPORTED`** Leaf artifact; **`VERIFIED_SOURCE`** GlassineOS source | **`UNKNOWN`** |
| TC358762 reset | TLMM 42, active-low in Leaf DT flags | TLMM 42, active-low | Same | **`UNKNOWN`** |
| TC358762 mode0 / MD0 | TLMM 43 | TLMM 43 | Same | **`UNKNOWN`** |
| TC358762 oscillator enable | TLMM 55 | TLMM 55 | Same | **`UNKNOWN`** |
| MAX17135 power-good | TLMM 52 | TLMM 52 | Same | **`UNKNOWN`** |
| MAX17135 VCOM control | TLMM 106 | TLMM 106 | Same | **`UNKNOWN`** |
| MAX17135 wakeup | TLMM 93 | TLMM 93 | Same | **`UNKNOWN`** |
| Bridge I/O supply switch | TLMM 35 | TLMM 35 | Same | **`UNKNOWN`** |
| Frontlight enable | TLMM 76 | TLMM 76 | Same | **`UNKNOWN`** |
| TC358762 / MAX17135 I²C | I²C bus 8, addresses `0x0b` / `0x48` | I²C bus 8, addresses `0x0b` / `0x48` | Same | **`VERIFIED_DEVICE`** for K2 address/bus; pinctrl GPIOs **`UNKNOWN`** |

The Leaf and Note Air GPIO entries converge, but this only raises confidence that the vendors reused a board design across those sibling products. It does not prove that the Kon-Tiki 2 shares the same PCB revision, wiring, pin ownership, polarity, or rail topology.

## Source-derived rail facts (sibling boards only)

- **`VERIFIED_SOURCE`:** The Note Air DTS binds the bridge's 1.8-V and I/O supplies, a PMIC supply, and the bridge reset/core-enable/oscillator pins. It places bridge setup in a mainline DRM panel driver.
- **`COMMUNITY_REPORTED`:** The public Leaf DTS names a fixed I/O regulator on TLMM 35 and PMIC/bridge supply relationships. The Leaf panel is a different size and resolution.
- **`UNKNOWN`:** Exact Kon-Tiki 2 regulator phandles, allowed voltage ranges, load votes, rail ordering, and whether any pin is shared with another active device.

These are lineage references, not supply recommendations. Do not energize an unknown panel rail or configure a voltage from a sibling DTS.

## Verification path (future, read-only first)

1. Obtain the exact Kon-Tiki 2 stock DTB from an already-authorized local OTA or prior sanitized artifact; do not connect to or probe the reader as part of this offline research.
2. Decode it locally and record the complete bridge/PMIC node, referenced regulator nodes, TLMM phandles, flags, and pinctrl states.
3. Cross-check pin ownership against the same DTB and existing KontikiOS M2 GPIO safety notes.
4. Compare the candidate mapping with the board schematic or a documented K2-specific public source.
5. Keep each result tagged `VERIFIED_SOURCE` until independently confirmed on the Kon-Tiki 2. Device-level voltage/polarity measurements require a separately authorized and safe hardware procedure.

No register reads, GPIO requests, panel tests, or voltage measurements are authorized or performed by this document.
