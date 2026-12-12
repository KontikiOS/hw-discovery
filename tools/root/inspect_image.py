#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Inspect an offline legacy Android boot/recovery image; never extract cpio or write."""

import argparse
import hashlib
from pathlib import Path
import struct


def inspect_image(path):
    with path.open("rb") as f:
        size = f.seek(0, 2)
        if not 1632 <= size <= 64 * 1024**2:
            raise ValueError("image size outside Kon-Tiki 2 limits")
        f.seek(0)
        header = f.read(1660)
        if header[:8] != b"ANDROID!":
            raise ValueError("missing Android boot magic")
        kernel, _, ramdisk, _, second, _, _, page, version = struct.unpack_from("<9I", header, 8)
        if version != 0 or page not in {2048, 4096, 8192, 16384} or not kernel:
            raise ValueError("expected a legacy v0 image with a non-empty kernel")

        def align(count):
            return (count + page - 1) // page * page

        ramdisk_at = page + align(kernel)
        second_at = ramdisk_at + align(ramdisk)
        # A final payload need not fill its last page (e.g. the stock OTA boot).
        if max(page + kernel, ramdisk_at + ramdisk if ramdisk else 0,
               second_at + second if second else 0) > size:
            raise ValueError("image truncated in a declared payload")
        f.seek(ramdisk_at)
        prefix = f.read(min(ramdisk, 8))
        codecs = {b"\x1f\x8b": "gzip", b"\x02\x21\x4c\x18": "lz4 legacy",
                  b"\x04\x22\x4d\x18": "lz4 frame", b"\xfd7zXZ\x00": "xz",
                  b"070701": "cpio newc", b"070702": "cpio crc"}
        codec = next((name for magic, name in codecs.items() if prefix.startswith(magic)),
                     "unknown" if ramdisk else "absent")
        f.seek(-64, 2)
        footer = f.read(4) == b"AVBf"
        f.seek(0)
        digest = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
        return {"bytes": size, "sha256": digest.hexdigest(),
                "header_version": version, "page_bytes": page, "kernel_bytes": kernel,
                "ramdisk_bytes": ramdisk, "ramdisk_format_hint": codec, "second_bytes": second,
                "avb_footer_magic_at_eof_minus_64": footer}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        for key, value in inspect_image(args.image).items():
            print(f"{key}={value}")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Image inspection failed: {exc}\n")


if __name__ == "__main__":
    main()
