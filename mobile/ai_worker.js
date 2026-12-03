"use strict";

importScripts("./chess_engine.js");

const search = new self.GambitEngine.SearchEngine();

function pickPersonalityMove(fen, depth, timeLimitMs, useBook, style, blunderRate) {
  const rate = Number(blunderRate) || 0;
  const st = style || "balanced";
  if (rate <= 0 && st === "balanced") {
    return search.searchBestMove(fen, depth || 4, timeLimitMs || 1400, useBook !== false);
  }
  const cands = search.multiPv(fen, 3, Math.max(1, depth || 3), timeLimitMs || 1000);
  if (!Array.isArray(cands) || cands.length === 0) {
    return search.searchBestMove(fen, depth || 4, timeLimitMs || 1400, useBook !== false);
  }
  if (rate > 0 && cands.length > 1 && Math.random() < rate) {
    const pick = cands[Math.random() < 0.35 && cands[2] ? 2 : 1];
    return { move: pick.move, cp: pick.cp };
  }
  if (st !== "balanced" && cands.length > 1) {
    const g = new self.GambitEngine.ChessGame(fen);
    const bestCp = cands[0].cp;
    const isWhite = g.turn === "w";
    let chosen = cands[0];
    let bestScore = -1e9;
    for (let i = 0; i < cands.length; i++) {
      const c = cands[i];
      const loss = isWhite ? (bestCp - c.cp) : (c.cp - bestCp);
      if (loss > 45) continue;
      let bonus = -loss;
      const toSq = c.move.slice(2, 4);
      const rc = self.GambitEngine.sqToRc(toSq);
      const target = g.board[rc[0]][rc[1]];
      if (st === "aggressive" && target !== ".") bonus += 24;
      if (st === "defensive" && target === ".") bonus += 16;
      if (bonus > bestScore) {
        bestScore = bonus;
        chosen = c;
      }
    }
    return { move: chosen.move, cp: chosen.cp };
  }
  return { move: cands[0].move, cp: cands[0].cp };
}

self.onmessage = function (ev) {
  const msg = ev.data || {};
  const { id, action, fen, depth, timeLimitMs, count, useBook, style, blunderRate } = msg;
  try {
    if (action === "BEST_MOVE") {
      const res = pickPersonalityMove(fen, depth, timeLimitMs, useBook, style, blunderRate);
      self.postMessage({ id, ok: true, action, result: res });
    } else if (action === "MULTI_PV") {
      const res = search.multiPv(fen, count || 3, depth || 3, timeLimitMs || 1000);
      self.postMessage({ id, ok: true, action, result: res });
    } else if (action === "EVAL") {
      const g = new self.GambitEngine.ChessGame(fen);
      self.postMessage({ id, ok: true, action, result: { cp: g.evaluateWhiteCp() } });
    }
  } catch (err) {
    self.postMessage({ id, ok: false, action, error: String(err && err.message ? err.message : err) });
  }
};
