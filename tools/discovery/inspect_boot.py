#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Examine the public legacy OTA boot image and its embedded FDTs offline."""

import argparse
import hashlib
from pathlib import Path
import struct
import zlib

from collect import sanitize_cmdline


MAGIC = b"\xd0\x0d\xfe\xed"
PROPERTIES = {
    "/": {"model", "compatible", "qcom,msm-id", "qcom,board-id"},
    "/eink-timings": {"panel_name", "xres", "yres", "frame_rate", "sdclk-frequency"},
    "/sepdc": {"compatible", "status"},
    "/epdc-thermal-zones/thermal-zones-0": {"type", "factor"},
    "/epdc-thermal-zones/thermal-zones-1": {"type", "factor"},
}
TEXT = {"model", "compatible", "panel_name", "status", "type"}


def fdt_fields(blob):
    _, length, struct_off, strings_off, reserve_off, version, _, _, strings_len, struct_len = (
        struct.unpack_from(">10I", blob)
    )
    if (version < 17 or length > len(blob) or reserve_off < 40 or
            struct_off + struct_len > length or strings_off + strings_len > length):
        raise ValueError("invalid FDT header")
    st = blob[struct_off:struct_off + struct_len]
    strings = blob[strings_off:strings_off + strings_len]
    nodes = []
    pos = 0
    fields = {}
    while pos < len(st):
        token, = struct.unpack_from(">I", st, pos)
        pos += 4
        if token == 1:  # FDT_BEGIN_NODE
            end = st.index(0, pos)
            nodes.append(st[pos:end].decode("ascii"))
            pos = (end + 4) & ~3
        elif token == 2:  # FDT_END_NODE
            nodes.pop()
        elif token == 3:  # FDT_PROP
            size, nameoff = struct.unpack_from(">2I", st, pos)
            pos += 8
            name = strings[nameoff:strings.index(0, nameoff)].decode("ascii")
            path = "/".join(nodes) or "/"
            if name in PROPERTIES.get(path, set()):
                field = st[pos:pos + size]
                fields[path, name] = (field.rstrip(b"\0").decode().replace("\0", " · ") if name in TEXT
                                      else " ".join(f"0x{v:08x}" for v, in struct.iter_unpack(">I", field)))
            pos += (size + 3) & ~3
        elif token == 9:  # FDT_END
            return length, fields
        elif token != 4:  # FDT_NOP
            raise ValueError(f"unknown FDT token {token}")
    raise ValueError("missing FDT_END")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("boot", type=Path)
    p.add_argument("--dtb-dir", type=Path, help="new local directory for public OTA DTBs")
    p.add_argument("--image", type=Path, help="save the inflated arm64 kernel to a new local file")
    args = p.parse_args()
    data = args.boot.read_bytes()
    if not data.startswith(b"ANDROID!"):
        p.error("missing Android boot magic")
    kernel, _, ramdisk, _, second, _, _, page, version = struct.unpack_from("<9I", data, 8)
    if version != 0 or page not in {2048, 4096, 8192, 16384} or page + kernel > len(data):
        p.error("this parser accepts only valid Android boot header v0 with a bounded kernel")
    print(f"v{version}, page={page}, kernel={kernel}, ramdisk={ramdisk}, second={second}")
    print(f"image sha256={hashlib.sha256(data).hexdigest()}")
    defaults = data[64:576].split(b"\0", 1)[0] + data[608:1632].split(b"\0", 1)[0]
    print("[boot header cmdline (not live cmdline)]")
    print(sanitize_cmdline(defaults).decode(), end="")
    payload = data[page:page + kernel]
    candidates = []
    if payload.startswith(b"\x1f\x8b"):
        decomp = zlib.decompressobj(31)
        image = decomp.decompress(payload, 96 * 1024**2 + 1)
        if not decomp.eof:
            p.error("invalid or oversized gzip stream")
        tail = decomp.unused_data
        print(f"gzip kernel: expanded={len(image)}, arm64 Image magic={image[56:60] == b'ARMd'}, "
              f"trailing bytes in kernel payload={len(tail)}")
        if args.image:
            with args.image.open("xb") as out:
                out.write(image)
        candidates += [("after-gzip", tail), ("in-expanded-image", image)]
    else:
        candidates.append(("in-boot-payload", payload))
    if args.dtb_dir:
        args.dtb_dir.mkdir(mode=0o700, parents=True, exist_ok=False)
    count = 0
    for location, area in candidates:
        pos = 0
        while (pos := area.find(MAGIC, pos)) >= 0:
            try:
                length, fields = fdt_fields(area[pos:])
            except (ValueError, IndexError, struct.error):
                pos += 4
                continue
            count += 1
            block = area[pos:pos + length]
            print(f"[FDT {count}; {location}+0x{pos:x}, {length} bytes; "
                  f"sha256={hashlib.sha256(block).hexdigest()}]")
            for (node, prop), value in fields.items():
                print(f"{node} {prop}={value}")
            if args.dtb_dir:
                (args.dtb_dir / f"dtb-{count:02d}.dtb").write_bytes(block)
            pos += length
    print(f"valid FDTs={count}")


if __name__ == "__main__":
    main()
