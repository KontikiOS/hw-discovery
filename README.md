# KontikiOS — `hw-discovery`

Hardware specification, Qualcomm SDM636 Device Tree analysis, eMMC partition layout, Android/E-Ink reverse engineering, official OTA inspection, and read-only host discovery tools for the **ONYX BOOX Kon-Tiki 2** (`Kon_Tiki2`, stock Android 10 `3.3.2-mc` build `13752`).

---

## Purpose & Project Status

- **Purpose:** Serve as a standalone hardware and firmware reference for the **ONYX BOOX Kon-Tiki 2** (useful for OS porting, mainline Linux bring-up, and E-Ink/bootloader engineering).
- **Status:**
  - **M0 (ADB Read-Only Discovery):** Complete (`2026-12-11`) — hardware inventory, DT census (`697` `compatible` nodes), `/proc/config.gz`, eMMC geometry, static E-Ink/framework analysis.
  - **M1 (OTA Verification & Stock Boot/Recovery Analysis):** Complete (`2026-12-11`) — signed OTA `update.upx` verified via device `/system/etc/security/otacerts.zip` (`CMS Verification successful`), `boot.img` & `stock-recovery.img` verified, `abl.elf` / `xbl.elf` disassembled offline. Live EDL read/backup/write validation is maintained in [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery).

## Supported Hardware

- **Verified unit:** ONYX BOOX Kon-Tiki 2 (`ro.product.device=Kon_Tiki2`, `ONYX/Kon_Tiki2/Kon_Tiki2:10/2024-10-30_09-16_3.3.2-mc_a370d79c6/13752:user/dev-keys`, security patch `2019-09-05`, unlocked bootloader).
- **Platform lineage:** Qualcomm SDM636 (`qcom,sdm636-mtp`, `MSM ID 0x159`, `board-id 8,0`), DT profile string `Nova3 V01`. Note: Unlike Nova3 (which uses Wacom EMR), Kon-Tiki 2 uses **capacitive touch only** (`focaltech,fts` without bound Wacom). Do not interchange images or configs blindly across models.

## Hardware Subsystem Matrix

| Subsystem | Confirmed (`VERIFIED_DEVICE` / `VERIFIED_SOURCE`) | Inferred / Unresolved (`INFERRED` / `UNKNOWN`) |
|---|---|---|
| **SoC & CPU** | Qualcomm SDM636 rev 1.0 (`0x159`), 8× ARM64 (`4× 0x801` up to `1612.8 MHz` + `4× 0x800` up to `1804.8 MHz`), no LSE `atomics` | `A53`/`A73`-class Kryo 260 split (`VERIFIED_SOURCE`); exact silicon steppings unprobed |
| **Memory (RAM)** | `MemTotal=2,808,028 KiB`; DT `/memory/reg` = `0x40000000+0x60000000` & `0xa0000000+0x5e9c0000` (`3,197,894,656` B total banks) | ~3 GiB nominal LPDDR; exact DRAM SKU and `/proc/iomem` map (`Permission denied`) are `UNKNOWN` |
| **GPU** | KGSL present (`/dev/kgsl-3d0`, `/sys/class/kgsl/kgsl-3d0`) | `Adreno 509` (`INFERRED` from SDM636 SKU; `gpu_model` unreadable from UID 2000) |
| **Storage (eMMC)** | Samsung `DX68MB` (`manfid=0x15`, `oemid=0x0100`), `c0c4000.sdhci`, `512` B sectors, `61,071,360` sectors (`31,268,536,320` B) user area, `48` partitions, `forceencrypt=footer` on `/data`, `mmcblk0rpmb` (`4 MiB`) | `EXT_CSD` bus mode and wear level unprobed in M0 (`boot0`/`boot1` later confirmed `0x00` via EDL) |
| **Boot Chain** | `orange` / `flash.locked=0` / `veritymode=enforcing`; `fastboot` `product=sdm660`, `unlocked=yes`, `secure=no`; OTA `boot.img` & `stock-recovery.img` legacy v0 with BootSignature v1 | Hardware eFuses / PBL ROM internals (`INFERRED` / `UNKNOWN`) |
| **E-Ink Panel & Bridge** | DT `/eink-timings`: `ED078KH4`, `1872×1404`, `90 Hz`, `40 MHz` `sdclk`, `onyx_epdc_fb` (`onyx,sepdc`), `tc358762` (`8-000b`), `max17135` (`8-0048`), `/waveform/eink_waveform.wbf` (`284,075` B in OTA) | Exact runtime WBF selection, active VCOM, panel PCB rev, and `0x700c`/`0x700d` struct ABI (`UNKNOWN` without runtime trace) |
| **Touchscreen & Cover** | FocalTech `fts_ts` (`c178000.i2c`, `4-0008`), evdev multitouch; `wacom_i2c` (`6-0009`) unbound; `onyx-hall` (`KEY_LEFTALT`/`KEY_POWER`/`KEY_WAKEUP`, no `EV_SW`/`SW_LID`, `wakeup=enabled`) | Exact FocalTech IC model, touch firmware requirements, Hall open/close polarity (`UNKNOWN`) |
| **Frontlight** | TI `LM3630A` (`6-0038`), separate `white` & `warm` sysfs classes (`0..255`) | Dual-channel curve matching and suspend/resume restore (`UNKNOWN` under mainline) |
| **Wi-Fi & Bluetooth** | `wlan0 → icnss` (`qcom,icnss`, out-of-tree signed `wlan.ko`); DT `qca,wcn3990`, `bt_power` bound, `CONFIG_BTFM_SLIM_WCN3990=y` | `WCN3990` exact board/NVM config & HCI transport (`UART` vs `SLIM` unconfirmed on device) |
| **USB** | Qualcomm DWC3 (`a800000.dwc3`), dual-role built, USB HS gadget (`mtp,adb`), `ncm`/`qcrndis` enabled in stock config | SuperSpeed electrical capability on Type-C port, host role, standalone NCM stability (`UNKNOWN`) |
| **Power & Sensors** | `PM660` + `PM660L`, SMB2 charger, `qcom,fg-gen3` fuel gauge, DT `3150mah` profile; `aw881xx_smartpa` (`0x34`) | Exact battery pack SKU, actual XO sleep / deep suspend draw, sensor/audio DSP closures (`UNKNOWN`) |
| **Stock Kernel** | `4.4.194-perf-g59cec5a-dirty #240 SMP PREEMPT`, `DEVTMPFS=n`, `FHANDLE=n`, `MODULE_SIG_FORCE=y` (SHA-512), `CONFIG_DRM=n` | Exact ONYX kernel source commit & private patches (`UNKNOWN` — `onyx-intl/ak98_kernel` is unrelated hardware) |

---

## Known Hardware Limitations & Open Questions

- **Systemd/Mainline block on stock 4.4 kernel:** Stock `4.4.194` disables `DEVTMPFS`, `FHANDLE`, `USER_NS`, `PID_NS`, `MEMCG`, `DRM`, and enforces signed modules (`CONFIG_MODULE_SIG_FORCE=y`), preventing stock Debian `systemd`/`udev` bring-up.
- **No `EV_SW`/`SW_LID` on Hall sensor:** `onyx-hall` emits `KEY_*` events (`capabilities/sw=0`) with `wakeup=enabled`; cover polarity and debounce remain unconfirmed.
- **Software EPDC & undisclosed WBF/VCOM:** Proprietary `onyx_epdc_fb` uses ioctl `0x700c`/`0x700d` and `/waveform/eink_waveform.wbf` (unreadable as UID 2000; extracted from signed OTA). Never send unverified VCOM/HV commands.
- **Hardware PCB revision:** `Nova3 V01` is a Device Tree identifier; actual PCB markings, test points, RAM IC, and exact FocalTech SKU require hardware service documentation or owner teardown.

---

## Documentation Index & Repository Structure

- **Hardware Reference (`docs/hardware/`):** [Overview](docs/hardware/overview.md) · [SoC, Memory & Radio](docs/hardware/soc.md) · [Display & Frontlight](docs/hardware/display.md) · [Touch, Keys & Cover](docs/hardware/touch.md) · [Storage](docs/hardware/storage.md) · [Power & Wakeup](docs/hardware/power.md)
- **Reverse Engineering (`docs/reverse-engineering/`):** [Index](docs/reverse-engineering/README.md) · [Boot Chain](docs/reverse-engineering/boot-chain.md) · [Partition Layout](docs/reverse-engineering/partition-layout.md) · [E-Ink Stack](docs/reverse-engineering/eink-stack.md) · [Android Dependencies](docs/reverse-engineering/android-dependencies.md) · [Stock Kernel](docs/reverse-engineering/kernel.md)
- **Display Research (`docs/display/`):** [Research report](docs/display/EINK_RESEARCH_REPORT.md) · [Pipeline](docs/display/DISPLAY_PIPELINE.md) · [Reuse matrix](docs/display/DRIVER_REUSE_MATRIX.md) · [GPIO map](docs/display/GPIO_MAP.md) · [First-pixel plan](docs/display/FIRST_PIXEL_PLAN.md) · [Sources](docs/display/SOURCES.md)
- **Milestones (`docs/milestones/`):** [M0 Report](docs/milestones/M0-report.md) · [M1 Report](docs/milestones/M1-report.md) · [M1 Root & Recovery Plan](docs/milestones/M1-root-and-recovery.md)
- **Host Tools (`tools/discovery/`, `tools/root/`, `tools/display/`):**
  - `tools/discovery/collect.py` & `derive.py` — allowlisted ADB UID 2000 collector and sanitized offline analysis
  - `tools/discovery/inspect_ota.py` & `inspect_boot.py` — host-only UPX decryption (targeted ZIP ranges) and v0 boot/DTB inspection
  - `tools/root/inspect_image.py` & `rebuild_stock_recovery.py` — legacy boot/recovery inspection and OTA `stock-recovery.img` reconstruction
  - `tools/display/` — offline Rust WBF/framebuffer/ioctl helpers, mock gray-frame validation, and Python WBF cross-checker; never opens device nodes
  - [`tools/wireless/`](tools/wireless/README.md) — offline WCN3990 BDF inspector/packer (`pack_ath10k_bdf.py`), official `.upx` wireless inventory extractor (`extract_ota_wireless.py`), host firmware manifest validator (`check_firmware_manifest.py`), and `4` unit tests (`test_wireless_tools.py`)

## Getting Started (Offline / Host Discovery)

```sh
# 1. Host unit tests (4 discovery tests + 1 image-inspector test)
python3 -m unittest discover -s tools/discovery -v
python3 -m unittest discover -s tools/root -v

# 2. Read-only ADB UID 2000 snapshot (authorizes only one device, writes to gitignored artifacts/raw/)
python3 tools/discovery/collect.py
python3 tools/discovery/collect.py --files
python3 tools/discovery/derive.py artifacts/raw/<SNAPSHOT_NAME> artifacts/analysis/derived

# 3. Offline OTA metadata & boot/DTB extraction (no device connection required)
uv run --no-project --with pycryptodome python3 tools/discovery/inspect_ota.py --metadata --out artifacts/analysis/ota-replay
python3 tools/discovery/inspect_boot.py artifacts/analysis/ota-replay/boot.img --image artifacts/analysis/ota-replay/Image --dtb-dir artifacts/analysis/ota-replay/dtb

# 4. Offline E-Ink host tools (no device I/O; see tools/display/README.md)
cargo test --manifest-path tools/display/Cargo.toml
python3 -m unittest discover -s tools/display -v
```

## Licensing & Attribution

Original Python tools and tests in `tools/` are MIT-licensed ([`LICENSE`](LICENSE)).
Original documentation is CC-BY-SA-4.0 ([`LICENSE-DOCS`](LICENSE-DOCS)).
External references (`Hagb/decryptBooxUpdateUpx`, `GlassineOS`,
`fread-ink/inkwave`, AOSP, ONYX OTA) retain their attribution.
Proprietary images and firmware are not relicensed and remain outside Git.

## Related KontikiOS Repositories

- [`KontikiOS/kontikios`](https://github.com/KontikiOS/kontikios) — OS architecture, roadmap, Debian feasibility, and safety invariants
- [`KontikiOS/edl-discovery`](https://github.com/KontikiOS/edl-discovery) — Qualcomm EDL, `QC_SDM636.bin` investigation, backups, and bounded write/restore validation
- [`KontikiOS/kernel`](https://github.com/KontikiOS/kernel) — Mainline Linux bring-up experiments, kernel configs, DTS, and RAM-only boot tools
