# Offline Wireless Discovery & Firmware Tools

MIT-licensed host utilities for inspecting Kon-Tiki 2 wireless firmware sources,
packaging `ath10k` WCN3990 board data (`board-2.bin`), and validating a staged
`/lib/firmware` tree without touching physical hardware or committing proprietary
binaries.

## Tools

- `extract_ota_wireless.py`: Inspects the public Kon-Tiki 2 OTA (`update.upx` or
  extracted `vendor.img`) to confirm which wireless artifacts are present
  (`WCNSS_qcom_cfg.ini`, `qca_cld3_wlan.ko`) and explicitly verify that `modem`,
  `bluetooth`, and `dsp` partition images are absent from the OTA. Also supports
  safe read-only extraction of non-unique firmware from user-supplied `modem` /
  `bluetooth` directories (excluding per-unit calibration/NVRAM files).
- `pack_ath10k_bdf.py`: Packages a raw WCN3990 `bdwlan.*` board data file into an
  `ath10k` `QCA-ATH10K-BOARD` (`board-2.bin`) container and inspects existing
  `board-2.bin` files (including `.zst` compressed files from `linux-firmware`).
- `check_firmware_manifest.py`: Validates a staged `/lib/firmware` directory
  against Kon-Tiki 2 WCN3990 Linux 6.12 driver expectations (`mba.mbn`,
  `modem.mdt` + `.b*` segments, `firmware-5.bin`, `board-2.bin`/`board.bin`,
  `crbtfw*.tlv`, `crnv*.bin`) and rejects forbidden per-unit files.

## Tests

```sh
python3 -m unittest discover -s tools/wireless
```
