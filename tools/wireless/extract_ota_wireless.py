#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Offline OTA/partition wireless firmware inspector and safe staging helper."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile


# Strictly non-unique firmware patterns; per-unit NVRAM/cal files are excluded.
MODEM_ALLOW_PATTERNS = (
    re.compile(r"^mba\.mbn$", re.IGNORECASE),
    re.compile(r"^modem\.mdt$", re.IGNORECASE),
    re.compile(r"^modem\.b\d{2}$", re.IGNORECASE),
    re.compile(r"^wlanmdsp\.mbn$", re.IGNORECASE),
    re.compile(r"^data\.msc$", re.IGNORECASE),
    re.compile(r"^qdsp6m\.qdb$", re.IGNORECASE),
    re.compile(r"^bdwlan(\.[0-9a-f]+|\.b[0-9a-f]{2}|_?[a-z0-9_]*\.bin|\.bin)$", re.IGNORECASE),
)
BT_ALLOW_PATTERNS = (
    re.compile(r"^crbtfw[0-9a-f]{2}\.tlv$", re.IGNORECASE),
    re.compile(r"^crnv[0-9a-f]{2}[a-z]?\.bin$", re.IGNORECASE),
)
FORBIDDEN_NAMES = {
    "bt_nv.bin",
    ".bt_nv.bin",
    "wcnss_qcom_wlan_nv.bin",
}
OTA_PARTITION_GAPS = ("modem", "bluetooth", "dsp")


class LocalUpxStream(io.RawIOBase):
    """Seekable AES-128-CFB128 stream over a local Onyx .upx file using openssl."""

    def __init__(self, upx_path: Path, key_hex: str, iv_hex: str):
        self._fh = upx_path.open("rb")
        self._length = upx_path.stat().st_size
        self._key_hex = key_hex
        self._iv_hex = iv_hex
        self._pos = 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._pos

    def seek(self, offset: int, whence: int = 0) -> int:
        base = {0: 0, 1: self._pos, 2: self._length}[whence]
        new_pos = base + offset
        if new_pos < 0:
            raise OSError("negative seek offset")
        self._pos = new_pos
        return self._pos

    def read(self, size: int = -1) -> bytes:
        if size < 0:
            size = self._length - self._pos
        size = min(size, self._length - self._pos)
        if size <= 0:
            return b""
        out = io.BytesIO()
        while size > 0:
            chunk = min(size, 4 * 1024 * 1024)
            align = (self._pos // 16) * 16
            start = max(0, align - 16)
            end = self._pos + chunk
            self._fh.seek(start)
            ct = self._fh.read(end - start)
            iv = ct[:16].hex() if align else self._iv_hex
            payload = ct[16:] if align else ct
            res = subprocess.run(
                ["openssl", "enc", "-d", "-aes-128-cfb", "-nopad",
                 "-K", self._key_hex, "-iv", iv],
                input=payload, capture_output=True, check=True,
            )
            pt = res.stdout
            out.write(pt[self._pos - align :])
            self._pos += chunk
            size -= chunk
        return out.getvalue()

    def close(self) -> None:
        try:
            self._fh.close()
        finally:
            super().close()


def load_key_from_csv(csv_path: Path, profile: str = "KonTiki2-ru") -> tuple[str, str]:
    rows = csv.reader(csv_path.read_text(encoding="utf-8-sig").splitlines())
    for row in rows:
        if row and row[0] == profile:
            return row[2].strip(), row[3].strip()
    raise KeyError(f"profile {profile!r} not found in {csv_path}")


def inspect_upx_archive(upx_path: Path, key_hex: str, iv_hex: str) -> dict:
    """List ZIP entries and confirm radio partitions are absent from the OTA."""
    with LocalUpxStream(upx_path, key_hex, iv_hex) as stream:
        with zipfile.ZipFile(stream) as zf:
            entries = [
                {"filename": ent.filename, "size": ent.file_size}
                for ent in zf.infolist()
            ]
            names = {Path(e["filename"]).name.lower() for e in entries}
            missing = [
                part for part in OTA_PARTITION_GAPS
                if f"{part}.img" not in names and f"{part}.new.dat.br" not in names
            ]
            metadata = ""
            if "META-INF/com/android/metadata" in zf.namelist():
                metadata = zf.read("META-INF/com/android/metadata").decode("utf-8", errors="replace")
    return {
        "entries": entries,
        "missing_radio_partitions": missing,
        "metadata": metadata.strip(),
    }


def sanitize_wcnss_cfg(text: str) -> str:
    """Redact placeholder/assigned MAC lines before any reporting."""
    out = []
    for line in text.splitlines():
        if re.match(r"^\s*Intf\d+MacAddress\s*=", line):
            key = line.split("=", 1)[0].strip()
            out.append(f"{key}=REDACTED")
        else:
            out.append(line)
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


def reconstruct_sdat_image(transfer_list: Path, new_dat: Path, out_img: Path) -> None:
    """Reconstruct sparse Android block-OTA image from transfer.list + new.dat."""
    lines = transfer_list.read_text(encoding="utf-8").splitlines()
    if len(lines) < 4:
        raise ValueError("invalid transfer list")
    total_blocks = int(lines[1])
    block_size = 4096
    with new_dat.open("rb") as src, out_img.open("wb") as dst:
        dst.truncate(total_blocks * block_size)
        for line in lines[4:]:
            parts = line.split()
            if not parts or parts[0] != "new":
                continue
            nums = [int(x) for x in parts[1].split(",")]
            cnt = nums[0]
            for i in range(1, cnt, 2):
                begin, end = nums[i], nums[i + 1]
                dst.seek(begin * block_size)
                dst.write(src.read((end - begin) * block_size))


def _matches_any(name: str, patterns: tuple[re.Pattern, ...]) -> bool:
    if name.lower() in FORBIDDEN_NAMES:
        return False
    return any(pat.match(name) for pat in patterns)


def stage_from_directories(
    out_fw: Path,
    modem_dir: Path | None = None,
    bt_dir: Path | None = None,
    board_subdir: str = "onyx_kontiki2",
) -> dict:
    """Copy allowlisted non-unique wireless firmware into a /lib/firmware staging layout."""
    staged = []
    skipped = []

    if modem_dir is not None:
        m_dest = out_fw / "qcom" / "sdm636" / "onyx" / "kontiki2"
        b_dest = out_fw / "ath10k" / "WCN3990" / "hw1.0" / board_subdir
        m_dest.mkdir(parents=True, exist_ok=True)
        b_dest.mkdir(parents=True, exist_ok=True)
        for p in sorted(modem_dir.rglob("*")):
            if not p.is_file():
                continue
            if not _matches_any(p.name, MODEM_ALLOW_PATTERNS):
                skipped.append(str(p.name))
                continue
            lname = p.name.lower()
            if lname.startswith("bdwlan"):
                target = b_dest / p.name
            elif lname in ("wlanmdsp.mbn", "data.msc", "qdsp6m.qdb"):
                # tqftpserv maps /readonly/firmware/image/<name> -> /lib/firmware/<name>
                target = out_fw / lname
            else:
                target = m_dest / p.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            staged.append({
                "src": p.name,
                "dst": str(target.relative_to(out_fw)),
                "size": target.stat().st_size,
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            })

    if bt_dir is not None:
        qca_dest = out_fw / "qca"
        qca_dest.mkdir(parents=True, exist_ok=True)
        for p in sorted(bt_dir.rglob("*")):
            if not p.is_file():
                continue
            if not _matches_any(p.name, BT_ALLOW_PATTERNS):
                skipped.append(str(p.name))
                continue
            target = qca_dest / p.name.lower()
            shutil.copy2(p, target)
            staged.append({
                "src": p.name,
                "dst": str(target.relative_to(out_fw)),
                "size": target.stat().st_size,
                "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
            })

    return {"staged": staged, "skipped": sorted(set(skipped))}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    po = sub.add_parser("inspect-upx", help="inspect encrypted local .upx OTA archive")
    po.add_argument("upx", type=Path)
    po.add_argument("--keys-csv", type=Path, help="local BooxKeys.csv")
    po.add_argument("--key-hex", help="AES-128 key hex")
    po.add_argument("--iv-hex", help="AES-128 initial IV hex")
    po.add_argument("--profile", default="KonTiki2-ru")

    ps = sub.add_parser("stage", help="stage allowlisted firmware from read-only dumps")
    ps.add_argument("--out", type=Path, required=True, help="staging /lib/firmware root")
    ps.add_argument("--modem-dir", type=Path, help="read-only modem image mount/extract dir")
    ps.add_argument("--bt-dir", type=Path, help="read-only bt_firmware image mount/extract dir")

    args = p.parse_args()
    if args.cmd == "inspect-upx":
        if args.keys_csv:
            key_hex, iv_hex = load_key_from_csv(args.keys_csv, args.profile)
        elif args.key_hex and args.iv_hex:
            key_hex, iv_hex = args.key_hex, args.iv_hex
        else:
            p.error("provide --keys-csv or both --key-hex and --iv-hex")
        report = inspect_upx_archive(args.upx, key_hex, iv_hex)
        print(json.dumps(report, indent=2))
        return 0

    report = stage_from_directories(args.out, modem_dir=args.modem_dir, bt_dir=args.bt_dir)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
