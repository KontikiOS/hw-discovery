#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Inspect and build ath10k QCA-ATH10K-BOARD (board-2.bin) containers."""

import argparse
import hashlib
from pathlib import Path
import struct
import subprocess


BOARD_MAGIC = b"QCA-ATH10K-BOARD\x00"
BOARD_MAGIC_ALIGNED_LEN = (len(BOARD_MAGIC) + 3) & ~3  # 20 bytes
IE_BOARD = 0
IE_BOARD_EXT = 1
IE_BOARD_NAME = 0
IE_BOARD_DATA = 1


def align4(n: int) -> int:
    return (n + 3) & ~3


def pack_ie(ie_id: int, payload: bytes) -> bytes:
    pad_len = align4(len(payload)) - len(payload)
    return struct.pack("<II", ie_id, len(payload)) + payload + (b"\x00" * pad_len)


def build_board_2(entries: list[tuple[str, bytes]]) -> bytes:
    """Build a QCA-ATH10K-BOARD (board-2.bin) blob from (board_name, bdf_bytes) pairs."""
    if not entries:
        raise ValueError("at least one (board_name, bdf_bytes) entry is required")
    chunks = [BOARD_MAGIC.ljust(BOARD_MAGIC_ALIGNED_LEN, b"\x00")]
    for name, bdf in entries:
        if not name or "\x00" in name:
            raise ValueError(f"invalid board name: {name!r}")
        if not bdf:
            raise ValueError(f"empty board data for {name!r}")
        inner = pack_ie(IE_BOARD_NAME, name.encode("ascii")) + pack_ie(IE_BOARD_DATA, bdf)
        chunks.append(pack_ie(IE_BOARD, inner))
    return b"".join(chunks)


def parse_board_2(raw: bytes) -> list[dict]:
    """Parse a QCA-ATH10K-BOARD blob into board entries."""
    if len(raw) < BOARD_MAGIC_ALIGNED_LEN or not raw.startswith(BOARD_MAGIC):
        raise ValueError("missing QCA-ATH10K-BOARD magic")
    pos = BOARD_MAGIC_ALIGNED_LEN
    results = []
    while pos + 8 <= len(raw):
        ie_id, ie_len = struct.unpack_from("<II", raw, pos)
        pos += 8
        aligned_len = align4(ie_len)
        if pos + aligned_len > len(raw):
            raise ValueError(f"truncated outer IE id={ie_id} len={ie_len}")
        ie_body = raw[pos : pos + ie_len]
        pos += aligned_len
        if ie_id not in (IE_BOARD, IE_BOARD_EXT):
            continue
        ipos = 0
        name = None
        data = None
        while ipos + 8 <= len(ie_body):
            sub_id, sub_len = struct.unpack_from("<II", ie_body, ipos)
            ipos += 8
            sub_aligned = align4(sub_len)
            if ipos + sub_aligned > len(ie_body):
                raise ValueError(f"truncated inner IE id={sub_id} len={sub_len}")
            sub_body = ie_body[ipos : ipos + sub_len]
            ipos += sub_aligned
            if sub_id == IE_BOARD_NAME:
                name = sub_body.decode("ascii", errors="replace")
            elif sub_id == IE_BOARD_DATA:
                data = sub_body
        if name is None or data is None:
            raise ValueError("board IE missing name or data sub-IE")
        results.append({
            "ie_type": ie_id,
            "name": name,
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    return results


def read_maybe_zst(path: Path) -> bytes:
    if path.suffix == ".zst":
        res = subprocess.run(["zstdcat", str(path)], capture_output=True, check=True)
        return res.stdout
    return path.read_bytes()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("inspect", help="list entries inside board-2.bin[.zst]")
    pi.add_argument("board_file", type=Path)

    pp = sub.add_parser("pack", help="package raw bdwlan.* into board-2.bin")
    pp.add_argument("bdf_input", type=Path, help="raw bdwlan.* / board.bin file")
    pp.add_argument("output", type=Path, help="output board-2.bin path")
    pp.add_argument("--board-id", default="ff", help="hex qmi-board-id (default: ff)")
    pp.add_argument("--chip-id", help="optional hex qmi-chip-id")
    pp.add_argument("--variant", default="onyx_kontiki2", help="optional DT variant")
    pp.add_argument("--include-fallback", action="store_true",
                    help="also emit fallback entry without variant/chip-id")

    args = p.parse_args()
    if args.cmd == "inspect":
        entries = parse_board_2(read_maybe_zst(args.board_file))
        for ent in entries:
            print(f"type={ent['ie_type']} size={ent['size']:>6} sha256={ent['sha256'][:16]} {ent['name']}")
        return 0

    bdf = args.bdf_input.read_bytes()
    board_id = f"{int(args.board_id, 16):x}"
    names = []
    if args.chip_id:
        chip_id = f"{int(args.chip_id, 16):x}"
        if args.variant:
            names.append(f"bus=snoc,qmi-board-id={board_id},qmi-chip-id={chip_id},variant={args.variant}")
        names.append(f"bus=snoc,qmi-board-id={board_id},qmi-chip-id={chip_id}")
    if args.include_fallback or not args.chip_id:
        names.append(f"bus=snoc,qmi-board-id={board_id}")
    blob = build_board_2([(n, bdf) for n in names])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(blob)
    print(f"Wrote {args.output} ({len(blob)} bytes, {len(names)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
