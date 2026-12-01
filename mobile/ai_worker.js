"use strict";

importScripts("./chess_engine.js");

const search = new self.GambitEngine.SearchEngine();

self.onmessage = function (ev) {
  const msg = ev.data || {};
  const { id, action, fen, depth, timeLimitMs, count, useBook } = msg;
  try {
    if (action === "BEST_MOVE") {
      const res = search.searchBestMove(fen, depth || 4, timeLimitMs || 1400, useBook !== false);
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
