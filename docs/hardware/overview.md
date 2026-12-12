# Hardware Specification (Inspected Unit)

Snapshot date: **2026-12-11** (see [Sources & Methodology](https://github.com/KontikiOS/kontikios/blob/main/docs/research/sources.md)). Reference unit: `Kon_Tiki2`, Android 10 / API 29, `2024-10-30_09-16_3.3.2-mc_a370d79c6`, `user/dev-keys`, security patch `2019-09-05` (`VERIFIED_DEVICE`, `identity.txt`; OS build date is not the security patch level). Factory firmware unmodified.

| Subsystem | Findings & Confidence |
|---|---|
| Board / Profile | `VERIFIED_DEVICE`: DT `Qualcomm Technologies, Inc. SDM 636 PM660 + PM660L MTP Nova3 V01`, `qcom,sdm636-mtp`, MSM ID `0x159`, board-id `8,0`. `UNKNOWN`: silkscreen markings and physical PCB revision (`Nova3 V01` is a DT profile name). |
| SoC / CPU | `VERIFIED_DEVICE`: Qualcomm SDM636 rev 1.0, ARM64/ARMv8, 8 cores in two clusters up to `1.6128` / `1.8048` GHz. (`sdm660` is the BSP family name, not the silicon SKU.) |
| GPU | `VERIFIED_DEVICE`: KGSL present (`/dev/kgsl-3d0`). `INFERRED`: Adreno 509 based on SDM636 SKU and Note Air comparison (`gpu_model` sysfs read denied from UID 2000). |
| Memory (RAM) | `VERIFIED_DEVICE`: `MemTotal=2808028 KiB`, DT `/memory/reg` spans ~`3049.75 MiB`. `INFERRED`: ~3 GiB nominal LPDDR; exact DRAM part number/type is `UNKNOWN`. |
| Storage | `VERIFIED_DEVICE`: Samsung eMMC `DX68MB`, manufacturer ID `0x15` (`VERIFIED_SOURCE`), `31,268,536,320` B LUN 0 user area (`512` B sectors), `mmcblk0rpmb` (`4 MiB`) enumerated. |
| Wi-Fi | `VERIFIED_DEVICE`: `wlan0 → icnss`, `wlan.ko` loaded, DT `qcom,icnss`. `INFERRED`: WCN3990 based on platform family and Note Air. Exact firmware/board config files restricted to shell. |
| Bluetooth | `VERIFIED_DEVICE`: DT `qca,wcn3990`, `bt_power` bound, QTI BT HAL present; radio untouched; physical HCI transport and native BlueZ compatibility are `UNKNOWN`. |
| PMIC | `VERIFIED_DEVICE`: DT PM660 + PM660L; PM660 SMB2 charger and `qcom,fg-gen3` fuel gauge bound. |
| E-Ink Panel | `VERIFIED_DEVICE`: DT `panel_name=ED078KH4`, `1872×1404`, `onyx_epdc_fb` (`onyx,sepdc`), `tc358762`, `max17135`. `INFERRED`: software TCON + discrete DSI bridge and PMIC power supply (no dedicated external waveform ASIC); confirm flex marking if service docs exist. |
| Touch | `VERIFIED_DEVICE`: FocalTech `fts_ts` (`I2C 4-0008`), evdev multitouch. Exact IC model `UNKNOWN`. DT node `wacom_i2c` (`6-0009`) has no driver bound and emits no pen events. |
| Frontlight | `VERIFIED_DEVICE`: TI `LM3630A` (`I2C 6-0038`), separate `white` and `warm` channels (`0..255`). |
| Cover Sensor | `VERIFIED_DEVICE`: `onyx-hall` in evdev, emits `KEY_LEFTALT`/`KEY_POWER`/`KEY_WAKEUP` (no `EV_SW`/`SW_LID`); `power/wakeup=enabled`. Polarity, open/close event pairs, and wake behavior are `UNKNOWN`. |
| Battery | `VERIFIED_DEVICE`: Android health reports Li-ion, `72%`, `4.118 V`, `25.0 °C` over USB; DT includes `3150mah` battery profile. Actual installed pack SKU and discharge current are `UNKNOWN`. |
| USB | `VERIFIED_DEVICE`: Qualcomm DWC3 (`a800000.dwc3`), dual-role built; active gadget link is high-speed while controller reports `maximum_speed=super-speed`. USB3 wiring on connector, host OTG role, and native USB Ethernet are unverified. |
| Audio | `VERIFIED_DEVICE`: `sdm660-snd-card-skush`, I2C `aw881xx_smartpa` @ `0x34`; exact amp SKU and Debian DSP/ALSA support are `UNKNOWN`. |

**Subsystems:** [SoC, Memory & Radio](soc.md) · [Display & Frontlight](display.md) · [Input, Touch & Hall Cover](touch.md) · [Storage](storage.md) · [Power & Wakeup](power.md)
