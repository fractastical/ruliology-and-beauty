//! A PNG writer for indexed images, with no dependencies.
//!
//! The pixel data is written in stored (uncompressed) deflate blocks. The files are larger
//! than a compressing encoder would make them, and decode to exactly the same pixels.

fn crc32(bytes: &[u8]) -> u32 {
    let mut crc = 0xffff_ffffu32;
    for b in bytes {
        crc ^= *b as u32;
        for _ in 0..8 {
            crc = if crc & 1 != 0 { (crc >> 1) ^ 0xedb8_8320 } else { crc >> 1 };
        }
    }
    !crc
}

fn adler32(bytes: &[u8]) -> u32 {
    let (mut a, mut b) = (1u32, 0u32);
    for chunk in bytes.chunks(5552) {
        for byte in chunk {
            a += *byte as u32;
            b += a;
        }
        a %= 65521;
        b %= 65521;
    }
    (b << 16) | a
}

fn chunk(out: &mut Vec<u8>, kind: &[u8; 4], data: &[u8]) {
    out.extend_from_slice(&(data.len() as u32).to_be_bytes());
    let start = out.len();
    out.extend_from_slice(kind);
    out.extend_from_slice(data);
    let crc = crc32(&out[start..]);
    out.extend_from_slice(&crc.to_be_bytes());
}

fn zlib_stored(raw: &[u8]) -> Vec<u8> {
    let mut z = vec![0x78, 0x01];
    let mut blocks = raw.chunks(65535).peekable();
    if blocks.peek().is_none() {
        z.extend_from_slice(&[1, 0, 0, 0xff, 0xff]);
    }
    while let Some(block) = blocks.next() {
        z.push(u8::from(blocks.peek().is_none()));
        let len = block.len() as u16;
        z.extend_from_slice(&len.to_le_bytes());
        z.extend_from_slice(&(!len).to_le_bytes());
        z.extend_from_slice(block);
    }
    z.extend_from_slice(&adler32(raw).to_be_bytes());
    z
}

/// Encode `indices` (row-major, one byte per pixel, each below `palette.len()`) as an
/// 8-bit indexed PNG, magnified `scale` times by pixel replication (no resampling).
pub fn encode_indexed(width: usize, height: usize, indices: &[u8], palette: &[[u8; 3]], scale: usize) -> Vec<u8> {
    assert_eq!(indices.len(), width * height);
    assert!(scale >= 1 && !palette.is_empty() && palette.len() <= 256);
    let (w, h) = (width * scale, height * scale);

    let mut raw = Vec::with_capacity((w + 1) * h);
    let mut line = Vec::with_capacity(w);
    for y in 0..height {
        line.clear();
        for x in 0..width {
            let v = indices[y * width + x];
            assert!((v as usize) < palette.len(), "pixel index outside the palette");
            for _ in 0..scale {
                line.push(v);
            }
        }
        for _ in 0..scale {
            raw.push(0); // filter type: none
            raw.extend_from_slice(&line);
        }
    }

    let mut out = vec![0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a];
    let mut ihdr = Vec::with_capacity(13);
    ihdr.extend_from_slice(&(w as u32).to_be_bytes());
    ihdr.extend_from_slice(&(h as u32).to_be_bytes());
    ihdr.extend_from_slice(&[8, 3, 0, 0, 0]); // 8 bits, indexed colour, no interlace
    chunk(&mut out, b"IHDR", &ihdr);
    let plte: Vec<u8> = palette.iter().flatten().copied().collect();
    chunk(&mut out, b"PLTE", &plte);
    chunk(&mut out, b"IDAT", &zlib_stored(&raw));
    chunk(&mut out, b"IEND", &[]);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checksums_match_known_values() {
        assert_eq!(crc32(b"IEND"), 0xae42_6082);
        assert_eq!(adler32(b"Wikipedia"), 0x11e6_0398);
    }

    #[test]
    fn a_small_image_has_the_expected_layout() {
        let png = encode_indexed(2, 1, &[0, 1], &[[255, 255, 255], [0, 0, 0]], 2);
        assert_eq!(&png[..8], &[0x89, b'P', b'N', b'G', 0x0d, 0x0a, 0x1a, 0x0a]);
        // IHDR says 4 x 2.
        assert_eq!(&png[16..24], &[0, 0, 0, 4, 0, 0, 0, 2]);
        assert_eq!(&png[png.len() - 8..png.len() - 4], b"IEND");
    }
}
