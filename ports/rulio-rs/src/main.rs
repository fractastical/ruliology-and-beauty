//! Command line for the Rust rulioorganism port.
//!
//! `evolve` and `develop` print the same JSON, byte for byte, as
//! `lean --run Ruliobiology.lean evolve|develop`, so the two can be compared with `diff`.

use rulio::{
    develop, evolve_asymmetric, evolve_symmetric, genome_to_lut, parse_digits, png, Grid, Lineage, PALETTE_EARTH,
    PALETTE_MONO, TRIPLES,
};
use std::process::ExitCode;

const USAGE: &str = "usage:
  rulio evolve <seed> <nMut> <cap>            symmetric lineage, Lean's JSON
  rulio evolve-asym <seed> <nMut> <cap>       symmetry-ablated lineage (125 loci)
  rulio develop <genome75> <cap>              development, Lean's JSON
  rulio plate <genome75|lut125> <cap> <out.png> [--palette mono|earth] [--win 480] [--canvas 512] [--scale 1]
                                              the study plate: cropped, 1 cell = 1 px, centred
  rulio grid <genome75|lut125> <cap> <out.png> [--palette mono|earth] [--scale 1]
                                              the whole space-time picture, uncropped";

fn list(values: impl Iterator<Item = usize>) -> String {
    // Lean prints a list of naturals as "[1, 2, 3]".
    let parts: Vec<String> = values.map(|v| v.to_string()).collect();
    format!("[{}]", parts.join(", "))
}

fn breakthroughs_json(lin: &Lineage) -> String {
    let parts: Vec<String> = lin
        .breakthroughs
        .iter()
        .map(|b| format!("{{\"step\":{},\"fitness\":{},\"genome\":\"{}\"}}", b.step, b.fitness, b.genome))
        .collect();
    format!("[{}]", parts.join(","))
}

/// A rule given either as a 75-locus symmetric genome or as a 125-entry table.
fn parse_rule(s: &str) -> Result<[u8; TRIPLES], String> {
    match s.len() {
        75 => Ok(genome_to_lut(&parse_digits::<75>(s)?)),
        125 => {
            let lut = parse_digits::<125>(s)?;
            if lut[0] != 0 {
                return Err("a 125-entry table must map (0,0,0) to 0".into());
            }
            Ok(lut)
        }
        n => Err(format!("a rule is 75 or 125 digits, got {n}")),
    }
}

fn num<T: std::str::FromStr>(s: &str, what: &str) -> Result<T, String> {
    s.parse().map_err(|_| format!("{what}: '{s}' is not a number"))
}

struct Options {
    palette: &'static [[u8; 3]; 5],
    palette_name: &'static str,
    win: usize,
    canvas: usize,
    scale: usize,
}

fn options(args: &[String]) -> Result<Options, String> {
    let mut o = Options { palette: &PALETTE_MONO, palette_name: "mono", win: 480, canvas: 512, scale: 1 };
    let mut it = args.iter();
    while let Some(flag) = it.next() {
        let value = it.next().ok_or_else(|| format!("{flag} needs a value"))?;
        match flag.as_str() {
            "--palette" => match value.as_str() {
                "mono" => (o.palette, o.palette_name) = (&PALETTE_MONO, "mono"),
                "earth" => (o.palette, o.palette_name) = (&PALETTE_EARTH, "earth"),
                other => return Err(format!("unknown palette '{other}'")),
            },
            "--win" => o.win = num(value, "--win")?,
            "--canvas" => o.canvas = num(value, "--canvas")?,
            "--scale" => o.scale = num(value, "--scale")?,
            other => return Err(format!("unknown option '{other}'")),
        }
    }
    if o.scale == 0 || o.win == 0 || o.win > o.canvas {
        return Err("need scale >= 1 and 1 <= win <= canvas".into());
    }
    Ok(o)
}

fn run(args: &[String]) -> Result<(), String> {
    let strs: Vec<&str> = args.iter().map(String::as_str).collect();
    match strs.as_slice() {
        ["evolve", seed, n, cap] => {
            let lin = evolve_symmetric(num(seed, "seed")?, num(n, "nMut")?, num(cap, "cap")?);
            println!(
                "{{\"genome\":\"{}\",\"fitness\":{},\"trace\":{},\"breakthroughs\":{}}}",
                lin.genome,
                lin.fitness,
                list(lin.trace.iter().copied()),
                breakthroughs_json(&lin)
            );
        }
        ["evolve-asym", seed, n, cap] => {
            let seed: u64 = num(seed, "seed")?;
            let lin = evolve_asymmetric(seed, num(n, "nMut")?, num(cap, "cap")?);
            println!(
                "{{\"seed\":{},\"lut\":\"{}\",\"fitness\":{},\"breakthroughs\":{}}}",
                seed,
                lin.genome,
                lin.fitness,
                breakthroughs_json(&lin)
            );
        }
        ["develop", genome, cap] => {
            let g = parse_digits::<75>(genome)?;
            let cap: usize = num(cap, "cap")?;
            let dev = develop(&genome_to_lut(&g), cap, 1, true);
            let stages: Vec<String> = dev
                .stages
                .iter()
                .map(|s| format!("{{\"offset\":{},\"cells\":\"{}\"}}", s.offset, rulio::digits(&s.cells)))
                .collect();
            // Lean lists the orbits in the order development first reads them; that order is
            // not part of the result, so this prints them ascending. Compare them as sets.
            println!(
                "{{\"genome\":\"{}\",\"cap\":{},\"terminated\":{},\"lifetime\":{},\"fitness\":{},\"max_width\":{},\"used_orbits\":{},\"stages\":[{}]}}",
                genome,
                cap,
                dev.terminated,
                if dev.terminated { dev.n_stages.to_string() } else { "null".into() },
                dev.fitness,
                dev.max_width,
                list(dev.used_orbits().into_iter()),
                stages.join(",")
            );
        }
        [cmd @ ("plate" | "grid"), rule, cap, out, rest @ ..] => {
            let lut = parse_rule(rule)?;
            let cap: usize = num(cap, "cap")?;
            let rest: Vec<String> = rest.iter().map(|s| s.to_string()).collect();
            let o = options(&rest)?;
            let dev = develop(&lut, cap, 1, true);
            let full = Grid::from_stages(&dev.stages);
            let (shown, width, height, pixels) = if *cmd == "plate" {
                let shown = full.crop(o.win);
                let pixels = shown.plate(o.canvas);
                (shown, o.canvas, o.canvas, pixels)
            } else {
                (full.clone(), full.width, full.height, full.cells.clone())
            };
            let bytes = png::encode_indexed(width, height, &pixels, o.palette, o.scale);
            std::fs::write(out, &bytes).map_err(|e| format!("{out}: {e}"))?;
            println!(
                "{{\"out\":\"{}\",\"palette\":\"{}\",\"terminated\":{},\"stages\":{},\"max_width\":{},\"grid_rows\":{},\"grid_cols\":{},\"rows_shown\":{},\"cols_shown\":{},\"live_cells\":{},\"image_px\":[{}, {}],\"grid_fnv1a64\":\"{:016x}\",\"shown_fnv1a64\":\"{:016x}\"}}",
                out,
                o.palette_name,
                dev.terminated,
                dev.n_stages,
                dev.max_width,
                full.height,
                full.width,
                shown.height,
                shown.width,
                shown.live_cells(),
                width * o.scale,
                height * o.scale,
                rulio::fnv1a64(&full.cells),
                rulio::fnv1a64(&shown.cells)
            );
        }
        _ => return Err(USAGE.into()),
    }
    Ok(())
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match run(&args) {
        Ok(()) => ExitCode::SUCCESS,
        Err(message) => {
            eprintln!("{message}");
            ExitCode::from(2)
        }
    }
}
