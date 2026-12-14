#!/usr/bin/env wolframscript
(* Self-test of the Wolfram Language port. No rendering: this checks the engine only.

     wolframscript -file ports/wolfram/selftest.wls            (quick set)
     wolframscript -file ports/wolfram/selftest.wls full       (adds the L = 1494 champion)

   Every expected value below was produced by the Rust port (ports/rulio-rs), which is itself
   checked against Ruliobiology.lean and the Python engine by ports/crosscheck.py. *)

here = If[StringQ[$InputFileName] && StringLength[$InputFileName] > 0, DirectoryName[$InputFileName], Directory[]];
Get[FileNameJoin[{here, "Rulioorganism.wl"}]];

full = MemberQ[If[ListQ[$ScriptCommandLine], $ScriptCommandLine, {}], "full"];
failures = 0;
check[name_String, got_, want_] := If[got === want,
  Print["ok    ", name],
  failures++; Print["FAIL  ", name, "\n      got  ", got, "\n      want ", want]];

(* SplitMix64 from state 0: the first three outputs of the reference implementation. *)
{a, s} = RulioSplitMix64[0]; {b, s} = RulioSplitMix64[s]; {c, s} = RulioSplitMix64[s];
check["splitmix64 stream", {a, b, c}, {16^^E220A8397B1DCDAF, 16^^6E789E6AA1B965F4, 16^^06C45D188009454F}];

orbits = Flatten[Table[RulioOrbitIndex[l, c2, r], {l, 0, 4}, {c2, 0, 4}, {r, 0, 4}]];
check["75 orbits, 0..74", {Length[Union[orbits]], Min[orbits], Max[orbits]}, {75, 0, 74}];
check["orbit table is reflection symmetric",
  And @@ Flatten[Table[RulioOrbitIndex[l, c2, r] == RulioOrbitIndex[r, c2, l], {l, 0, 4}, {c2, 0, 4}, {r, 0, 4}]], True];

null = RulioDevelop[RulioGenomeToLUT[ConstantArray[0, 75]], 10];
check["null rule lives one step",
  {null["Terminated"], null["Fitness"], null["MaxWidth"], null["UsedOrbits"], null["StageList"]},
  {True, 1, 1, {1, 5}, {{0, {1}}}}];

(* lean --run Ruliobiology.lean evolve 3 60 80 *)
e60 = RulioEvolve[3, 60, 80];
check["evolve 3 60 80: genome", e60["Genome"],
  "020200000104030000000034231400103004010102033003200004000000003314131000040"];
check["evolve 3 60 80: fitness and breakthroughs", {e60["Fitness"], e60["Breakthroughs"][[All, {1, 2}]]}, {2, {{0, 1}, {39, 2}}}];

(* The organism seed 3 reaches after 300 mutations at cap 400: lifetime 271, width 73. *)
g271 = "020202020104134410240133031311142104210242024211202304002040133130442040022";
d271 = RulioDevelop[RulioGenomeToLUT[RulioParseDigits[g271]], 400];
grid271 = RulioGrid[d271["StageList"]];
check["develop L=271: lifetime, width, grid size, live cells",
  {d271["Terminated"], d271["Fitness"], d271["MaxWidth"], Dimensions[grid271], Total[Unitize[Flatten[grid271]]]},
  {True, 271, 73, {271, 73}, 6932}];
check["develop L=271: grid hash", RulioFNV1a64[grid271], "5ee462132e448553"];
check["plate of L=271 is 512 x 512 with the same live cells",
  With[{p = RulioPlate[RulioCrop[grid271, 480], 512]}, {Dimensions[p], Total[Unitize[Flatten[p]]]}], {{512, 512}, 6932}];

(* The asymmetric control, short run. *)
a300 = RulioEvolveAsymmetric[3, 300, 400];
check["evolve-asym 3 300 400", {a300["Genome"], a300["Fitness"]},
  {"00204012000323200410303313320134204114302043424424420233322100240131044101104010334301302144204411422043003320034322220234042", 2}];

If[full,
  (* The lineage that reaches L = 271, from scratch. *)
  e300 = RulioEvolve[3, 300, 400];
  check["evolve 3 300 400", {e300["Genome"], e300["Fitness"], e300["Breakthroughs"][[All, {1, 2}]]},
    {g271, 271, {{0, 1}, {39, 2}, {74, 4}, {77, 9}, {104, 14}, {125, 18}, {132, 21}, {140, 75}, {147, 216}, {182, 261}, {257, 271}}}];
  (* The paper's champion: seed 3, 2000 mutations, cap 1500. *)
  champ = "020202020104134410240133431311142104210242031201222304032040120130242040022";
  dc = RulioDevelop[RulioGenomeToLUT[RulioParseDigits[champ]], 1500];
  gc = RulioGrid[dc["StageList"]];
  check["champion: lifetime, width, live cells", {dc["Fitness"], dc["MaxWidth"], Dimensions[gc], Total[Unitize[Flatten[gc]]]},
    {1494, 267, {1494, 267}, 71921}];
  check["champion: grid hash", RulioFNV1a64[gc], "df8c19de263c4e7f"];
  check["champion: plate hash (top 480 rows)", RulioFNV1a64[RulioCrop[gc, 480]], "f43dd3ebad619c33"];
];

Print[If[failures == 0, "ALL CHECKS PASSED", ToString[failures] <> " CHECK(S) FAILED"], If[full, "  (full set)", "  (quick set)"]];
Exit[If[failures == 0, 0, 1]];
