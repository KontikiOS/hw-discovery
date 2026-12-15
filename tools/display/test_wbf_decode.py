# SPDX-License-Identifier: MIT
import struct
import unittest
from pathlib import Path

from wbf_decode import Wbf, WbfError, read_input


def put24(data, offset, value):
    data[offset : offset + 3] = bytes((value & 255, (value >> 8) & 255, (value >> 16) & 255))


def put_entry(data, offset, value):
    put24(data, offset, value)
    data[offset + 3] = ((value & 255) + (value >> 8 & 255) + (value >> 16 & 255)) & 255


def fixture():
    data = bytearray(320)
    struct.pack_into("<I", data, 4, len(data))
    data[0x17] = 4
    data[0x25] = 0
    data[0x26] = 1
    data[0x28:0x2A] = bytes((0xFF, 0xFE))
    put24(data, 0x20, 64)
    data[0x30:0x33] = bytes((0, 10, 20))
    put_entry(data, 64, 80)
    put_entry(data, 80, 100)
    put_entry(data, 84, 310)
    data[100:103] = bytes((0, 63, 0xFE))
    data[103:295] = bytes((0x55,)) * 192
    data[295] = 0xFF
    data[310] = 0xFF
    return data


class WbfTests(unittest.TestCase):
    def test_refuses_device_nodes(self):
        device = Path("/dev/null")
        if not device.exists():
            self.skipTest("Unix device node required")
        with self.assertRaises(WbfError):
            read_input(device)

    def test_decodes_and_selects_temperature_bin(self):
        waveform = Wbf(fixture())
        self.assertEqual(len(waveform.decode(0, 0)), 1024)
        self.assertEqual(waveform.decode(0, 0)[:4], bytes((0, 0, 0, 0)))
        self.assertEqual(waveform.decode(0, 0)[256:260], bytes((1, 1, 1, 1)))
        self.assertEqual(waveform.temperature_index(9), 0)
        self.assertEqual(waveform.temperature_index(19), 1)
        self.assertEqual(waveform.temperature_index(20), 1)

    def test_reports_additive_table_checksum(self):
        waveform = Wbf(fixture())
        self.assertEqual(waveform.checksum_errors(), [])
        data = fixture()
        data[67] ^= 0xFF
        self.assertEqual(Wbf(data).checksum_errors(), [(64, 0xAF, 0x50)])

    def test_rejects_bad_pointer_and_incomplete_stream(self):
        data = fixture()
        put24(data, 0x20, 0xFFFFFE)
        with self.assertRaises(WbfError):
            Wbf(data)
        data = fixture()
        put24(data, 84, 100)
        data[100:104] = bytes((0, 0, 0, 0xFF))
        waveform = Wbf(data)
        with self.assertRaises(WbfError):
            waveform.decode(0, 1)
        data = fixture()
        data[0x26] = 62
        with self.assertRaises(WbfError):
            Wbf(data)


if __name__ == "__main__":
    unittest.main()
