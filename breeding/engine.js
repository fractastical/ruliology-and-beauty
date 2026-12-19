// Rulioorganism engine for the breeding app: the same model as scripts/rulioorganism_reanalysis.py (grid_of).
// A rule is 125 colours, one per neighbourhood (l, c, r) at index l*25 + c*5 + r; entry 0 (all blank) stays 0.
// Growth starts from one cell of colour 1. Each row is the rule applied to the previous row padded with two blank
// cells on each side, trimmed to its first and last coloured cell. The organism dies when a row is all blank;
// it is "finite" if that happens within `cap` rows.
(function (root) {
  "use strict";
  function develop(lut, cap) {
    let cells = new Uint8Array([1]), off = 0;
    const rows = [];
    for (let t = 0; t <= cap; t++) {
      rows.push([off, cells]);
      if (t === cap) break;
      const n = cells.length, p = new Uint8Array(n + 4);
      p.set(cells, 2);
      const nx = new Uint8Array(n + 2);
      let first = -1, last = -1;
      for (let i = 0; i < n + 2; i++) {
        const v = lut[p[i] * 25 + p[i + 1] * 5 + p[i + 2]];
        nx[i] = v;
        if (v) { if (first < 0) first = i; last = i; }
      }
      if (first < 0) return finish(rows, true);
      off += first - 1;
      cells = nx.slice(first, last + 1);
    }
    return finish(rows, false);
  }
  function finish(rows, died) {
    let lo = Infinity, hi = -Infinity;
    for (const [o, c] of rows) { lo = Math.min(lo, o); hi = Math.max(hi, o + c.length); }
    return { rows, lo, width: hi - lo, lifetime: rows.length, finite: died };
  }
  // mulberry32: small seeded generator, so every session can be replayed from its seed
  function rng(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0; let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function key(lut) { return Array.from(lut).join(""); }
  const api = { develop, rng, key };
  if (typeof module !== "undefined") module.exports = api; else root.Rulio = api;
})(typeof window !== "undefined" ? window : globalThis);
