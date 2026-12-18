#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Offline unit tests for Kon-Tiki 2 wireless firmware & OTA tools."""

from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_firmware_manifest as cfm
import extract_ota_wireless as eow
import pack_ath10k_bdf as pab


def make_synthetic_elf32(phnum: int) -> bytes:
    hdr = bytearray(52)
    hdr[0:4] = b"\x7fELF"
    hdr[4] = 1  # ELF32
    hdr[5] = 1  # LE
    struct.pack_into("<H", hdr, 44, phnum)
    return bytes(hdr) + (b"\x00" * 32 * phnum)


def make_synthetic_tlv(tlv_type: int, body: bytes) -> bytes:
    type_len = (len(body) << 8) | (tlv_type & 0xff)
    return struct.pack("<I", type_len) + body


class TestWirelessTools(unittest.TestCase):
    def test_board2_roundtrip(self):
        bdf = b"\xaa\xbb\xcc" * 512
        blob = pab.build_board_2([
            ("bus=snoc,qmi-board-id=ff,qmi-chip-id=30214,variant=onyx_kontiki2", bdf),
            ("bus=snoc,qmi-board-id=ff", bdf),
        ])
        parsed = pab.parse_board_2(blob)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["name"], "bus=snoc,qmi-board-id=ff,qmi-chip-id=30214,variant=onyx_kontiki2")
        self.assertEqual(parsed[0]["size"], len(bdf))
        with self.assertRaises(ValueError):
            pab.parse_board_2(blob[:-10])

    def test_manifest_valid_and_rejects_forbidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mss = root / "qcom/sdm636/onyx/kontiki2"
            mss.mkdir(parents=True)
            (mss / "mba.mbn").write_bytes(make_synthetic_elf32(1))
            (mss / "modem.mdt").write_bytes(make_synthetic_elf32(3))
            for i in range(3):
                (mss / f"modem.b{i:02d}").write_bytes(b"SEG")
            (root / "wlanmdsp.mbn").write_bytes(make_synthetic_elf32(2))
            wdir = root / "ath10k/WCN3990/hw1.0"
            (wdir / "onyx_kontiki2").mkdir(parents=True)
            (wdir / "firmware-5.bin").write_bytes(b"QCA-ATH10K\x00\x00\x02\x00\x00\x00\x04\x00\x00\x00\x00\x00\x00\x00")
            bdf = b"\x01\x02\x03\x04" * 512
            (wdir / "onyx_kontiki2/board-2.bin").write_bytes(
                pab.build_board_2([("bus=snoc,qmi-board-id=ff", bdf)])
            )
            qca = root / "qca"
            qca.mkdir()
            (qca / "crbtfw21.tlv").write_bytes(make_synthetic_tlv(1, b"\x00" * 32))
            # Outer TLV type 4 wrapping TLV type 2 (matches real WCN3990 crnv21.bin)
            (qca / "crnv21.bin").write_bytes(make_synthetic_tlv(4, make_synthetic_tlv(2, b"\x00" * 16)))

            res = cfm.validate_firmware_tree(root)
            self.assertTrue(res["ok"], res)

            # Forbidden per-unit file must fail validation
            (qca / "bt_nv.bin").write_bytes(b"PRIVATE")
            res_bad = cfm.validate_firmware_tree(root)
            self.assertFalse(res_bad["ok"])
            self.assertTrue(any("forbidden" in e for e in res_bad["errors"]))

    def test_sanitize_cfg_and_stage_exclusions(self):
        cfg = "Intf0MacAddress=001122334455\nBandCapability=0\n"
        redacted = eow.sanitize_wcnss_cfg(cfg)
        self.assertIn("Intf0MacAddress=REDACTED", redacted)
        self.assertNotIn("001122334455", redacted)

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            modem = t / "modem"
            bt = t / "bt"
            out = t / "fw"
            modem.mkdir()
            bt.mkdir()
            (modem / "mba.mbn").write_bytes(make_synthetic_elf32(1))
            (modem / "modem.mdt").write_bytes(make_synthetic_elf32(1))
            (modem / "modem.b00").write_bytes(b"SEG")
            (modem / "wlanmdsp.mbn").write_bytes(make_synthetic_elf32(2))
            (modem / "data.msc").write_bytes(b"MSC")
            (modem / "bdwlan.bin").write_bytes(b"BDF" * 500)
            (modem / "WCNSS_qcom_wlan_nv.bin").write_bytes(b"PRIVATE")
            (bt / "crbtfw21.tlv").write_bytes(make_synthetic_tlv(1, b"\x00" * 16))
            (bt / "crnv21.bin").write_bytes(make_synthetic_tlv(2, b"\x00" * 16))
            (bt / ".bt_nv.bin").write_bytes(b"PRIVATE")

            rep = eow.stage_from_directories(out, modem_dir=modem, bt_dir=bt)
            dsts = {x["dst"] for x in rep["staged"]}
            self.assertIn("qcom/sdm636/onyx/kontiki2/mba.mbn", dsts)
            self.assertIn("wlanmdsp.mbn", dsts)
            self.assertIn("data.msc", dsts)
            self.assertIn("ath10k/WCN3990/hw1.0/onyx_kontiki2/bdwlan.bin", dsts)
            self.assertIn("qca/crbtfw21.tlv", dsts)
            self.assertFalse((out / "qca/.bt_nv.bin").exists())
            self.assertFalse((out / "qcom/sdm636/onyx/kontiki2/WCNSS_qcom_wlan_nv.bin").exists())

    def test_upx_stream_decryption_and_ota_gap_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            plain_zip = t / "plain.zip"
            with zipfile.ZipFile(plain_zip, "w") as zf:
                zf.writestr("META-INF/com/android/metadata", "post-build=test\n")
                zf.writestr("vendor.new.dat.br", b"dummy")
            key_hex = "00112233445566778899aabbccddeeff"
            iv_hex = "ffeeddccbbaa99887766554433221100"
            upx = t / "update.upx"
            res = subprocess.run(
                ["openssl", "enc", "-e", "-aes-128-cfb", "-nopad",
                 "-K", key_hex, "-iv", iv_hex, "-in", str(plain_zip), "-out", str(upx)],
                capture_output=True, check=True,
            )
            self.assertEqual(res.returncode, 0)
            info = eow.inspect_upx_archive(upx, key_hex, iv_hex)
            self.assertEqual(info["missing_radio_partitions"], ["modem", "bluetooth", "dsp"])
            self.assertEqual(info["metadata"], "post-build=test")


if __name__ == "__main__":
    unittest.main()
