#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KontikiOS contributors

"""Reproduce the partition table, passive statistics and binary hash manifest offline."""

import argparse
import gzip
import hashlib
import re
from pathlib import Path


def geometry(text):
    names = {int(n): name for name, n in re.findall(
        r"(?m) ([A-Za-z0-9_-]+) -> /dev/block/mmcblk0p(\d+)$", text)}
    fields = {(int(n), attr): int(value) for n, attr, value in re.findall(
        r"\[.*/mmcblk0p(\d+)/(start|size)\]\n(\d+)", text)}
    rows = []
    for n, name in sorted(names.items()):
        start, size = fields[n, "start"], fields[n, "size"]
        rows.append((n, name, start, size, start + size - 1))
    if not rows or any(a[4] >= b[2] for a, b in zip(rows, rows[1:])):
        raise ValueError("table empty, unsorted or overlapping")
    return rows


def stats(a, b):
    def cpu(s):
        return [int(i) for i in re.search(r"(?m)^cpu +(.+)$", s)[1].split()[:8]]

    def uptime(s):
        return float(re.search(r"/proc/uptime\]\n([\d.]+)", s)[1])

    def mem(s, key):
        return int(re.search(rf"(?m)^{key}:\s*(\d+) kB$", s)[1])

    delta = [y - x for x, y in zip(cpu(a), cpu(b))]
    if not sum(delta) or min(delta) < 0:
        raise ValueError("unusable aggregate CPU counters")
    busy = (sum(delta) - delta[3] - delta[4]) / sum(delta)
    lines = [f"wall_uptime_delta_s={uptime(b) - uptime(a):.2f}", f"cpu_busy_pct={100 * busy:.2f}",
             f"cpu_jiffies_delta={delta}"]
    lines += [f"{k}_KiB={mem(a,k)} -> {mem(b,k)}" for k in
              ("MemTotal", "MemFree", "MemAvailable", "Cached", "SwapTotal", "SwapFree")]
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot", type=Path)
    p.add_argument("out", type=Path)
    opts = p.parse_args()
    opts.out.mkdir(parents=True, exist_ok=False, mode=0o700)
    raw = opts.snapshot
    table = "| № | Раздел | LBA начала | Секторов | Последний LBA |\n|--:|---|--:|--:|--:|\n"
    table += "".join(f"| {n} | `{name}` | {start} | {size} | {end} |\n"
                     for n, name, start, size, end in geometry((raw / "storage.txt").read_text()))
    (opts.out / "partitions.md").write_text(table)
    (opts.out / "passive.txt").write_text(stats(*[(raw / f"sample-{k}.txt").read_text() for k in "ab"]) + "\n")
    blob = raw / "files/proc/config.gz"
    if blob.exists():
        (opts.out / "kernel.config").write_bytes(gzip.decompress(blob.read_bytes()))
    with (opts.out / "sha256.txt").open("w") as out:
        for f in sorted((raw / "files").rglob("*")):
            if f.is_file():
                with f.open("rb") as stream:
                    digest = hashlib.sha256()
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                out.write(f"{digest.hexdigest()}  {f.relative_to(raw)}\n")


if __name__ == "__main__":
    main()
