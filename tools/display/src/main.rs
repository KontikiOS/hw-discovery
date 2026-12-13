use std::env;
use std::fs::{self, OpenOptions};
use std::io::Write;

const MAX_INPUT_BYTES: u64 = 256 * 1024 * 1024;

use kontiki_display_tools::{
    framebuffer_to_gray, ioctl_size, pattern, validate_gray_frame, PixelFormat,
};

fn usage() -> &'static str {
    "Offline display tools (no device I/O):
  display-tools wbf inspect INPUT
  display-tools wbf extract INPUT MODE TEMP_INDEX OUTPUT
  display-tools pattern OUTPUT WIDTH HEIGHT white|black|gray|checker
  display-tools fb2pgm INPUT OUTPUT WIDTH HEIGHT STRIDE gray8|rgba|bgra|rgbx|bgrx
  display-tools ioctl-dump 0x700c|0x700d INPUT
  display-tools mock-gray INPUT WIDTH HEIGHT"
}

fn number(s: &str) -> Result<usize, String> {
    s.parse().map_err(|_| format!("invalid integer: {s}"))
}

fn write_new(path: &str, data: &[u8]) -> Result<(), String> {
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(path)
        .map_err(|e| format!("create {path}: {e}"))?;
    file.write_all(data)
        .map_err(|e| format!("write {path}: {e}"))
}

fn read_input(path: &str) -> Result<Vec<u8>, String> {
    let metadata = fs::symlink_metadata(path).map_err(|e| format!("stat {path}: {e}"))?;
    if !metadata.file_type().is_file() {
        return Err(format!(
            "{path}: input must be a regular file; symlinks and device nodes are refused"
        ));
    }
    if metadata.len() > MAX_INPUT_BYTES {
        return Err(format!("{path}: input exceeds the 256 MiB limit"));
    }
    fs::read(path).map_err(|e| format!("read {path}: {e}"))
}

fn run(args: &[String]) -> Result<(), String> {
    match args.get(1).map(String::as_str) {
        Some("wbf") => match args.get(2).map(String::as_str) {
            Some("inspect") if args.len() == 4 => {
                let bytes = read_input(&args[3])?;
                let w = kontiki_display_tools::wbf::Waveform::parse(&bytes)
                    .map_err(|e| format!("WBF parse: {e:?}"))?;
                println!("file_bytes={}", bytes.len());
                println!("frame_rate={}", w.frame_rate);
                println!("modes={}", w.modes);
                println!("temperature_bins={}", w.temperatures);
                println!("temperature_boundaries={:?}", w.temperature_boundaries);
                println!("mode_table_offset=0x{:x}", w.mode_table);
                for mode in 0..w.modes {
                    for temp in 0..w.temperatures {
                        let phases = w
                            .decode(mode, temp)
                            .map_err(|e| format!("WBF mode {mode} temp {temp}: {e:?}"))?;
                        println!(
                            "mode={mode} temp={temp} decoded_frames={}",
                            phases.len() / 1024
                        );
                    }
                }
                Ok(())
            }
            Some("extract") if args.len() == 7 => {
                let bytes = read_input(&args[3])?;
                let mode = number(&args[4])?;
                let temp = number(&args[5])?;
                let w = kontiki_display_tools::wbf::Waveform::parse(&bytes)
                    .map_err(|e| format!("WBF parse: {e:?}"))?;
                let phases = w
                    .decode(mode, temp)
                    .map_err(|e| format!("WBF decode: {e:?}"))?;
                write_new(&args[6], &phases)?;
                println!(
                    "wrote {} unpacked 2-bit phase values ({} frames) to {}",
                    phases.len(),
                    phases.len() / 1024,
                    args[6]
                );
                Ok(())
            }
            _ => Err(usage().into()),
        },
        Some("pattern") if args.len() == 6 => {
            let width = number(&args[3])?;
            let height = number(&args[4])?;
            let data = pattern(width, height, &args[5])?;
            write_new(&args[2], &data)?;
            println!(
                "wrote raw gray8 {}x{} pattern ({}) to {}",
                width, height, args[5], args[2]
            );
            Ok(())
        }
        Some("fb2pgm") if args.len() == 8 => {
            let input = read_input(&args[2])?;
            let width = number(&args[4])?;
            let height = number(&args[5])?;
            let stride = number(&args[6])?;
            let format = PixelFormat::try_from(args[7].as_str())?;
            let gray = framebuffer_to_gray(&input, width, height, stride, format)?;
            let mut pgm = format!("P5\n{width} {height}\n255\n").into_bytes();
            pgm.extend_from_slice(&gray);
            write_new(&args[3], &pgm)?;
            println!("converted {}x{} {} to {}", width, height, args[7], args[3]);
            Ok(())
        }
        Some("ioctl-dump") if args.len() == 4 => {
            let expected = ioctl_size(&args[2])?;
            let bytes = read_input(&args[3])?;
            if bytes.len() != expected {
                return Err(format!(
                    "{} capture has {} bytes; expected {expected}",
                    args[2],
                    bytes.len()
                ));
            }
            println!(
                "{}: {} opaque bytes; field layout and semantics remain unknown",
                args[2],
                bytes.len()
            );
            for (offset, chunk) in bytes.chunks(8).enumerate() {
                print!("{:04x}:", offset * 8);
                for byte in chunk {
                    print!(" {byte:02x}");
                }
                println!();
            }
            Ok(())
        }
        Some("mock-gray") if args.len() == 5 => {
            let bytes = read_input(&args[2])?;
            let stats = validate_gray_frame(&bytes, number(&args[3])?, number(&args[4])?)?;
            println!(
                "mock accepted gray8 frame: bytes={} min={} max={} fnv1a64={:016x}; no display was contacted",
                bytes.len(),
                stats.min,
                stats.max,
                stats.fnv1a64
            );
            Ok(())
        }
        _ => Err(usage().into()),
    }
}

#[cfg(test)]
mod tests {
    use super::read_input;

    #[cfg(unix)]
    #[test]
    fn refuses_device_nodes() {
        assert!(read_input("/dev/null").is_err());
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if let Err(error) = run(&args) {
        eprintln!("display-tools: {error}");
        std::process::exit(2);
    }
}
