#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Rebuild only the signed Kon-Tiki 2 3.3.2-mc stock recovery on the host."""

import argparse
import hashlib
import os
from pathlib import Path

from bsdiff4 import patch


def checked_read(path, size, sha256):
    with path.open("rb") as f:
        data = f.read(size + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"not the pinned 3.3.2-mc input: {path.name}")
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("boot", type=Path)
    p.add_argument("delta", type=Path)
    p.add_argument("recovery", type=Path, help="new local file")
    args = p.parse_args()
    try:
        boot = checked_read(args.boot, 12973352, "bfb6f6e53c33ca32d488510dde49cc7be3fd5b6cf6bb78e3ededebf21782c1be")
        delta = checked_read(args.delta, 6300680, "117737da28a489d23c446219f66c337ea5dbab6c792ae7a84373119e22b10c79")
        image = patch(boot, delta)
        digest = hashlib.sha256(image).hexdigest()
        if (len(image) != 19252524 or hashlib.sha1(image).hexdigest() != "9bc7d100a0f26872271a4f98df4d6046d5de62a0"
                or digest != "151fbe43ba6c95f41c4d276704a692a8c778b91ced547d82840b7178945301bf"):
            raise ValueError("reconstructed recovery differs from the verified stock target")
        fd = os.open(args.recovery, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(image)
        except BaseException:
            args.recovery.unlink()
            raise
        print(f"Stock recovery SHA-256={digest}")
    except (OSError, ValueError) as exc:
        p.exit(1, f"Recovery reconstruction failed: {exc}\n")


if __name__ == "__main__":
    main()
