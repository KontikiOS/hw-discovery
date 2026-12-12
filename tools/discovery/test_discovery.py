# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

import hashlib
import re
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from collect import sanitize_cmdline
from derive import geometry, main as derive_main, stats
from inspect_boot import fdt_fields


class DiscoveryTests(unittest.TestCase):
    def test_command_line_does_not_save_serial_or_partuuid(self):
        data = (b"ro androidboot.hardware=qcom androidboot.serialno=unique-example "
                b"root=PARTUUID=4e888888-aaaa-bbbb-cccc-0123456789ab "
                b"mac=00:de:ad:be:ef:99 unrelated=hide")
        out = sanitize_cmdline(data).decode()
        self.assertIn("androidboot.hardware=qcom\n", out)
        self.assertIn("root=[REDACTED]", out)
        for marker in ("unique-example", "0123456789ab", "be:ef:99", "hide"):
            self.assertNotIn(marker, out)
        self.assertIn("non-allowlisted tokens: 3", out)

    def test_partition_names_and_inclusive_end(self):
        observed = (
            "lrwxrwxrwx boot -> /dev/block/mmcblk0p8\n"
            "lrwxrwxrwx /dev/block/by-name/boot -> /dev/block/mmcblk0p8\n"
            "[/sys/block/mmcblk0/mmcblk0p8/start]\n23\n"
            "[/sys/block/mmcblk0/mmcblk0p8/size]\n5\n"
        )
        self.assertEqual(geometry(observed), [(8, "boot", 23, 5, 27)])
        with self.assertRaises(ValueError):
            geometry(observed + observed.replace("boot", "recovery").replace("p8", "p9"))

    def test_cpu_occupancy_ignores_guest_double_counting(self):
        memory = "".join(f"{key}: 100 kB\n" for key in
                         ("MemTotal", "MemFree", "MemAvailable", "Cached", "SwapTotal", "SwapFree"))
        start = "[/proc/uptime]\n10.00 2\ncpu 10 0 10 50 0 0 0 0 5 0\n" + memory
        end = "[/proc/uptime]\n12.00 4\ncpu 20 0 10 130 10 0 0 0 10 0\n" + memory
        out = stats(start, end)
        self.assertIn("cpu_busy_pct=10.00", out)
        self.assertRegex(out, re.compile(r"MemFree_KiB=100 -> 100"))

    def test_derive_writes_file_hashes(self):
        memory = "".join(f"{key}: 100 kB\n" for key in
                         ("MemTotal", "MemFree", "MemAvailable", "Cached", "SwapTotal", "SwapFree"))
        start = "[/proc/uptime]\n10.00 2\ncpu 10 0 10 50 0 0 0 0 5 0\n" + memory
        end = "[/proc/uptime]\n12.00 4\ncpu 20 0 10 130 10 0 0 0 10 0\n" + memory
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            snapshot = root / "snapshot"
            files = snapshot / "files"
            files.mkdir(parents=True)
            (snapshot / "storage.txt").write_text(
                "lrwxrwxrwx boot -> /dev/block/mmcblk0p8\n"
                "[/sys/block/mmcblk0/mmcblk0p8/start]\n23\n"
                "[/sys/block/mmcblk0/mmcblk0p8/size]\n5\n"
            )
            (snapshot / "sample-a.txt").write_text(start)
            (snapshot / "sample-b.txt").write_text(end)
            payload = b"snapshot payload"
            (files / "payload.bin").write_bytes(payload)
            output = root / "derived"

            with patch("sys.argv", ["derive.py", str(snapshot), str(output)]):
                derive_main()

            self.assertEqual(
                (output / "sha256.txt").read_text(),
                f"{hashlib.sha256(payload).hexdigest()}  files/payload.bin\n",
            )

    def test_extracts_only_allowlisted_fdt_fields(self):
        names = b"compatible\0serial-number\0"
        def prop(offset, value):
            return (struct.pack(">3I", 3, len(value), offset) + value
                    + b"\0" * ((-len(value)) % 4))

        st = (struct.pack(">2I", 1, 0) + prop(0, b"qcom,sdm636\0qcom,mtp\0")
              + prop(11, b"not-for-export\0") + struct.pack(">2I", 2, 9))
        total = 56 + len(st) + len(names)
        fdt = (struct.pack(">10I", 0xD00DFEED, total, 56, 56 + len(st), 40,
                           17, 16, 0, len(names), len(st)) + b"\0" * 16 + st + names)
        self.assertEqual(fdt_fields(fdt), (total, {("/", "compatible"): "qcom,sdm636 · qcom,mtp"}))


if __name__ == "__main__":
    unittest.main()
