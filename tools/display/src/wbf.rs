// SPDX-License-Identifier: MIT

//! Offline parser for the observed WBF waveform container.

const HEADER_LEN: usize = 0x30;
const PHASES_PER_FRAME: usize = 1024;
const MAX_MODES: usize = 16;
const MAX_TEMPERATURES: usize = 62;
const MAX_DECODED_PHASES: usize = 64 * 1024 * 1024;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Error {
    Truncated,
    InvalidOffset,
    InvalidLength,
    InvalidHeader,
    DecodedSizeLimit,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Waveform<'a> {
    data: &'a [u8],
    pub frame_rate: u8,
    pub rle_end: u8,
    pub rle_switch: u8,
    pub modes: usize,
    pub temperatures: usize,
    pub mode_table: usize,
    /// Temperature boundaries as stored in the header.
    pub temperature_boundaries: Vec<u8>,
}

impl<'a> Waveform<'a> {
    pub fn parse(data: &'a [u8]) -> Result<Self, Error> {
        if data.len() < HEADER_LEN {
            return Err(Error::Truncated);
        }
        let declared = u32le(data, 4)? as usize;
        if declared != data.len() {
            return Err(Error::InvalidLength);
        }
        let modes = data[0x25] as usize + 1;
        let temperatures = data[0x26] as usize + 1;
        if modes > MAX_MODES || temperatures > MAX_TEMPERATURES {
            return Err(Error::InvalidHeader);
        }
        let mode_table = u24le(data, 0x20)?;
        let boundary_end = HEADER_LEN
            .checked_add(temperatures + 1)
            .ok_or(Error::InvalidOffset)?;
        let temperature_boundaries = data
            .get(HEADER_LEN..boundary_end)
            .ok_or(Error::Truncated)?
            .to_vec();
        if temperature_boundaries.windows(2).any(|w| w[0] > w[1]) {
            return Err(Error::InvalidHeader);
        }
        if data[0x28] == data[0x29] {
            return Err(Error::InvalidHeader);
        }
        checked_table(data, mode_table, modes)?;
        Ok(Self {
            data,
            frame_rate: data[0x17],
            rle_end: data[0x28],
            rle_switch: data[0x29],
            modes,
            temperatures,
            mode_table,
            temperature_boundaries,
        })
    }

    /// Return the temperature bin selected by the stored Celsius boundaries.
    pub fn temperature_index(&self, celsius: i32) -> usize {
        (0..self.temperatures)
            .find(|&i| celsius < self.temperature_boundaries[i + 1] as i32)
            .unwrap_or(self.temperatures - 1)
    }

    /// Decode one mode/temperature stream; each value is one 2-bit phase.
    pub fn decode(&self, mode: usize, temperature: usize) -> Result<Vec<u8>, Error> {
        if mode >= self.modes || temperature >= self.temperatures {
            return Err(Error::InvalidOffset);
        }
        let mode_at = self
            .mode_table
            .checked_add(mode.checked_mul(4).ok_or(Error::InvalidOffset)?)
            .ok_or(Error::InvalidOffset)?;
        let temp_table = pointer(self.data, mode_at)?;
        checked_table(self.data, temp_table, self.temperatures)?;
        let temp_at = temp_table
            .checked_add(temperature.checked_mul(4).ok_or(Error::InvalidOffset)?)
            .ok_or(Error::InvalidOffset)?;
        let mut pos = pointer(self.data, temp_at)?;
        let mut phases = Vec::new();
        let mut rle = true;
        loop {
            let byte = *self.data.get(pos).ok_or(Error::Truncated)?;
            pos = pos.checked_add(1).ok_or(Error::InvalidOffset)?;
            if byte == self.rle_end {
                break;
            }
            if byte == self.rle_switch {
                rle = !rle;
                continue;
            }
            let count = if rle {
                let n = *self.data.get(pos).ok_or(Error::Truncated)? as usize + 1;
                pos = pos.checked_add(1).ok_or(Error::InvalidOffset)?;
                n
            } else {
                1
            };
            let add = count.checked_mul(4).ok_or(Error::DecodedSizeLimit)?;
            let end = phases
                .len()
                .checked_add(add)
                .ok_or(Error::DecodedSizeLimit)?;
            if end > MAX_DECODED_PHASES {
                return Err(Error::DecodedSizeLimit);
            }
            for _ in 0..count {
                for shift in [0, 2, 4, 6] {
                    phases.push((byte >> shift) & 3);
                }
            }
        }
        if phases.is_empty() || phases.len() % PHASES_PER_FRAME != 0 {
            return Err(Error::InvalidLength);
        }
        Ok(phases)
    }
}

fn u32le(data: &[u8], at: usize) -> Result<u32, Error> {
    let b = data
        .get(at..at.checked_add(4).ok_or(Error::InvalidOffset)?)
        .ok_or(Error::Truncated)?;
    Ok(u32::from_le_bytes([b[0], b[1], b[2], b[3]]))
}
fn u24le(data: &[u8], at: usize) -> Result<usize, Error> {
    let b = data
        .get(at..at.checked_add(3).ok_or(Error::InvalidOffset)?)
        .ok_or(Error::Truncated)?;
    Ok(b[0] as usize | (b[1] as usize) << 8 | (b[2] as usize) << 16)
}
fn pointer(data: &[u8], at: usize) -> Result<usize, Error> {
    let p = u24le(data, at)?;
    if p >= data.len() {
        return Err(Error::InvalidOffset);
    }
    Ok(p)
}
fn checked_table(data: &[u8], at: usize, count: usize) -> Result<(), Error> {
    let end = at
        .checked_add(count.checked_mul(4).ok_or(Error::InvalidOffset)?)
        .ok_or(Error::InvalidOffset)?;
    if end > data.len() {
        return Err(Error::InvalidOffset);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn put24(v: &mut [u8], at: usize, n: usize) {
        v[at..at + 3].copy_from_slice(&[(n & 255) as u8, (n >> 8) as u8, (n >> 16) as u8]);
    }
    fn fixture() -> Vec<u8> {
        let mut b = vec![0; 320];
        let len = b.len() as u32;
        b[4..8].copy_from_slice(&len.to_le_bytes());
        b[0x17] = 4;
        b[0x25] = 0;
        b[0x26] = 1;
        b[0x28] = 0xff;
        b[0x29] = 0xfe;
        put24(&mut b, 0x20, 64);
        b[0x30] = 0;
        b[0x31] = 10;
        b[0x32] = 20;
        put24(&mut b, 64, 80);
        put24(&mut b, 80, 100);
        put24(&mut b, 84, 310);
        // 64 packed bytes as a run, switch to literal mode, then 192 literals.
        b[100] = 0;
        b[101] = 63;
        b[102] = 0xfe;
        b[103..295].fill(0x55);
        b[295] = 0xff;
        // Bin one is an intentionally malformed empty frame.
        b[310] = 0xff;
        b
    }

    #[test]
    fn pointer_and_rle_order() {
        let b = fixture();
        let w = Waveform::parse(&b).unwrap();
        let phases = w.decode(0, 0).unwrap();
        assert_eq!(phases.len(), 1024);
        assert_eq!(&phases[..4], &[0, 0, 0, 0]);
        assert_eq!(&phases[256..260], &[1, 1, 1, 1]);
        assert_eq!(w.decode(0, 1), Err(Error::InvalidLength));
    }

    #[test]
    fn decodes_multiple_frames() {
        let mut b = fixture();
        put24(&mut b, 80, 100);
        b[100..105].copy_from_slice(&[0, 255, 1, 255, 255]);
        let w = Waveform::parse(&b).unwrap();
        let phases = w.decode(0, 0).unwrap();
        assert_eq!(phases.len(), 2 * PHASES_PER_FRAME);
        assert_eq!(&phases[..4], &[0, 0, 0, 0]);
        assert_eq!(
            &phases[PHASES_PER_FRAME..PHASES_PER_FRAME + 4],
            &[1, 0, 0, 0]
        );
    }

    #[test]
    fn temperature_boundaries() {
        let b = fixture();
        let w = Waveform::parse(&b).unwrap();
        assert_eq!(w.temperature_index(9), 0);
        assert_eq!(w.temperature_index(19), 1);
        assert_eq!(w.temperature_index(20), 1);
        assert_eq!(w.temperature_index(48), 1);
    }

    #[test]
    fn rejects_bad_lengths_offsets_and_truncation() {
        let mut b = fixture();
        b[4..8].copy_from_slice(&1u32.to_le_bytes());
        assert_eq!(Waveform::parse(&b), Err(Error::InvalidLength));
        let mut b = fixture();
        put24(&mut b, 0x20, 0xfffffe);
        assert_eq!(Waveform::parse(&b), Err(Error::InvalidOffset));
        let mut b = fixture();
        put24(&mut b, 84, 319);
        let w = Waveform::parse(&b).unwrap();
        assert!(w.decode(0, 1).is_err());
        let mut b = fixture();
        b.truncate(101);
        assert!(Waveform::parse(&b).is_err());
        let mut b = fixture();
        b[0x26] = MAX_TEMPERATURES as u8;
        assert_eq!(Waveform::parse(&b), Err(Error::InvalidHeader));
    }
}
