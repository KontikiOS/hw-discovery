# E-Ink GPIO Map and Evidence

## Kon-Tiki 2: factory-DTB evidence

**`VERIFIED_SOURCE` (static only):** One FDT was extracted from the allowlisted local stock boot image `small_safe_backup/boot.img`. The boot image SHA-256 is `c7ca649bd58b234359d5d9fd68ce95eeb155a749f7f20c6ff51a1635e9010fc4`; the embedded 300,808-byte FDT SHA-256 is `f41ce09a488883e0ec7df9433340e401c29bb9b4562c26edbe38330a796d4f12`. This does not establish which pin states were active at runtime.

The GPIO controller is `/soc/pinctrl@03000000` (`qcom,sdm660-pinctrl`, phandle `0xa1`, two GPIO cells).

| Signal / device | Factory DTB value | Status / caveat |
|---|---|---|
| TC358762 | I²C bus 8, address `0x0b`, node status `okay`; `timing_index = 3` | **`VERIFIED_SOURCE`**. The table selected by the index is not in the DTB. |
| TC358762 VDDC enable | `vddc_12v_en_gpio = <0xa1 45 0>` | **`VERIFIED_SOURCE`**. Preserve the legacy property name; rail semantics/polarity need driver confirmation. |
| TC358762 reset | `reset_gpio = <0xa1 42 1>` | **`VERIFIED_SOURCE`**. Raw DT flag cell is `1`; how the vendor driver consumes it was not recovered. |
| TC358762 mode0 / oscillator | `mode0_gpio = <0xa1 43 0>`; `osc_enable_gpio = <0xa1 55 0>` | **`VERIFIED_SOURCE`**. |
| MAX17135 | I²C bus 8, address `0x48`, node status `okay` | **`VERIFIED_SOURCE`**, consistent with the previously captured device address. |
| MAX17135 POK / VCOM control / wakeup | `gpio_pmic_pwrgood = <0xa1 52 0>`; `gpio_pmic_vcom_ctrl = <0xa1 106 0>`; `gpio_pmic_wakeup = <0xa1 93 0>` | **`VERIFIED_SOURCE`**. These are legacy vendor properties, not the upstream v2 binding names. |
| Bridge/PMIC shared rails | `vdd1v8` → `pm660_l11` (1.78–1.95 V constraints); `vddio` → fixed 3.3 V regulator on GPIO 35; `panelvdd` / PMIC `vdd` → `pm660l_l8` (3.0–3.4 V constraints; PMIC `vdd_uV = 3.0 V`) | **`VERIFIED_SOURCE`**. The fixed `vddio` regulator is active-high and takes input from `onyx-vsys`, a 1.8 V GPIO-regulator switched by GPIO 40. Constraints are not proof of actual measured rails. |
| Frontlight | LM3630A at I²C bus 6, address `0x38`; `lm3630,en_gpio = <0xa1 76 0>`; supply `onyx-vsys` | **`VERIFIED_SOURCE`** for static wiring; runtime brightness behavior is separate. |
| TLMM reserved ranges | Current KontikiOS review DTS retains `<0 114>` based on the separate M2 safety investigation | **`VERIFIED_SOURCE`** for the review DTS; do not change this mask as part of display work. |

**Do not place sibling-board GPIO numbers or supply values into the Kon-Tiki 2 DTS.** The current `gpio-reserved-ranges = <0 114>` mask is out of scope and must remain unchanged.

### MAX17135 stock DT values

- **`VERIFIED_SOURCE`:** Power-up properties, in the order GVEE, NEG, POS, GVDD: `<0 10 20 25>`. Power-down properties, in the order GVDD, POS, NEG, GVEE: `<0 3 10 20>`. `max_wait = 24`.
- **`VERIFIED_SOURCE`:** These eight timing values match the Note Air values documented by GlassineOS, but the K2 bridge uses `timing_index = 3` while the Note Air bridge table is index 10. Neither match authorizes copying the Note Air table or its VCOM.
- **`VERIFIED_SOURCE`:** K2's VCOM regulator constraints decode as `-4,325,000` to `-500,000` µV. This is a broad permitted range, not the PMIC's calibrated DVR value.
- **`UNKNOWN`:** The old driver's exact GPIO toggle/register-write order and the actual factory VCOM value are not recoverable from the DTB alone.

## Public sibling references (not Kon-Tiki 2 values)

The following values are recorded only to compare public SDM636 Onyx designs:

| Function | Leaf stock DTS raw value | Note Air mainline DTS | Evidence for those boards | K2 status |
|---|---:|---:|---|---|
| TC358762 core-enable GPIO | TLMM 45 (`vddc_12v_en_gpio`) | TLMM 45 (`vddc-gpios`) | **`COMMUNITY_REPORTED`** Leaf artifact; **`VERIFIED_SOURCE`** GlassineOS source | **`VERIFIED_SOURCE`** |
| TC358762 reset | TLMM 42, DT flag `1` | TLMM 42, active-low | Same | **`VERIFIED_SOURCE`** for K2 raw DT tuple; vendor polarity handling unknown |
| TC358762 mode0 / MD0 | TLMM 43 | TLMM 43 | Same | **`VERIFIED_SOURCE`** |
| TC358762 oscillator enable | TLMM 55 | TLMM 55 | Same | **`VERIFIED_SOURCE`** |
| MAX17135 power-good | TLMM 52 | TLMM 52 | Same | **`VERIFIED_SOURCE`** |
| MAX17135 VCOM control | TLMM 106 | TLMM 106 | Same | **`VERIFIED_SOURCE`** |
| MAX17135 wakeup | TLMM 93 | TLMM 93 | Same | **`VERIFIED_SOURCE`** |
| Bridge I/O supply switch | TLMM 35 | TLMM 35 | Same | **`VERIFIED_SOURCE`** |
| Frontlight enable | TLMM 76 | TLMM 76 | Same | **`VERIFIED_SOURCE`** |
| TC358762 / MAX17135 I²C | I²C bus 8, addresses `0x0b` / `0x48` | I²C bus 8, addresses `0x0b` / `0x48` | Same | **`VERIFIED_DEVICE`** for runtime address/bus and **`VERIFIED_SOURCE`** for DT nodes |

The Leaf and Note Air GPIO entries converge, but this only raises confidence that the vendors reused a board design across those sibling products. It does not prove that the Kon-Tiki 2 shares the same PCB revision, wiring, pin ownership, polarity, or rail topology.

## Source-derived rail facts

- **`VERIFIED_SOURCE`:** The K2 DTB resolves phandles to `pm660_l11`, the GPIO-switched `vddio_gpio_regulator`, `onyx-vsys`, and `pm660l_l8` as recorded above.
- **`COMMUNITY_REPORTED`:** The Leaf and Note Air sources independently show similar pin assignments; they remain comparison sources, not the basis for the K2 values.
- **`UNKNOWN`:** Which DT pinctrl states and rail consumers were active at runtime, whether GPIOs are shared by enabled devices, and the vendor driver's error/rollback behavior.

These static DT values are not supply recommendations. Do not energize an unknown panel rail or copy these legacy nodes into an enabled mainline DTS without reviewing the driver contract and protected GPIO policy.

## Verification path (future, read-only first)

1. Recover the matching vendor driver/module source or an already-decrypted, allowlisted display-only OTA file; do not obtain or inspect keys.
2. Verify active pinctrl ownership and the bridge timing table against a K2-specific source; do not infer them from the Note Air table.
3. Keep the `<0 114>` reserved range unchanged.
4. Keep each result tagged `VERIFIED_SOURCE` until independently confirmed on the Kon-Tiki 2. Device-level voltage/polarity measurements require a separately authorized and safe hardware procedure.

No register reads, GPIO requests, panel tests, or voltage measurements are authorized or performed by this document.
