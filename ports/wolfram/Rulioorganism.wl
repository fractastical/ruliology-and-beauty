(* ::Package:: *)

(* Rulioorganism engine in Wolfram Language, ported from Ruliobiology.lean.

   A rulioorganism is a 1D cellular automaton with five colours (0 = void) and radius 1,
   grown from a single seed cell. A rule is a table over the 125 neighbourhoods (l, c, r),
   stored as a list whose entry 1 + 25 l + 5 c + r is the new colour.

   The symmetric genome has 75 loci, one per reflection orbit (Min[l, r], c, Max[l, r]).
   Orbit 0 is (0, 0, 0) and is held at 0, which leaves 74 loci that can mutate.

   Orbit numbers, offsets and colours are 0-based, as in the Lean file. Only list positions
   are 1-based.

   Load with   Get["Rulioorganism.wl"].   selftest.wls checks the engine against the Rust port. *)

BeginPackage["Rulioorganism`"];

RulioSplitMix64::usage = "RulioSplitMix64[s] gives {output, nextState} of SplitMix64.";
RulioOrbitIndex::usage = "RulioOrbitIndex[l, c, r] gives the 0-based reflection orbit (0..74) of a neighbourhood.";
RulioGenomeToLUT::usage = "RulioGenomeToLUT[g] expands a 75-locus genome to the 125-entry rule table.";
RulioParseDigits::usage = "RulioParseDigits[\"0120...\"] gives the list of digits.";
RulioDigits::usage = "RulioDigits[list] gives the digit string.";
RulioDevelop::usage = "RulioDevelop[lut, cap] grows the organism from one cell of colour 1 for at most cap steps. \
Gives an association with Terminated, Stages, Fitness, MaxWidth, UsedTriples, UsedOrbits and StageList ({offset, cells} pairs).";
RulioEvolve::usage = "RulioEvolve[seed, nMut, cap] runs the symmetric lineage of Ruliobiology.evolve.";
RulioEvolveAsymmetric::usage = "RulioEvolveAsymmetric[seed, nMut, cap] runs the symmetry-ablated control (125 loci).";
RulioGrid::usage = "RulioGrid[stageList] gives the space-time matrix: one row per stage, aligned on the seed.";
RulioCrop::usage = "RulioCrop[grid, win] keeps the top win rows and the central win columns (the study's crop).";
RulioPlate::usage = "RulioPlate[grid, canvas] centres a cropped grid on a void canvas x canvas matrix.";
RulioFNV1a64::usage = "RulioFNV1a64[matrix] gives the FNV-1a 64-bit hash of the cells in row-major order, as hex. \
It matches grid_fnv1a64 printed by the Rust port.";
RulioImage::usage = "RulioImage[matrix, palette] gives an Image with exactly one pixel per cell and the palette's bytes.";
RulioArrayPlot::usage = "RulioArrayPlot[matrix, palette] gives the ArrayPlot of the matrix, one pixel per cell, no frame.";
RulioPaletteEarth::usage = "Earth-tone palette of the gallery figure, as {r, g, b} bytes for colours 0..4.";
RulioPaletteMono::usage = "Monochrome palette of the human-study plates, as {r, g, b} bytes for colours 0..4.";

Begin["`Private`"];

mask64 = 2^64 - 1;

RulioSplitMix64[s_Integer] := Module[{t, z},
  t = BitAnd[s + 16^^9E3779B97F4A7C15, mask64];
  z = t;
  z = BitAnd[BitXor[z, BitShiftRight[z, 30]] * 16^^BF58476D1CE4E5B9, mask64];
  z = BitAnd[BitXor[z, BitShiftRight[z, 27]] * 16^^94D049BB133111EB, mask64];
  {BitXor[z, BitShiftRight[z, 31]], t}
];

RulioOrbitIndex[l_Integer, c_Integer, r_Integer] := Module[{a = Min[l, r], b = Max[l, r]},
  Sum[5 (5 - ap), {ap, 0, a - 1}] + c (5 - a) + (b - a)
];

(* tripleToOrbit[[1 + 25 l + 5 c + r]] is the 0-based orbit of (l, c, r). *)
tripleToOrbit = Flatten[Table[RulioOrbitIndex[l, c, r], {l, 0, 4}, {c, 0, 4}, {r, 0, 4}]];

RulioGenomeToLUT[g_List] /; Length[g] == 75 := ReplacePart[g[[tripleToOrbit + 1]], 1 -> 0];

RulioParseDigits[s_String] := ToCharacterCode[s] - 48;
RulioDigits[v_List] := FromCharacterCode[v + 48];

RulioPaletteEarth = {{255, 255, 255}, {200, 85, 61}, {79, 138, 107}, {108, 91, 123}, {224, 169, 60}};
RulioPaletteMono = {{255, 255, 255}, {30, 30, 30}, {85, 85, 85}, {140, 140, 140}, {189, 189, 189}};

(* Positions of the non-void cells of a row. *)
live[row_List] := Flatten[Position[Unitize[row], 1]];

(* Ruliobiology.develop f cap (seed 1).

   Up to cap + 1 stages are visited. Each step pads the row with void, applies the rule to
   every width-3 window (the row grows by one cell each side), then trims the void off both
   ends. The organism terminates when the trimmed row is empty. The last stage is recorded
   and its windows counted, but it is not stepped. *)
Options[RulioDevelop] = {"SeedColor" -> 1, "RecordStages" -> True};

RulioDevelop[lut_List, cap_Integer, OptionsPattern[]] /; Length[lut] == 125 := Module[
  {cells, offset = 0, usedIdx = {}, stages = {}, nStages = 0, maxWidth = 0, step = 0, record, padded, idx, next,
   nz, sown, terminated, usedOrbits},
  cells = {OptionValue["SeedColor"]};
  record = TrueQ[OptionValue["RecordStages"]];
  sown = Reap[
    While[step <= cap && cells =!= {},
      nStages++;
      maxWidth = Max[maxWidth, Length[cells]];
      If[record, Sow[{offset, cells}]];
      padded = Join[{0, 0}, cells, {0, 0}];
      idx = 25 Drop[padded, -2] + 5 padded[[2 ;; -2]] + Drop[padded, 2] + 1;
      usedIdx = Union[usedIdx, idx];
      If[step == cap, Break[]];
      next = lut[[idx]];
      nz = live[next];
      If[nz === {},
        cells = {},
        offset += First[nz] - 2;
        cells = next[[First[nz] ;; Last[nz]]]
      ];
      step++
    ]
  ][[2]];
  stages = If[sown === {}, {}, First[sown]];
  terminated = nStages <= cap;
  usedOrbits = Union[tripleToOrbit[[usedIdx]]];
  <|
    "Terminated" -> terminated,
    "Stages" -> nStages,
    "Fitness" -> If[terminated, nStages, 0],
    "MaxWidth" -> maxWidth,
    (* 0/1 masks over the 125 neighbourhoods and the 75 orbits, then the orbits by number. *)
    "UsedTriples" -> Table[Boole[MemberQ[usedIdx, k]], {k, 125}],
    "UsedOrbitMask" -> Table[Boole[MemberQ[usedOrbits, k]], {k, 0, 74}],
    "UsedOrbits" -> usedOrbits,
    "StageList" -> stages
  |>
];

(* The mutation ratchet shared by the symmetric and the asymmetric lineage: loci 1..n (0-based)
   of a list of n + 1 loci, with `toLUT` turning the loci into a rule table and `maskKey`
   naming which of the organism's read sets says a locus is used. *)
lineage[rng0_Integer, nLoci_Integer, nMut_Integer, cap_Integer, toLUT_, maskKey_String] := Module[
  {rng = BitAnd[rng0, mask64], g, dev, fit, coding, trace, breaks, r1, s1, r2, s2, locus, delta, mutant, mfit},
  g = ConstantArray[0, nLoci + 1];
  dev = RulioDevelop[toLUT[g], cap, "RecordStages" -> False];
  fit = dev["Fitness"];
  coding = dev[maskKey];
  trace = ConstantArray[0, nMut];
  breaks = {{0, fit, RulioDigits[g]}};
  Do[
    {r1, s1} = RulioSplitMix64[rng];
    {r2, s2} = RulioSplitMix64[s1];
    rng = s2;
    locus = 1 + Mod[r1, nLoci];
    delta = 1 + Mod[r2, 4];
    mutant = ReplacePart[g, locus + 1 -> Mod[g[[locus + 1]] + delta, 5]];
    If[coding[[locus + 1]] == 1,
      (* A locus the organism reads: keep the mutant when it terminates and lives at least as long. *)
      dev = RulioDevelop[toLUT[mutant], cap, "RecordStages" -> False];
      mfit = dev["Fitness"];
      If[mfit > 0 && mfit >= fit,
        If[mfit > fit, AppendTo[breaks, {i, mfit, RulioDigits[mutant]}]];
        g = mutant;
        fit = mfit;
        coding = dev[maskKey]
      ],
      (* A locus it never reads: neutral, kept without developing. *)
      g = mutant
    ];
    trace[[i]] = fit,
    {i, nMut}
  ];
  <|"Genome" -> RulioDigits[g], "Fitness" -> fit, "Trace" -> trace, "Breakthroughs" -> breaks|>
];

RulioEvolve[seed_Integer, nMut_Integer, cap_Integer] :=
  lineage[seed, 74, nMut, cap, RulioGenomeToLUT, "UsedOrbitMask"];

(* The pilot script's control: 125 independent loci, generator started from seed + 100000. *)
RulioEvolveAsymmetric[seed_Integer, nMut_Integer, cap_Integer] :=
  lineage[seed + 100000, 124, nMut, cap, Identity, "UsedTriples"];

RulioGrid[{}] := {};
RulioGrid[stages_List] := Module[{lo, hi},
  lo = Min[stages[[All, 1]]];
  hi = Max[Map[#[[1]] + Length[#[[2]]] &, stages]];
  Map[Join[ConstantArray[0, #[[1]] - lo], #[[2]], ConstantArray[0, hi - #[[1]] - Length[#[[2]]]]] &, stages]
];

RulioCrop[grid_List, win_Integer] := Module[{g = Take[grid, Min[win, Length[grid]]], w, c0},
  w = Length[First[g]];
  If[w > win,
    c0 = Quotient[w - win, 2];
    g[[All, c0 + 1 ;; c0 + win]],
    g
  ]
];

RulioPlate[grid_List, canvas_Integer] := Module[{h = Length[grid], w = Length[First[grid]], x0, y0},
  x0 = Quotient[canvas - w, 2];
  y0 = Quotient[canvas - h, 2];
  ArrayPad[grid, {{y0, canvas - h - y0}, {x0, canvas - w - x0}}]
];

(* FNV-1a, 64 bit, over a flat list of bytes, as a 16-digit hex string. The Rust port prints
   the same hash of the same row-major cells, so two grids can be compared without files. *)
RulioFNV1a64[bytes_List] := IntegerString[
  Fold[BitAnd[BitXor[#1, #2] * 1099511628211, mask64] &, 14695981039346656037, Flatten[bytes]], 16, 16];

(* Exact route: one pixel per cell, the palette's own bytes, nothing resampled. *)
RulioImage[matrix_List, palette_List] :=
  Image[Map[palette[[# + 1]] &, matrix], "Byte", ColorSpace -> "RGB"];

(* Graphics route: what ArrayPlot draws when asked for one pixel per cell and no frame.
   Whether the rasterised result equals RulioImage pixel for pixel depends on the front end
   and has not been measured: neither function has been run in Mathematica yet. *)
RulioArrayPlot[matrix_List, palette_List] :=
  ArrayPlot[matrix,
    ColorRules -> Table[k -> (RGBColor @@ (palette[[k + 1]]/255)), {k, 0, 4}],
    PixelConstrained -> 1, Frame -> False, PlotRangePadding -> None, ImagePadding -> None];

End[];
EndPackage[];
