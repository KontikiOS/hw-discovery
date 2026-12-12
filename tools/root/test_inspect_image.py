# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

from pathlib import Path
import struct
import tempfile
import unittest

from inspect_image import inspect_image


class InspectTest(unittest.TestCase):
    def test_optional_ramdisk_and_truncation(self):
        header = bytearray(4096)
        struct.pack_into("<8s9I", header, 0, b"ANDROID!", 3, 0, 0, 0, 0, 0, 0, 4096, 0)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "image"
            path.write_bytes(header + b"abc")
            self.assertEqual(inspect_image(path)["ramdisk_format_hint"], "absent")
            struct.pack_into("<I", header, 16, 8)
            path.write_bytes(header + b"abc")
            with self.assertRaisesRegex(ValueError, "truncated"):
                inspect_image(path)
            path.write_bytes(header + b"abc" + bytes(4093) + b"070701ab" + b"AVBf" + bytes(60))
            result = inspect_image(path)
            self.assertEqual(result["ramdisk_format_hint"], "cpio newc")
            self.assertTrue(result["avb_footer_magic_at_eof_minus_64"])
