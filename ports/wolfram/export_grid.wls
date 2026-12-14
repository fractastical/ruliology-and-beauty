(* Print the space-time grid of one genome as "GRID:row,row,..." (digits 0-4). Used by ports/engines_side_by_side.py.
   Under Mathics3: Get["mathics_shim.m"]; genome = "..."; cap = 400; Get["export_grid.wls"]  (in ports/wolfram) *)
here = If[StringQ[$InputFileName] && StringLength[$InputFileName] > 0, DirectoryName[$InputFileName], Directory[]];
Get[FileNameJoin[{here, "Rulioorganism.wl"}]];
grid = RulioGrid[RulioDevelop[RulioGenomeToLUT[RulioParseDigits[genome]], cap]["StageList"]];
Print["GRID:" <> StringRiffle[Map[StringJoin[Map[ToString, #]] &, grid], ","]];
