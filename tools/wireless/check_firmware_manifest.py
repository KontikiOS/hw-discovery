#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Validate a staged /lib/firmware directory for Kon-Tiki 2 WCN3990."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

from pack_ath10k_bdf import parse_board_2


ATH10K_FW_MAGIC = b"QCA-ATH10K\x00"
FORBIDDEN_FILENAMES = {
    "bt_nv.bin",
    ".bt_nv.bin",
    "wcnss_qcom_wlan_nv.bin",
    "modemst1.bin",
    "modemst2.bin",
    "fsg.bin",
    "fsc.bin",
}
ELF_MAGIC = b"\x7fELF"


def _read_fw(root: Path, rel: str) -> tuple[Path | None, bytes | None]:
    p = root / rel
    if p.is_file():
        return p, p.read_bytes()
    pz = root / f"{rel}.zst"
    if pz.is_file():
        res = subprocess.run(["zstdcat", str(pz)], capture_output=True, check=True)
        return pz, res.stdout
    return None, None


def _elf_phnum(data: bytes) -> int:
    if len(data) < 52 or not data.startswith(ELF_MAGIC):
        raise ValueError("invalid ELF header")
    ei_class = data[4]
    if ei_class == 1:  # ELF32
        return struct.unpack_from("<H", data, 44)[0]
    if ei_class == 2:  # ELF64
        return struct.unpack_from("<H", data, 56)[0]
    raise ValueError(f"unknown ELF class {ei_class}")


def _validate_qca_tlv(data: bytes, expected_type: int) -> dict:
    if len(data) < 8:
        raise ValueError("TLV too short")
    type_len = struct.unpack_from("<I", data, 0)[0]
    tlv_type = type_len & 0xff
    tlv_len = type_len >> 8
    # Qualcomm NVM files (crnv21.bin) wrap TLV type 2 (NVM) inside container TLV type 4
    # (decoded directly in drivers/bluetooth/btqca.c).
    if tlv_type == 4 and expected_type == 2 and tlv_len + 4 <= len(data) and len(data) >= 12:
        inner_tl = struct.unpack_from("<I", data, 4)[0]
        tlv_type = inner_tl & 0xff
        tlv_len = inner_tl >> 8
        if tlv_type != expected_type:
            raise ValueError(f"unexpected inner TLV type {tlv_type}, expected {expected_type}")
        if tlv_len + 8 > len(data):
            raise ValueError(f"truncated inner TLV payload: file is {len(data)}")
        return {"tlv_type": tlv_type, "tlv_len": tlv_len, "container_type": 4}
    if tlv_type != expected_type:
        raise ValueError(f"unexpected TLV type {tlv_type}, expected {expected_type}")
    if tlv_len + 4 > len(data):
        raise ValueError(f"truncated TLV payload: header claims {tlv_len + 4}, file is {len(data)}")
    return {"tlv_type": tlv_type, "tlv_len": tlv_len}


def validate_firmware_tree(root: Path) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    verified: list[dict] = []

    if not root.is_dir():
        return {"ok": False, "errors": [f"not a directory: {root}"], "warnings": [], "verified": []}

    # Reject forbidden per-unit NVRAM/calibration blobs anywhere under root
    for p in root.rglob("*"):
        if p.is_file() and p.name.lower() in FORBIDDEN_FILENAMES:
            errors.append(f"forbidden per-unit file present: {p.relative_to(root)}")

    # 1. Modem remoteproc firmware (mba.mbn + modem.mdt + modem.bNN segments)
    mss_dir = "qcom/sdm636/onyx/kontiki2"
    mba_path, mba_data = _read_fw(root, f"{mss_dir}/mba.mbn")
    if mba_data is None:
        errors.append(f"missing {mss_dir}/mba.mbn")
    elif not mba_data.startswith(ELF_MAGIC):
        errors.append(f"invalid ELF magic in {mba_path.relative_to(root)}")
    else:
        verified.append({"path": str(mba_path.relative_to(root)), "sha256": hashlib.sha256(mba_data).hexdigest()})

    mdt_path, mdt_data = _read_fw(root, f"{mss_dir}/modem.mdt")
    if mdt_data is None:
        errors.append(f"missing {mss_dir}/modem.mdt")
    else:
        try:
            phnum = _elf_phnum(mdt_data)
            verified.append({
                "path": str(mdt_path.relative_to(root)),
                "phnum": phnum,
                "sha256": hashlib.sha256(mdt_data).hexdigest(),
            })
            missing_segs = []
            for idx in range(phnum):
                seg_p, _ = _read_fw(root, f"{mss_dir}/modem.b{idx:02d}")
                if seg_p is None:
                    missing_segs.append(f"modem.b{idx:02d}")
            if missing_segs:
                errors.append(f"missing modem split-ELF segments ({len(missing_segs)}): {missing_segs[:5]}")
        except ValueError as exc:
            errors.append(f"invalid {mss_dir}/modem.mdt: {exc}")

    # 2. WLAN DSP firmware served by tqftpserv (/readonly/firmware/image/wlanmdsp.mbn -> wlanmdsp.mbn)
    wlanmdsp_path, wlanmdsp_data = _read_fw(root, "wlanmdsp.mbn")
    if wlanmdsp_data is None:
        errors.append("missing top-level wlanmdsp.mbn (required by tqftpserv for MPSS wlan_process)")
    else:
        try:
            phnum = _elf_phnum(wlanmdsp_data)
            verified.append({
                "path": str(wlanmdsp_path.relative_to(root)),
                "phnum": phnum,
                "sha256": hashlib.sha256(wlanmdsp_data).hexdigest(),
            })
        except ValueError as exc:
            errors.append(f"invalid wlanmdsp.mbn: {exc}")

    # 3. ath10k WCN3990 metadata firmware-5.bin
    fw5_path, fw5_data = _read_fw(root, "ath10k/WCN3990/hw1.0/firmware-5.bin")
    if fw5_data is None:
        errors.append("missing ath10k/WCN3990/hw1.0/firmware-5.bin")
    elif not fw5_data.startswith(ATH10K_FW_MAGIC):
        errors.append("invalid QCA-ATH10K magic in ath10k/WCN3990/hw1.0/firmware-5.bin")
    else:
        verified.append({"path": str(fw5_path.relative_to(root)), "sha256": hashlib.sha256(fw5_data).hexdigest()})

    # 3. Board Data File (prefer board-specific onyx_kontiki2/board-2.bin or board.bin)
    bdf_candidates = [
        "ath10k/WCN3990/hw1.0/onyx_kontiki2/board-2.bin",
        "ath10k/WCN3990/hw1.0/onyx_kontiki2/board-snoc-18800000.wifi.bin",
        "ath10k/WCN3990/hw1.0/onyx_kontiki2/board.bin",
    ]
    bdf_found = False
    for rel in bdf_candidates:
        bp, bd = _read_fw(root, rel)
        if bd is None:
            continue
        if rel.endswith("board-2.bin"):
            try:
                entries = parse_board_2(bd)
                if not any("bus=snoc" in e["name"] for e in entries):
                    errors.append(f"{rel} has no bus=snoc entry")
                else:
                    verified.append({"path": str(bp.relative_to(root)), "entries": len(entries)})
                    bdf_found = True
                    break
            except ValueError as exc:
                errors.append(f"invalid {rel}: {exc}")
        else:
            if len(bd) < 1024:
                errors.append(f"suspiciously small raw BDF {rel} ({len(bd)} bytes)")
            else:
                verified.append({"path": str(bp.relative_to(root)), "size": len(bd)})
                bdf_found = True
                break
    if not bdf_found:
        errors.append("missing Kon-Tiki 2 WCN3990 BDF under ath10k/WCN3990/hw1.0/onyx_kontiki2/")

    # 4. Bluetooth WCN3990 firmware (2.1 or 3.2 family: crbtfw*.tlv + crnv*.bin)
    bt_pairs = [("21", "crbtfw21.tlv", "crnv21.bin"), ("32", "crbtfw32.tlv", "crnv32.bin")]
    bt_ok = False
    for rev, patch_name, nvm_name in bt_pairs:
        pp, pd = _read_fw(root, f"qca/{patch_name}")
        np, nd = _read_fw(root, f"qca/{nvm_name}")
        if pd is None and nd is None:
            continue
        if pd is None or nd is None:
            errors.append(f"incomplete WCN3990 rev {rev} BT pair ({patch_name} / {nvm_name})")
            continue
        try:
            _validate_qca_tlv(pd, 1)
            _validate_qca_tlv(nd, 2)
            verified.append({"path": str(pp.relative_to(root)), "sha256": hashlib.sha256(pd).hexdigest()})
            verified.append({"path": str(np.relative_to(root)), "sha256": hashlib.sha256(nd).hexdigest()})
            bt_ok = True
        except ValueError as exc:
            errors.append(f"invalid BT TLV for rev {rev}: {exc}")
    if not bt_ok:
        errors.append("missing WCN3990 Bluetooth firmware pair (qca/crbtfw21.tlv+crnv21.bin or crbtfw32.tlv+crnv32.bin)")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "verified": verified,
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("firmware_root", type=Path, help="path to staged /lib/firmware")
    args = p.parse_args()
    res = validate_firmware_tree(args.firmware_root)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
