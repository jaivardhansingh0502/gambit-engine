(function (globalScope) {
  "use strict";

  const ALIGN = { 1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34] };
  const SPEC = [
    [1, 1, 19, 7],
    [2, 1, 34, 10],
    [3, 1, 55, 15],
    [4, 1, 80, 20],
    [5, 1, 108, 26],
    [6, 2, 68, 18],
  ];

  const GF_EXP = new Uint8Array(512);
  const GF_LOG = new Uint8Array(256);
  let x = 1;
  GF_EXP[0] = 1;
  for (let i = 1; i < 255; i++) {
    x <<= 1;
    if (x & 0x100) x ^= 0x11d;
    GF_EXP[i] = x;
    GF_LOG[x] = i;
  }
  for (let i = 255; i < 512; i++) GF_EXP[i] = GF_EXP[i - 255];

  function gfMul(a, b) {
    return a === 0 || b === 0 ? 0 : GF_EXP[GF_LOG[a] + GF_LOG[b]];
  }

  function rsGenerator(deg) {
    let poly = [1];
    for (let i = 0; i < deg; i++) {
      const next = new Array(poly.length + 1).fill(0);
      const factor = GF_EXP[i];
      for (let j = 0; j < poly.length; j++) {
        next[j] ^= poly[j];
        next[j + 1] ^= gfMul(poly[j], factor);
      }
      poly = next;
    }
    return poly;
  }

  function rsRemainder(data, eccLen) {
    const gen = rsGenerator(eccLen);
    const res = new Array(eccLen).fill(0);
    for (const b of data) {
      const factor = b ^ res[0];
      res.shift();
      res.push(0);
      for (let j = 0; j < eccLen; j++) res[j] ^= gfMul(gen[j + 1], factor);
    }
    return res;
  }

  function formatBitsL(mask) {
    const data = (0b01 << 3) | (mask & 7);
    let rem = data << 10;
    for (let bit = 14; bit >= 10; bit--) {
      if (rem & (1 << bit)) rem ^= 0x537 << (bit - 10);
    }
    return ((data << 10) | rem) ^ 0x5412;
  }

  function maskBit(mask, r, c) {
    switch (mask) {
      case 0: return (r + c) % 2 === 0;
      case 1: return r % 2 === 0;
      case 2: return c % 3 === 0;
      case 3: return (r + c) % 3 === 0;
      case 4: return ((r >> 1) + Math.floor(c / 3)) % 2 === 0;
      case 5: return ((r * c) % 2 + (r * c) % 3) === 0;
      case 6: return (((r * c) % 2 + (r * c) % 3) % 2) === 0;
      default: return (((r + c) % 2 + (r * c) % 3) % 2) === 0;
    }
  }

  function encodeQrMatrix(text) {
    const raw = new TextEncoder().encode(String(text || ""));
    let spec = null;
    for (const row of SPEC) {
      if (2 + raw.length <= row[1] * row[2]) { spec = row; break; }
    }
    if (!spec) throw new Error("Text too long for QR (max 134 bytes)");
    const [ver, nblk, dpb, epb] = spec;
    const totalData = nblk * dpb;

    const bits = [0, 1, 0, 0];
    const bytes = [raw.length, ...raw];
    for (const b of bytes) {
      for (let s = 7; s >= 0; s--) bits.push((b >> s) & 1);
    }
    for (let i = 0; i < 4 && bits.length < totalData * 8; i++) bits.push(0);
    while (bits.length % 8 !== 0) bits.push(0);

    const codewords = [];
    for (let i = 0; i < bits.length; i += 8) {
      let v = 0;
      for (let j = 0; j < 8; j++) v = (v << 1) | bits[i + j];
      codewords.push(v);
    }
    let pi = 0;
    while (codewords.length < totalData) {
      codewords.push(pi % 2 === 0 ? 0xec : 0x11);
      pi++;
    }

    const blocks = [], eccs = [];
    for (let b = 0; b < nblk; b++) {
      const blk = codewords.slice(b * dpb, (b + 1) * dpb);
      blocks.push(blk);
      eccs.push(rsRemainder(blk, epb));
    }
    const finalBytes = [];
    for (let i = 0; i < dpb; i++) for (let b = 0; b < nblk; b++) finalBytes.push(blocks[b][i]);
    for (let i = 0; i < epb; i++) for (let b = 0; b < nblk; b++) finalBytes.push(eccs[b][i]);

    const stream = [];
    for (const b of finalBytes) for (let s = 7; s >= 0; s--) stream.push((b >> s) & 1);

    const n = 17 + ver * 4;
    const base = Array.from({ length: n }, () => Array(n).fill(false));
    const reserved = Array.from({ length: n }, () => Array(n).fill(false));
    const setFn = (r, c, d) => {
      if (r >= 0 && r < n && c >= 0 && c < n) { base[r][c] = !!d; reserved[r][c] = true; }
    };

    for (const [fr, fc] of [[0, 0], [0, n - 7], [n - 7, 0]]) {
      for (let dr = -1; dr <= 7; dr++) {
        for (let dc = -1; dc <= 7; dc++) {
          const rr = fr + dr, cc = fc + dc;
          if (rr >= 0 && rr < n && cc >= 0 && cc < n) {
            const inside = dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6;
            const dark = inside && (dr === 0 || dr === 6 || dc === 0 || dc === 6 || (dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4));
            setFn(rr, cc, dark);
          }
        }
      }
    }
    for (const ar of ALIGN[ver]) {
      for (const ac of ALIGN[ver]) {
        if (reserved[ar][ac]) continue;
        for (let dr = -2; dr <= 2; dr++) for (let dc = -2; dc <= 2; dc++) setFn(ar + dr, ac + dc, Math.max(Math.abs(dr), Math.abs(dc)) !== 1);
      }
    }
    for (let i = 8; i < n - 8; i++) {
      if (!reserved[6][i]) setFn(6, i, i % 2 === 0);
      if (!reserved[i][6]) setFn(i, 6, i % 2 === 0);
    }
    setFn(4 * ver + 9, 8, true);

    for (let i = 0; i < 9; i++) { reserved[8][i] = true; reserved[i][8] = true; }
    for (let i = 0; i < 8; i++) reserved[8][n - 1 - i] = true;
    for (let i = 0; i < 7; i++) reserved[n - 1 - i][8] = true;

    let idx = 0, col = n - 1, up = true;
    while (col > 0) {
      if (col === 6) col--;
      for (let step = 0; step < n; step++) {
        const r = up ? n - 1 - step : step;
        for (const dc of [0, -1]) {
          const c = col + dc;
          if (!reserved[r][c]) base[r][c] = !!(idx < stream.length ? stream[idx++] : 0);
        }
      }
      col -= 2; up = !up;
    }

    let best = null, bestPen = 1e9;
    for (let mask = 0; mask < 8; mask++) {
      const cand = base.map((row, r) => row.map((v, c) => (!reserved[r][c] && maskBit(mask, r, c)) ? !v : v));
      const fmt = formatBitsL(mask);
      for (let i = 0; i < 6; i++) {
        const bit = !!((fmt >> (14 - i)) & 1);
        cand[8][i] = bit; cand[n - 1 - i][8] = bit;
      }
      cand[8][7] = !!((fmt >> 8) & 1); cand[n - 7][8] = !!((fmt >> 8) & 1);
      cand[8][8] = !!((fmt >> 7) & 1); cand[8][n - 8] = !!((fmt >> 7) & 1);
      cand[7][8] = !!((fmt >> 6) & 1); cand[8][n - 7] = !!((fmt >> 6) & 1);
      for (let i = 0; i < 6; i++) {
        const bit = !!((fmt >> (5 - i)) & 1);
        cand[5 - i][8] = bit; cand[8][n - 6 + i] = bit;
      }
      let pen = 0;
      for (let r = 0; r < n; r++) {
        let run = 1;
        for (let c = 1; c < n; c++) {
          if (cand[r][c] === cand[r][c - 1]) run++;
          else { if (run >= 5) pen += run - 2; run = 1; }
        }
        if (run >= 5) pen += run - 2;
      }
      for (let c = 0; c < n; c++) {
        let run = 1;
        for (let r = 1; r < n; r++) {
          if (cand[r][c] === cand[r - 1][c]) run++;
          else { if (run >= 5) pen += run - 2; run = 1; }
        }
        if (run >= 5) pen += run - 2;
      }
      if (pen < bestPen) { bestPen = pen; best = cand; }
    }
    return best;
  }

  function renderQrSvg(text, sizePx = 156) {
    const mat = encodeQrMatrix(text);
    const n = mat.length;
    const quiet = 2;
    const total = n + quiet * 2;
    let paths = "";
    for (let r = 0; r < n; r++) {
      for (let c = 0; c < n; c++) {
        if (mat[r][c]) paths += `M${c + quiet},${r + quiet}h1v1h-1z`;
      }
    }
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${sizePx}" height="${sizePx}" viewBox="0 0 ${total} ${total}" style="background:#FFFFFF;border-radius:8px;"><path d="${paths}" fill="#0D1012"/></svg>`;
  }

  globalScope.GambitQR = { encodeQrMatrix, renderQrSvg };
})(typeof self !== "undefined" ? self : globalThis);
