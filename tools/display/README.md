# Offline display tools

Host-only research helpers for E-Ink formats. Inputs must be regular files (symlinks and device nodes are refused, and inputs are capped at 256 MiB); the tools do not call ioctls, access sysfs, or communicate with a reader. `ioctl-dump` output is opaque capture data: keep raw captures local and do not commit unsanitized output.

```sh
cargo test --manifest-path tools/display/Cargo.toml
cargo run --manifest-path tools/display/Cargo.toml -- wbf inspect /path/to/local.wbf
cargo run --manifest-path tools/display/Cargo.toml -- wbf extract /path/to/local.wbf 2 0 /tmp/gc16-t0.phases
cargo run --manifest-path tools/display/Cargo.toml -- pattern /tmp/checker.gray8 1872 1404 checker
cargo run --manifest-path tools/display/Cargo.toml -- mock-gray /tmp/checker.gray8 1872 1404
cargo run --manifest-path tools/display/Cargo.toml -- fb2pgm fb.raw fb.pgm 1872 1404 7552 rgba
cargo run --manifest-path tools/display/Cargo.toml -- ioctl-dump 0x700c captured-40-bytes.bin
python3 tools/display/wbf_decode.py inspect /path/to/local.wbf
python3 -m unittest discover -s tools/display -v
```

`wbf extract` writes one unpacked 2-bit phase value per output byte and refuses to overwrite an existing file. `fb2pgm` requires an explicit format, width, height, and stride; supported byte layouts are `gray8`, `rgba`, `bgra`, `rgbx`, and `bgrx`. The captured Kon-Tiki 2 framebuffer layout has not been established, so callers must not infer that `rgba` or the stock stride is correct.

`pattern` writes raw 8-bit grayscale, not PGM. `mock-gray` checks the exact byte count and reports a deterministic hash/range; it does not simulate DSI, waveform state, panel physics, or optical output.

`ioctl-dump` accepts only the stock ioctl capture sizes documented by the existing static analysis: 40 bytes for `0x700c`, 4 for `0x700d`. It prints an opaque byte dump and deliberately does not assign field names.

The WBF tools follow the public GlassineOS header/table/RLE descriptions. They enforce bounded reads and decoded-size limits and report the four-byte table check byte, but do not validate a CRC, panel-lot match, waveform authenticity, or compatibility with ED078KH4. The OTA WBF is not included in this repository; use only a separately authorized local file, and never commit proprietary firmware.
