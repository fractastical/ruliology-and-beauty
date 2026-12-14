(* Only for running selftest.wls under Mathics3, the open-source Wolfram Language interpreter.
   Mathics3 10.0.1 does not implement these five built-ins, so they are defined here for the
   arguments the port uses. Mathematica and the Wolfram Engine have them built in: do NOT load
   this file there.

     uv run --python 3.12 --with Mathics3 --with packaging mathics -q \
       -c 'Get["mathics_shim.m"]; Get["selftest.wls"]' < /dev/null          (in ports/wolfram) *)

(* The helper names live in their own context; only the five built-ins are put in System`. *)
Begin["MathicsShim`"];

shimBits[a_Integer, b_Integer] := With[{n = Max[Length[IntegerDigits[a, 2]], Length[IntegerDigits[b, 2]]]},
  {IntegerDigits[a, 2, n], IntegerDigits[b, 2, n]}];

(* Non-negative integers only. *)
(* Mathics evaluates FromDigits recursively and runs out of depth at 64 bits, hence the sum. *)
shimValue[bits_List] := Total[bits 2^Range[Length[bits] - 1, 0, -1]];

System`BitAnd[a_Integer, b_Integer] := With[{d = shimBits[a, b]}, shimValue[d[[1]] d[[2]]]];
System`BitXor[a_Integer, b_Integer] := With[{d = shimBits[a, b]}, shimValue[Mod[d[[1]] + d[[2]], 2]]];
System`BitShiftRight[a_Integer, n_Integer] := Quotient[a, 2^n];

(* A flat list of integers only. *)
System`Unitize[v_List] := Map[If[# == 0, 0, 1] &, v];

(* A matrix padded with zeros only. *)
System`ArrayPad[m_List, {{top_Integer, bottom_Integer}, {left_Integer, right_Integer}}] := With[
  {w = Length[First[m]] + left + right},
  Join[
    ConstantArray[0, {top, w}],
    Map[Join[ConstantArray[0, left], #, ConstantArray[0, right]] &, m],
    ConstantArray[0, {bottom, w}]
  ]];

End[];
