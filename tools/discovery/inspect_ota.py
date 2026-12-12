#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Inspect selected entries of the public, fixed Kon-Tiki 2 OTA (no ADB, host-only)."""

import argparse
import csv
import hashlib
import io
from pathlib import Path
import struct
import urllib.request
import zipfile

from Crypto.Cipher import AES


URL = "https://onyx-boox.ru/files/kontiki2/update.upx"
KEY_INDEX = ("https://raw.githubusercontent.com/Hagb/decryptBooxUpdateUpx/"
             "8f092ad8908146360dec0a4385c29b98174acf5d/BooxKeys.csv")
LENGTH = 1933152345
ETAG = '"6728a2b9-73399059"'
MIB = 1024 * 1024
TARGETS = {"boot.img", "recovery.img", "vbmeta.img", "dtbo.img", "vendor_boot.img"}


class PublicOta(io.RawIOBase):
    """AES-CFB128 resynchronizes from the preceding ciphertext block."""

    def __init__(self, key, initial_iv):
        self.key = key
        self.initial_iv = initial_iv
        self.pos = self.wire_bytes = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        base = {0: 0, 1: self.pos, 2: LENGTH}[whence]
        if base + offset < 0:
            raise OSError("negative offset")
        self.pos = base + offset
        return self.pos

    def read(self, size=-1):
        if size < 0:
            size = LENGTH - self.pos
        size = min(size, LENGTH - self.pos)
        if size <= 0:
            return b""
        while_len = min(size, 2 * MIB)
        out = io.BytesIO()
        while size:
            count = min(while_len, size)
            align = self.pos // 16 * 16
            start = max(0, align - 16)
            end = self.pos + count - 1
            if self.wire_bytes + end - start + 1 > 140 * MIB:
                raise OSError("transfer budget exceeded")
            req = urllib.request.Request(URL, headers={"Range": f"bytes={start}-{end}",
                                                        "If-Range": ETAG})
            with urllib.request.urlopen(req, timeout=30) as reply:
                if (reply.status != 206 or reply.headers.get("ETag") != ETAG
                        or reply.headers.get("Content-Range") != f"bytes {start}-{end}/{LENGTH}"):
                    raise OSError("OTA does not match the pinned HTTP metadata")
                ciphertext = reply.read(end - start + 2)
            if len(ciphertext) != end - start + 1:
                raise OSError("short or oversized range response")
            self.wire_bytes += len(ciphertext)
            iv = ciphertext[:16] if align else self.initial_iv
            payload = ciphertext[16:] if align else ciphertext
            decrypted = AES.new(self.key, AES.MODE_CFB, iv=iv, segment_size=128).decrypt(payload)
            out.write(decrypted[self.pos - align:])
            self.pos += count
            size -= count
        return out.getvalue()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="new host directory for selected proprietary images")
    p.add_argument("--metadata", action="store_true", help="print the official OTA build metadata")
    args = p.parse_args()
    with urllib.request.urlopen(KEY_INDEX, timeout=15) as result:
        rows = csv.reader(result.read(512 * 1024).decode("utf-8-sig").splitlines())
        row = next(r for r in rows if r and r[0] == "KonTiki2-ru")
    stream = PublicOta(bytes.fromhex(row[2]), bytes.fromhex(row[3]))
    with zipfile.ZipFile(stream) as z:
        entries = z.infolist()
        for ent in entries:
            print(f"{ent.file_size:>12} {ent.compress_size:>12} {ent.filename!r}", flush=True)
        if args.metadata:
            info = z.getinfo("META-INF/com/android/metadata")
            if info.file_size > 64 * 1024:
                raise OSError("unexpectedly large metadata")
            print("[OTA metadata]\n" + z.read(info).decode(), end="", flush=True)
        if args.out:
            args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
            for ent in entries:
                name = Path(ent.filename).name
                if name not in TARGETS or ent.file_size > 64 * MIB or ent.compress_size > 64 * MIB:
                    continue
                data = z.read(ent)  # checks selected entry CRC
                (args.out / name).write_bytes(data)
                print(f"{name} sha256={hashlib.sha256(data).hexdigest()}", flush=True)
                if data.startswith(b"ANDROID!"):
                    kernel, _, ramdisk, _, _, _, _, pagesize, version = struct.unpack_from("<9I", data, 8)
                    if version <= 2:
                        print(f"{name}: legacy header v{version}, page={pagesize}, "
                              f"kernel bytes={kernel}, ramdisk bytes={ramdisk}", flush=True)
    print(f"Downloaded only {stream.wire_bytes} ciphertext bytes", flush=True)


if __name__ == "__main__":
    main()
