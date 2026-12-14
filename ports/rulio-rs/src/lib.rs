//! Rulioorganism engine, ported from `Ruliobiology.lean`.
//!
//! A rulioorganism is a one-dimensional cellular automaton with five colours
//! (0 = void) and radius 1, grown from a single seed cell. A rule is a table
//! over the 125 neighbourhoods `(l, c, r)`, indexed `l * 25 + c * 5 + r`.
//!
//! The symmetric genome has 75 loci: one per reflection orbit
//! `(min(l, r), c, max(l, r))`. Orbit 0 is `(0, 0, 0)` and is held at 0
//! (void stays void), which leaves 74 loci that can mutate.
//!
//! Every function here follows the Lean definition step for step. The
//! reference implementations it is checked against are the Lean file itself
//! and `scripts/rulioorganism_aesthetics_pilot.py`; `ports/crosscheck.py` runs the comparison.

pub mod png;

pub const COLORS: usize = 5;
pub const TRIPLES: usize = 125;
pub const ORBITS: usize = 75;

/// Earth-tone palette of the paper's gallery figure: void, red, green, purple, gold.
pub const PALETTE_EARTH: [[u8; 3]; 5] = [
    [0xff, 0xff, 0xff],
    [0xc8, 0x55, 0x3d],
    [0x4f, 0x8a, 0x6b],
    [0x6c, 0x5b, 0x7b],
    [0xe0, 0xa9, 0x3c],
];

/// Monochrome palette of the human-study plates: void white, states 1..4 dark to light grey.
pub const PALETTE_MONO: [[u8; 3]; 5] = [
    [0xff, 0xff, 0xff],
    [0x1e, 0x1e, 0x1e],
    [0x55, 0x55, 0x55],
    [0x8c, 0x8c, 0x8c],
    [0xbd, 0xbd, 0xbd],
];

/// SplitMix64. Returns `(output, next_state)`, as `Ruliobiology.splitmix` does.
pub fn splitmix64(state: u64) -> (u64, u64) {
    let s = state.wrapping_add(0x9E37_79B9_7F4A_7C15);
    let mut z = s;
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    (z ^ (z >> 31), s)
}

/// Orbit index of the neighbourhood `(l, c, r)`: `Ruliobiology.orbitIndex` on `(min, c, max)`.
pub const fn orbit_of(l: usize, c: usize, r: usize) -> usize {
    let (a, b) = if l <= r { (l, r) } else { (r, l) };
    // Orbits with a smaller `a` come first: 5 * (5 - a') of them for each a' < a.
    let mut before = 0;
    let mut ap = 0;
    while ap < a {
        before += 5 * (5 - ap);
        ap += 1;
    }
    before + c * (5 - a) + (b - a)
}

/// The 125 -> 75 table: `TRIPLE_TO_ORBIT[l * 25 + c * 5 + r]`.
pub const TRIPLE_TO_ORBIT: [u8; TRIPLES] = {
    let mut t = [0u8; TRIPLES];
    let mut i = 0;
    while i < TRIPLES {
        t[i] = orbit_of(i / 25, (i / 5) % 5, i % 5) as u8;
        i += 1;
    }
    t
};

/// Expand a 75-locus symmetric genome to the 125-entry rule table. Void stays void.
pub fn genome_to_lut(genome: &[u8; ORBITS]) -> [u8; TRIPLES] {
    let mut lut = [0u8; TRIPLES];
    for (i, slot) in lut.iter_mut().enumerate() {
        *slot = genome[TRIPLE_TO_ORBIT[i] as usize];
    }
    lut[0] = 0;
    lut
}

/// One row of the organism: its cells, and where its first cell sits relative to the seed.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Stage {
    pub offset: i64,
    pub cells: Vec<u8>,
}

#[derive(Clone, Debug)]
pub struct Development {
    /// The organism died within `cap` steps.
    pub terminated: bool,
    /// Number of stages visited: the lifetime when `terminated`, else `cap + 1`.
    pub n_stages: usize,
    /// Lifetime when it terminates, else 0.
    pub fitness: usize,
    pub max_width: usize,
    /// Neighbourhoods read during development, by triple index.
    pub used_triples: [bool; TRIPLES],
    /// The stages, when asked for.
    pub stages: Vec<Stage>,
}

impl Development {
    /// Reflection orbits read during development, in ascending order.
    pub fn used_orbits(&self) -> Vec<usize> {
        let mut seen = [false; ORBITS];
        for (i, used) in self.used_triples.iter().enumerate() {
            if *used {
                seen[TRIPLE_TO_ORBIT[i] as usize] = true;
            }
        }
        (0..ORBITS).filter(|o| seen[*o]).collect()
    }

    pub fn used_orbit_mask(&self) -> [bool; ORBITS] {
        let mut seen = [false; ORBITS];
        for (i, used) in self.used_triples.iter().enumerate() {
            if *used {
                seen[TRIPLE_TO_ORBIT[i] as usize] = true;
            }
        }
        seen
    }
}

/// `Ruliobiology.develop f cap (seed c)`: grow from one cell of colour `seed_color`.
///
/// Up to `cap + 1` stages are visited. Each step pads the row with void, applies the rule to
/// every width-3 window (the row grows by one cell each side), then trims the void off both
/// ends. The organism terminates when the trimmed row is empty.
pub fn develop(lut: &[u8; TRIPLES], cap: usize, seed_color: u8, record: bool) -> Development {
    let mut cells: Vec<u8> = vec![seed_color];
    let mut next: Vec<u8> = Vec::new();
    let mut offset: i64 = 0;
    let mut used = [false; TRIPLES];
    let mut stages = Vec::new();
    let mut n_stages = 0usize;
    let mut max_width = 0usize;

    for step in 0..=cap {
        if cells.is_empty() {
            break;
        }
        n_stages += 1;
        max_width = max_width.max(cells.len());
        if record {
            stages.push(Stage { offset, cells: clone_cells(&cells) });
        }

        // Windows over [0, 0, cells.., 0, 0]: output j reads cells[j-2], cells[j-1], cells[j].
        let n = cells.len();
        next.clear();
        let at = |i: isize| -> usize {
            if i < 0 || i as usize >= n {
                0
            } else {
                cells[i as usize] as usize
            }
        };
        for j in 0..n + 2 {
            let j = j as isize;
            let idx = at(j - 2) * 25 + at(j - 1) * 5 + at(j);
            used[idx] = true;
            next.push(lut[idx]);
        }
        if step == cap {
            // The last stage is recorded and its windows counted, but it is not stepped.
            break;
        }

        match next.iter().position(|c| *c != 0) {
            None => cells.clear(),
            Some(lead) => {
                let tail = next.iter().rposition(|c| *c != 0).unwrap() + 1;
                offset += lead as i64 - 1;
                cells.clear();
                cells.extend_from_slice(&next[lead..tail]);
            }
        }
    }

    let terminated = n_stages <= cap;
    Development {
        terminated,
        n_stages,
        fitness: if terminated { n_stages } else { 0 },
        max_width,
        used_triples: used,
        stages,
    }
}

fn clone_cells(cells: &[u8]) -> Vec<u8> {
    cells.to_vec()
}

/// A breakthrough: the mutation count at which fitness rose, the new fitness, the genome.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Breakthrough {
    pub step: usize,
    pub fitness: usize,
    pub genome: String,
}

#[derive(Clone, Debug)]
pub struct Lineage {
    pub genome: String,
    pub fitness: usize,
    pub trace: Vec<usize>,
    pub breakthroughs: Vec<Breakthrough>,
}

pub fn digits(values: &[u8]) -> String {
    values.iter().map(|v| (b'0' + v) as char).collect()
}

/// Parse a string of digits 0..4 of the given length.
pub fn parse_digits<const N: usize>(s: &str) -> Result<[u8; N], String> {
    let bytes = s.as_bytes();
    if bytes.len() != N {
        return Err(format!("expected {N} digits, got {}", bytes.len()));
    }
    let mut out = [0u8; N];
    for (i, b) in bytes.iter().enumerate() {
        if !(b'0'..=b'4').contains(b) {
            return Err(format!("character {} is not a digit 0..4", i + 1));
        }
        out[i] = b - b'0';
    }
    Ok(out)
}

/// `Ruliobiology.evolve`: point mutations on the symmetric genome, kept when the mutant
/// terminates and lives at least as long. A mutation at a locus the organism never reads is
/// kept without developing it (it cannot change the organism).
pub fn evolve_symmetric(seed: u64, n_mut: usize, cap: usize) -> Lineage {
    let mut rng = seed;
    let mut g = [0u8; ORBITS];
    let dev = develop(&genome_to_lut(&g), cap, 1, false);
    let mut fit = dev.fitness;
    let mut coding = dev.used_orbit_mask();
    let mut trace = Vec::with_capacity(n_mut);
    let mut breakthroughs = vec![Breakthrough { step: 0, fitness: fit, genome: digits(&g) }];

    for i in 0..n_mut {
        let (r1, s1) = splitmix64(rng);
        let (r2, s2) = splitmix64(s1);
        rng = s2;
        let orbit = 1 + (r1 % 74) as usize;
        let delta = 1 + (r2 % 4) as u8;
        let mut mutant = g;
        mutant[orbit] = (g[orbit] + delta) % 5;
        if coding[orbit] {
            let dev = develop(&genome_to_lut(&mutant), cap, 1, false);
            let mfit = dev.fitness;
            if mfit > 0 && mfit >= fit {
                if mfit > fit {
                    breakthroughs.push(Breakthrough { step: i + 1, fitness: mfit, genome: digits(&mutant) });
                }
                g = mutant;
                fit = mfit;
                coding = dev.used_orbit_mask();
            }
        } else {
            g = mutant;
        }
        trace.push(fit);
    }

    Lineage { genome: digits(&g), fitness: fit, trace, breakthroughs }
}

/// The symmetry-ablated control of the pilot script (`evolve_asymmetric`): 125 independent
/// loci, void held at void, the same ratchet. The generator starts from `seed + 100000`.
/// This has no Lean counterpart; the Python function is its reference.
pub fn evolve_asymmetric(seed: u64, n_mut: usize, cap: usize) -> Lineage {
    let mut rng = seed.wrapping_add(100_000);
    let mut lut = [0u8; TRIPLES];
    let dev = develop(&lut, cap, 1, false);
    let mut fit = dev.fitness;
    let mut coding = dev.used_triples;
    let mut trace = Vec::with_capacity(n_mut);
    let mut breakthroughs = vec![Breakthrough { step: 0, fitness: fit, genome: digits(&lut) }];

    for i in 0..n_mut {
        let (r1, s1) = splitmix64(rng);
        let (r2, s2) = splitmix64(s1);
        rng = s2;
        let locus = 1 + (r1 % 124) as usize;
        let delta = 1 + (r2 % 4) as u8;
        let mut mutant = lut;
        mutant[locus] = (lut[locus] + delta) % 5;
        if coding[locus] {
            let dev = develop(&mutant, cap, 1, false);
            let mfit = dev.fitness;
            if mfit > 0 && mfit >= fit {
                if mfit > fit {
                    breakthroughs.push(Breakthrough { step: i + 1, fitness: mfit, genome: digits(&mutant) });
                }
                lut = mutant;
                fit = mfit;
                coding = dev.used_triples;
            }
        } else {
            lut = mutant;
        }
        trace.push(fit);
    }

    Lineage { genome: digits(&lut), fitness: fit, trace, breakthroughs }
}

/// The space-time picture: one row per stage, columns aligned on the seed, void elsewhere.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Grid {
    pub width: usize,
    pub height: usize,
    /// Row-major colour indices 0..4.
    pub cells: Vec<u8>,
}

impl Grid {
    pub fn from_stages(stages: &[Stage]) -> Grid {
        if stages.is_empty() {
            return Grid { width: 0, height: 0, cells: Vec::new() };
        }
        let lo = stages.iter().map(|s| s.offset).min().unwrap();
        let hi = stages.iter().map(|s| s.offset + s.cells.len() as i64).max().unwrap();
        let width = (hi - lo) as usize;
        let mut cells = vec![0u8; width * stages.len()];
        for (t, stage) in stages.iter().enumerate() {
            let a = (stage.offset - lo) as usize;
            cells[t * width + a..t * width + a + stage.cells.len()].copy_from_slice(&stage.cells);
        }
        Grid { width, height: stages.len(), cells }
    }

    pub fn row(&self, y: usize) -> &[u8] {
        &self.cells[y * self.width..(y + 1) * self.width]
    }

    /// The study's crop: the top `win` rows and the central `win` columns.
    pub fn crop(&self, win: usize) -> Grid {
        let height = self.height.min(win);
        let (c0, width) = if self.width > win { ((self.width - win) / 2, win) } else { (0, self.width) };
        let mut cells = Vec::with_capacity(width * height);
        for y in 0..height {
            cells.extend_from_slice(&self.row(y)[c0..c0 + width]);
        }
        Grid { width, height, cells }
    }

    pub fn live_cells(&self) -> usize {
        self.cells.iter().filter(|c| **c != 0).count()
    }

    /// The study plate: the grid at one pixel per cell, centred on a void `canvas`-square.
    /// Returns colour indices, row-major, `canvas * canvas` of them.
    pub fn plate(&self, canvas: usize) -> Vec<u8> {
        assert!(self.width <= canvas && self.height <= canvas, "grid larger than the canvas; crop first");
        let x0 = (canvas - self.width) / 2;
        let y0 = (canvas - self.height) / 2;
        let mut out = vec![0u8; canvas * canvas];
        for y in 0..self.height {
            let at = (y0 + y) * canvas + x0;
            out[at..at + self.width].copy_from_slice(self.row(y));
        }
        out
    }
}

/// FNV-1a over the bytes, for comparing grids across implementations without a hash library.
pub fn fnv1a64(bytes: &[u8]) -> u64 {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    for b in bytes {
        h ^= *b as u64;
        h = h.wrapping_mul(0x0000_0100_0000_01b3);
    }
    h
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn orbit_table_has_75_orbits_and_is_reflection_symmetric() {
        let mut seen = [false; ORBITS];
        for l in 0..5 {
            for c in 0..5 {
                for r in 0..5 {
                    let o = TRIPLE_TO_ORBIT[l * 25 + c * 5 + r];
                    assert_eq!(o, TRIPLE_TO_ORBIT[r * 25 + c * 5 + l]);
                    seen[o as usize] = true;
                }
            }
        }
        assert!(seen.iter().all(|s| *s));
        assert_eq!(TRIPLE_TO_ORBIT[0], 0);
        assert_eq!(*TRIPLE_TO_ORBIT.iter().max().unwrap(), 74);
    }

    #[test]
    fn splitmix64_matches_the_published_stream() {
        // First outputs of SplitMix64 seeded with 0 (Vigna's reference implementation).
        let (a, s) = splitmix64(0);
        let (b, s) = splitmix64(s);
        let (c, _) = splitmix64(s);
        assert_eq!(a, 0xE220_A839_7B1D_CDAF);
        assert_eq!(b, 0x6E78_9E6A_A1B9_65F4);
        assert_eq!(c, 0x06C4_5D18_8009_454F);
    }

    #[test]
    fn the_null_rule_lives_one_step() {
        let dev = develop(&genome_to_lut(&[0; ORBITS]), 10, 1, true);
        assert!(dev.terminated);
        assert_eq!(dev.fitness, 1);
        assert_eq!(dev.max_width, 1);
        assert_eq!(dev.used_orbits(), vec![1, 5]);
        assert_eq!(dev.stages, vec![Stage { offset: 0, cells: vec![1] }]);
    }

    /// `lean --run Ruliobiology.lean evolve 3 60 80`, recorded 2026-12-10.
    #[test]
    fn evolve_seed_3_matches_lean() {
        let lin = evolve_symmetric(3, 60, 80);
        assert_eq!(lin.genome, "020200000104030000000034231400103004010102033003200004000000003314131000040");
        assert_eq!(lin.fitness, 2);
        assert_eq!(lin.trace[..38], [1; 38]);
        assert_eq!(lin.trace[38..], [2; 22]);
        assert_eq!(lin.breakthroughs.len(), 2);
        assert_eq!(lin.breakthroughs[1].step, 39);
        assert_eq!(
            lin.breakthroughs[1].genome,
            "020000040100000000000004231200420004030340033000200004000100002310121000000"
        );
    }

    #[test]
    fn crop_takes_the_top_rows_and_central_columns() {
        let g = Grid { width: 5, height: 3, cells: (0..15).map(|v| (v % 5) as u8).collect() };
        let c = g.crop(2);
        assert_eq!((c.width, c.height), (2, 2));
        assert_eq!(c.cells, vec![1, 2, 1, 2]);
    }
}
