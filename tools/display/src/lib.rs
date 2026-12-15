// SPDX-License-Identifier: MIT

pub mod wbf;

const MAX_PIXELS: usize = 64 * 1024 * 1024;

fn pixel_count(width: usize, height: usize) -> Result<usize, String> {
    let len = width
        .checked_mul(height)
        .filter(|n| width > 0 && height > 0 && *n <= MAX_PIXELS)
        .ok_or("invalid dimensions or image exceeds 64 Mi pixels")?;
    Ok(len)
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PixelFormat {
    Gray8,
    Rgba,
    Bgra,
    Rgbx,
    Bgrx,
}

impl TryFrom<&str> for PixelFormat {
    type Error = String;

    fn try_from(value: &str) -> Result<Self, Self::Error> {
        match value {
            "gray8" => Ok(Self::Gray8),
            "rgba" => Ok(Self::Rgba),
            "bgra" => Ok(Self::Bgra),
            "rgbx" => Ok(Self::Rgbx),
            "bgrx" => Ok(Self::Bgrx),
            _ => Err(format!("unsupported pixel format: {value}")),
        }
    }
}

pub fn pattern(width: usize, height: usize, kind: &str) -> Result<Vec<u8>, String> {
    let len = pixel_count(width, height)?;
    let mut out = vec![0; len];
    for y in 0..height {
        for x in 0..width {
            out[y * width + x] = match kind {
                "white" => 255,
                "black" => 0,
                "gray" => (x as u64 * 255 / width.saturating_sub(1).max(1) as u64) as u8,
                "checker" => {
                    if ((x / 16) + (y / 16)) % 2 == 0 {
                        0
                    } else {
                        255
                    }
                }
                _ => return Err(format!("unknown pattern: {kind}")),
            };
        }
    }
    Ok(out)
}

pub fn framebuffer_to_gray(
    input: &[u8],
    width: usize,
    height: usize,
    stride: usize,
    format: PixelFormat,
) -> Result<Vec<u8>, String> {
    let bpp = if format == PixelFormat::Gray8 { 1 } else { 4 };
    let pixels = pixel_count(width, height)?;
    let row_bytes = width
        .checked_mul(bpp)
        .ok_or("invalid or overflowing dimensions")?;
    if stride < row_bytes {
        return Err("stride is smaller than the visible row".into());
    }
    let required = stride
        .checked_mul(height)
        .filter(|n| *n <= MAX_PIXELS * 4)
        .ok_or("input size overflows address space")?;
    if input.len() != required {
        return Err(format!(
            "input has {} bytes; expected exactly {required}",
            input.len()
        ));
    }

    let mut out = vec![0; pixels];
    for y in 0..height {
        for x in 0..width {
            let src = y * stride + x * bpp;
            let r = match format {
                PixelFormat::Gray8 => {
                    out[y * width + x] = input[src];
                    continue;
                }
                PixelFormat::Rgba | PixelFormat::Rgbx => input[src],
                PixelFormat::Bgra | PixelFormat::Bgrx => input[src + 2],
            };
            let g = input[src + 1];
            let b = match format {
                PixelFormat::Rgba | PixelFormat::Rgbx => input[src + 2],
                PixelFormat::Bgra | PixelFormat::Bgrx => input[src],
                PixelFormat::Gray8 => unreachable!(),
            };
            out[y * width + x] =
                ((77 * u16::from(r) + 150 * u16::from(g) + 29 * u16::from(b)) >> 8) as u8;
        }
    }
    Ok(out)
}

pub fn ioctl_size(code: &str) -> Result<usize, String> {
    match code.to_ascii_lowercase().as_str() {
        "0x700c" => Ok(40),
        "0x700d" => Ok(4),
        _ => Err("only opaque stock ioctl captures 0x700c and 0x700d are supported".into()),
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct GrayStats {
    pub min: u8,
    pub max: u8,
    pub fnv1a64: u64,
}

pub fn validate_gray_frame(input: &[u8], width: usize, height: usize) -> Result<GrayStats, String> {
    let expected = pixel_count(width, height)?;
    if input.len() != expected {
        return Err(format!(
            "frame has {} bytes; expected exactly {expected}",
            input.len()
        ));
    }
    let mut hash = 0xcbf29ce484222325u64;
    for &byte in input {
        hash = (hash ^ u64::from(byte)).wrapping_mul(0x100000001b3);
    }
    Ok(GrayStats {
        min: *input.iter().min().ok_or("empty frame")?,
        max: *input.iter().max().ok_or("empty frame")?,
        fnv1a64: hash,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generates_patterns_and_checks_mock_frame() {
        assert_eq!(pattern(2, 1, "gray").unwrap(), [0, 255]);
        assert_eq!(pattern(2, 2, "white").unwrap(), [255; 4]);
        let checker = pattern(32, 16, "checker").unwrap();
        assert_eq!(checker[0], 0);
        assert_eq!(checker[16], 255);
        let stats = validate_gray_frame(&[10, 200], 2, 1).unwrap();
        assert_eq!((stats.min, stats.max), (10, 200));
        assert!(validate_gray_frame(&[1], 2, 1).is_err());
    }

    #[test]
    fn converts_explicit_formats_and_stride() {
        let gray = framebuffer_to_gray(
            &[255, 0, 0, 0, 99, 99, 99, 99, 0, 255, 0, 0, 99, 99, 99, 99],
            1,
            2,
            8,
            PixelFormat::Rgba,
        )
        .unwrap();
        assert_eq!(gray, [76, 149]);
        assert_eq!(
            framebuffer_to_gray(&[3, 99], 2, 1, 1, PixelFormat::Gray8),
            Err("stride is smaller than the visible row".into())
        );
    }

    #[test]
    fn only_known_opaque_ioctl_sizes() {
        assert_eq!(ioctl_size("0x700c").unwrap(), 40);
        assert_eq!(ioctl_size("0X700D").unwrap(), 4);
        assert!(ioctl_size("0x700e").is_err());
    }
}
