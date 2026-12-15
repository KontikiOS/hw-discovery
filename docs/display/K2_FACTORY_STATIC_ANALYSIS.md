# Kon-Tiki 2 factory display path: static findings

Status: offline analysis only. No device was connected, no I²C/DSI transfer was
sent, no register was written and no panel was driven. Everything below comes
from the local signed OTA image and the local factory boot image in
`KonOS-edl/artifacts/external/`. Extracted images, keys and the waveform are
kept outside the repository and are not committed.

This note supersedes the earlier statements that the OTA was opaque, that the
WBF had not been re-parsed, and that the vendor TC358762 table had not been
recovered.

## Evidence

| Label | Basis |
|---|---|
| `VERIFIED_SOURCE` | Bytes recovered from the local OTA and boot image, or code read from the reconstructed factory `vmlinux.elf`. Static only. |
| `INFERRED` | A conclusion drawn from those bytes, not observed at runtime. |
| `UNKNOWN` | Not recoverable offline or not yet observed on a device. |

## Waveform: `eink_waveform.wbf`

- **`VERIFIED_SOURCE`:** The OTA was decrypted locally with AES-128-CFB and the
  public Boox key index; no key was fetched over the network and key material
  stayed outside the repository. The system image contains
  `/waveform/eink_waveform.wbf`, 284,075 bytes, SHA-256
  `4860192fc9a670fae8cc5f3db4e7fd7f49aa6db5c8f127eef31688d0ebcb0589`.
  This matches the hash recorded from the earlier OTA pass.
- **`VERIFIED_SOURCE`:** Header says 8 modes, 14 temperature bins with boundaries
  `0, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 38, 43, 48 °C`, frame-rate byte
  `133`, RLE end/switch markers `0xFC`/`0xFF`.
- **`VERIFIED_SOURCE`:** All 120 mode/temperature table entries are four bytes:
  a 24-bit pointer plus a check byte equal to the low byte of the three pointer
  bytes summed. 120 of 120 entries pass. `tools/display/wbf_decode.py` now
  reports these mismatches; the public GlassineOS parser does not check them.
- **`VERIFIED_SOURCE`:** The header panel string is
  `320_R219_AF5321_ED078KH4U2_TC`, which names ED078KH4.
- **`VERIFIED_SOURCE`:** Decoded phases use only `0`, `1`, `2`. The
  `new == old` diagonal is non-zero (both `1` and `2` occur), so zeroing the
  diagonal is an engine policy, not a property of this waveform.
- **`VERIFIED_SOURCE`:** Modes 3, 4 and 5 decode byte-identically. In the
  `24–27 °C` bin the frame counts are: INIT 105, DU 22, GC16 38, modes 3–5 38,
  A2 10, and mode 7 (DU4) 24.
- **`INFERRED`:** The waveform belongs to the ED078KH4 family. Its presence does
  not prove which file stock selects at runtime; `/onyxconfig/waveform/` can
  override it and that path is not available offline.

`python3 tools/display/wbf_decode.py inspect <file>` reproduces the structure
and check-byte report.

## TC358762 table selection

- **`VERIFIED_SOURCE`:** `tc358762_probe` reads a `timing_index` property
  (`of_property_read_u32_array`). `tc358762_init` subtracts one, accepts
  `1..13`, and takes that entry from a 13-pointer table. An out-of-range index
  falls back to the `1024x758_xcd` table, so only indices 1..13 select a real
  panel table.
- **`VERIFIED_SOURCE`:** The mapping is one-based:
  - Kon-Tiki 2 DTB `timing_index = 3` selects the table named
    `tc358762_reg_2200x1650_f133_90hz`.
  - The public GlassineOS Note Air link driver documents its stock table as
    `tc358762_reg_1872x1404_es103_90hz` for `timing_index 10`; in this factory
    image, index 10 selects exactly that table. This cross-check supports the
    one-based mapping.
- **`VERIFIED_SOURCE`:** The selected Kon-Tiki 2 table has 21 register/value
  pairs followed by a `0,0` terminator, and was recovered in full from the
  factory kernel.
- **`VERIFIED_SOURCE`:** Compared with the public Note Air
  `1872x1404_es103_90hz` table, the Kon-Tiki 2 table differs in only four
  words. Named after the mainline `tc358762`/RPi-touchscreen drivers:
  - `PPI_D0S_CLRSIPOCOUNT` (`0x0164`) / `PPI_D1S_CLRSIPOCOUNT` (`0x0168`),
    lane assertion timers: K2 `0x29` vs Note Air `0x23`;
  - `PPI_LPTXTIMECNT` (`0x0114`), LPX low-power transition period:
    K2 `8` vs Note Air `7`;
  - `SYSPLL3` (`0x0470`): K2 `0xfc820000` vs Note Air `0x6c420000`.
    Every other register word is identical.

### Why the selected table is labelled `2200x1650`

- **`INFERRED`:** The label is a vendor template name, not the active raster.
  The four differing words are bridge-side lane/LPX/PLL timing, while every
  other register word is byte-for-byte the same as a public 1872×1404 90 Hz
  table. A different raster would be expected to change more of the table.
  The different `SYSPLL3` (`0x0470`) value is consistent with retuning the
  bridge for the host's DSI clock; this remains an inference.
- **`UNKNOWN`:** The `SYSPLL3` bit fields. The mainline driver defines the
  register but never writes it. The only public write is an RFC patch
  (Kemnade, dri-devel msg638261, Moverio BT-200) that sets `0xB8640000`
  over the default `0x47000000`, and its author left the divider fields a
  TODO. The write must go through ULPS/stop-state transitions, not LPM, so
  changing `0x0470` is not a free table edit.
- **`UNKNOWN`:** The claim is still not confirmed on hardware. Read-only
  verification (dump `0x0470` and the raster registers after stock boot, or
  compare the DSI byte clock) would settle it.

## Power, VCOM and temperature

- **`VERIFIED_SOURCE`:** The factory driver owns `vcc_peri_33v_en_gpio`,
  `vddio_33v_en_gpio`/`vddio`, `vddc_12v_en_gpio`/`vddc`, `powerdown_gpio`,
  `reset_gpio`, `mode0_gpio`, `osc_enable_gpio`, `timing_index` and `panelvdd`.
  The Kon-Tiki 2 DTB omits several of these optional GPIOs and uses the
  regulators instead.
- **`VERIFIED_SOURCE`:** `tc358762_sleep` writes `0x047c` (`0` on, `0x80`
  sleep); `tc358762_output_enable` drives `mode0_gpio`.
- **`VERIFIED_SOURCE`:** VCOM is the MAX17135 `VCOM` regulator. Reading the
  regulator decodes DVR register `0x08` through one of two pass tables. The
  factory driver's probe default is pass 2: `-3.05 V .. -0.5 V`, 10 mV per code.
  Writing VCOM recomputes the code, writes DVR `0x08`, then writes `0x0c = 1`;
  on failure it restores the previous DVR value.
- **`VERIFIED_SOURCE`:** At probe, a DVR value decoding to `-1.77 V` (the
  full-scale/unprogrammed code) is replaced in memory by the compile-time
  default `-1.370 V`. Any other decoded value is kept. Therefore the factory
  calibration, if present, is never in the boot image; it lives in the PMIC.
- **`UNKNOWN`:** The actual Kon-Tiki 2 VCOM. Do not write DVR or timing
  registers to discover it; `max17135_setup_timings` can program NVM (`0x0c = 2`)
  on a timing mismatch and must not run blindly.
- **`VERIFIED_SOURCE`:** The EPDC's default temperature path asks the `TMST`
  regulator. In this kernel `max17135_tmst_get_temperature` is a stub returning
  `25`, so the default bin is the `24–27 °C` one (index 8). Real MAX17135
  temperatures are exposed separately by the sensor driver from registers
  `0x04`/`0x00` as `temp_input1/2`, and its `set_vcom` accepts millivolts.
- **`VERIFIED_SOURCE`:** The callback provider was recovered. At probe the
  driver checks the DT property `temp-deteck-from-pmic` (sic). If present, the
  provider slot `[priv+0x2328]` is set to `onyx_epdc_get_temp_from_pmic`
  (reads the `TMST` regulator voltage, `0xff` on regulator error; with the
  stub that is still the constant 25). If absent — the Kon-Tiki 2 case, the
  property is not in the K2 DTB — `register_ebc_temp_ops` installs
  `epdc_thermal_get_temp_from_soc` instead.
- **`VERIFIED_SOURCE`:** `epdc_thermal_get_temp_from_soc` averages the zones
  named in the DT node `epdc-thermal-zones` (`type` + `factor` per zone,
  parsed by `of_parse_epdc_thermal_zones`): for each zone it calls
  `thermal_zone_get_temp` and accumulates `temp / factor`, then divides by
  the zone count. The K2 DTB lists two zones: `battery` (factor `0x3e8` =
  1000) and `emmc_therm` (factor `1`).
- **`VERIFIED_SOURCE`:** Both update entry points refresh temperature through
  the slot before building a waveform. `onyx_epdc_draw_mode0` (full refresh):
  slot `NULL` → constant `24`; else `temp = slot()`, and `0xff` aborts the
  update; it stores `seconds` at `[priv+0x68]` and `temp + [priv+0x74]` at
  `[priv+0x70]`. `onyx_epdc_update_wb_sg` (per update) does the same store,
  then calls `onyx_epdc_fb_get_temp_index` on the low byte and reprograms the
  waveform via `onyx_epdc_set_temp` only when the bin changed. DT `temp-diff`
  is read at probe into `[priv+0x74]`; it is absent from the K2 DTB.
- **`VERIFIED_SOURCE`:** `onyx_epdc_fb_get_temp_index` linearly scans a
  14-bin bound table at `[priv+0x710]` (208-byte stride, count at
  `[priv+0x78c]`), returning the first index whose lower bound is ≤ the
  temperature — matching the 14-bin WBF temperature layout.
- **`UNKNOWN`:** What the two thermal zones actually return at runtime. The
  thermal core reports millidegrees; `battery/1000` yields whole degrees, but
  `emmc_therm/1` would only make sense if its sensor reports whole degrees
  already. The resulting bin on real hardware must be checked read-only
  (`temp_input` of both zones) before trusting the K2 temperature path.

## K2 WBF engine adaptation (offline probe)

- **`VERIFIED_SOURCE`:** The glassine-epd host suite ran against the K2 WBF:
  11 tests ok, only the `real` v9 invariant failed
  (`v9's record grew more than 10 % over v8's`).
- **`VERIFIED_SOURCE`:** An offline probe replaying 16 flings over a text
  page (A2 cut steps + GC16 flash, 24–27 °C bin): with heal only (v8-style)
  the DC record is mean |dc| 1.12 with a 0.603-frame settling shortfall
  (419k px ≥ 1 short); with snap+heal (v9) the shortfall is 0.000 but
  mean |dc| is 1.32 (+18 %) and healing moves 6.7M pixel-frames. With the
  optical model at level 1 the ratio worsens (1.01 → 1.50), so the model
  degree is not the cause.
- **`INFERRED`:** Classification: a model mismatch, not WBF incompatibility
  and not a test bug. The engine's optical rail (tuned on the Note Air
  panel) sits where the K2 waveforms leave pixels ~0.6 frames short; snap
  parks idle pixels on that rail, growing the DC record, and heal pays it
  back. The underlying panel property is the K2 WBF's strong negative DC
  bias (negative total ≈ 6× positive).
- **`INFERRED`:** Adaptation for K2: run the software EPDC with snap off
  (matched cuts + heal as in v8), accepting the 0.6-frame shortfall; or
  recalibrate the optical-model constants on the real panel first. The v8
  path keeps mean |dc| ≈ 1.1 with no pixels beyond ±60.

## Read-only hardware checks (before any experiment)

1. **VCOM:** read the MAX17135 VCOM decoding of DVR `0x08` via the
   regulator interface (`regulator_get_voltage` equivalent or debugfs) —
   settles the `-1.370 V` default vs factory NVM question without writing.
2. **Temperature:** read `battery` and `emmc_therm` thermal-zone
   `temp_input`s and the MAX17135 `temp_input1/2` — resolves whether the
   `factor 1` zone reports whole degrees and which bin the EPDC actually
   lands in.
3. **DSI profile:** dump the TC358762 registers after a stock boot
   (read-only, including `0x0470`) and compare with the recovered
   `2200x1650_f133_90hz` table — verifies the PLL-retune inference and the
   raster label.
4. **Waveform source:** identify which `.wbf` path stock userspace loads
   and compare its hash with the recovered K2 WBF.

## DSI profile

- **`VERIFIED_SOURCE`:** `qcom,dsi-pref-prim-pan` points at
  `nt35695b truly fhd command mode dsi panel`: 1872×1404, 90 Hz, 24 bpp,
  command mode, two lanes, burst mode, TE pin, and `hw-config = "single_dsi"`.
- **`UNKNOWN`:** That the `sepdc`/TC358762 path actually binds this profile at
  runtime. The DTB declares it as the preferred primary panel; it is not proof
  of the active E-Ink transport.
- **`VERIFIED_SOURCE`:** Mainline `tc358762.c` is still a video-mode,
  one-lane DPI bridge, so it is not a drop-in for this command-mode path.

## GlassineOS engine check

- **`VERIFIED_SOURCE`:** The host test suite with
  `WBF=/tmp/opencode/eink_waveform.wbf` passes the parser, geometry, policy and
  comparison tests that run before the real-waveform `epd-matched` test; that
  test then rejects the engine's DC-record growth model (`v9` grew more than
  10 % over `v8`), not the WBF layout, and the script stops there.
- **`INFERRED`:** The Kon-Tiki 2 waveform is structurally compatible with the
  engine; the refresh model needs tuning for this waveform.

## Decision

No Linux 6.12 kernel or DTS patch is justified by these findings.

The recovered bridge table and the DSI profile remove two earlier unknowns, but
three prerequisites are still missing:

1. the real VCOM/DVR value, readable only at runtime;
2. a verified temperature source, because the default PMIC path returns 25 °C;
3. runtime confirmation that the preferred DSI profile and the selected bridge
   table are the ones the E-Ink path uses.

A safe patch also has to choose between reusing the vendor `onyx_epdc_fb`
software EPDC and porting the GlassineOS software-TCON model, which remains
board-specific and unverified for Kon-Tiki 2. Keep `gpio-reserved-ranges =
<0 114>` unchanged.

## Reproduce

The following run on local artifacts only; none of the extracted files belong
in the repository:

```sh
python3 tools/display/wbf_decode.py inspect /tmp/opencode/eink_waveform.wbf
# factory kernel: reconstructed vmlinux.elf from boot.img parsing
# table selection: tc358762_probe / tc358762_init at 0xffffff80084b4b24 /
# 0xffffff80084b4aac; 13-entry table at 0xffffff8008fcabc0
```
