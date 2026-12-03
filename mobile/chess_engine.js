(function (globalScope) {
  "use strict";

  const STANDARD_START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
  const FILES = "abcdefgh";

  const PIECE_VALUES = { P: 100, N: 320, B: 330, R: 500, Q: 900, K: 20000 };

  const PAWN_MG_PST = [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [35, 45, 45, 50, 50, 45, 45, 35],
    [10, 10, 20, 32, 32, 20, 10, 10],
    [5, 5, 12, 26, 26, 12, 5, 5],
    [0, 0, 4, 24, 24, 4, 0, 0],
    [6, -4, -10, 2, 2, -10, -4, 6],
    [6, 12, 12, -22, -22, 12, 12, 6],
    [0, 0, 0, 0, 0, 0, 0, 0],
  ];

  const PAWN_EG_PST = [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [75, 75, 75, 80, 80, 75, 75, 75],
    [45, 45, 45, 45, 45, 45, 45, 45],
    [25, 25, 25, 25, 25, 25, 25, 25],
    [10, 10, 10, 12, 12, 10, 10, 10],
    [0, 0, 0, 0, 0, 0, 0, 0],
    [-5, -5, -5, -5, -5, -5, -5, -5],
    [0, 0, 0, 0, 0, 0, 0, 0],
  ];

  const KNIGHT_PST = [
    [-50, -40, -30, -30, -30, -30, -40, -50],
    [-40, -20, 0, 0, 0, 0, -20, -40],
    [-30, 0, 12, 16, 16, 12, 0, -30],
    [-30, 5, 16, 22, 22, 16, 5, -30],
    [-30, 0, 16, 22, 22, 16, 0, -30],
    [-30, 6, 12, 16, 16, 12, 6, -30],
    [-40, -20, 0, 5, 5, 0, -20, -40],
    [-50, -40, -30, -30, -30, -30, -40, -50],
  ];

  const BISHOP_PST = [
    [-20, -10, -10, -10, -10, -10, -10, -20],
    [-10, 0, 0, 0, 0, 0, 0, -10],
    [-10, 0, 6, 12, 12, 6, 0, -10],
    [-10, 6, 6, 12, 12, 6, 6, -10],
    [-10, 0, 12, 12, 12, 12, 0, -10],
    [-10, 10, 10, 10, 10, 10, 10, -10],
    [-10, 6, 0, 0, 0, 0, 6, -10],
    [-20, -10, -10, -10, -10, -10, -10, -20],
  ];

  const ROOK_PST = [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [8, 14, 14, 14, 14, 14, 14, 8],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [0, 0, 2, 6, 6, 2, 0, 0],
  ];

  const QUEEN_PST = [
    [-20, -10, -10, -5, -5, -10, -10, -20],
    [-10, 0, 0, 0, 0, 0, 0, -10],
    [-10, 0, 5, 5, 5, 5, 0, -10],
    [-5, 0, 5, 6, 6, 5, 0, -5],
    [0, 0, 5, 6, 6, 5, 0, -5],
    [-10, 5, 5, 5, 5, 5, 0, -10],
    [-10, 0, 5, 0, 0, 0, 0, -10],
    [-20, -10, -10, -5, -5, -10, -10, -20],
  ];

  const KING_MID_PST = [
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-20, -30, -30, -40, -40, -30, -30, -20],
    [-10, -20, -20, -20, -20, -20, -20, -10],
    [20, 20, 0, 0, 0, 0, 20, 20],
    [20, 32, 12, 0, 0, 12, 32, 20],
  ];

  const KING_END_PST = [
    [-50, -40, -30, -20, -20, -30, -40, -50],
    [-30, -20, -10, 0, 0, -10, -20, -30],
    [-30, -10, 20, 32, 32, 20, -10, -30],
    [-30, -10, 32, 44, 44, 32, -10, -30],
    [-30, -10, 32, 44, 44, 32, -10, -30],
    [-30, -10, 20, 32, 32, 20, -10, -30],
    [-30, -30, 0, 0, 0, 0, -30, -30],
    [-50, -30, -30, -30, -30, -30, -30, -50],
  ];

  const OPENING_LINES = [
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6", "b5a4", "g8f6", "e1g1", "f8e7"], "Ruy Lopez: Closed Morphy"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6", "b5c6"], "Ruy Lopez: Exchange Variation"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "g8f6"], "Ruy Lopez: Berlin Defense"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6"], "Ruy Lopez: Morphy Defense"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1b5"], "Ruy Lopez"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5", "b2b4"], "Italian Game: Evans Gambit"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5"], "Italian Game: Giuoco Piano"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6", "f3g5"], "Italian Game: Fried Liver"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6"], "Italian Game: Two Knights"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "f1c4"], "Italian Game"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "d2d4", "e5d4", "f3d4"], "Scotch Game"],
    [["e2e4", "e7e5", "g1f3", "b8c6", "d2d4"], "Scotch Opening"],
    [["e2e4", "e7e5", "g1f3", "g8f6"], "Petroff Defense"],
    [["e2e4", "e7e5", "g1f3", "d7d6"], "Philidor Defense"],
    [["e2e4", "e7e5", "b1c3"], "Vienna Game"],
    [["e2e4", "e7e5", "f2f4"], "King's Gambit"],
    [["e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4", "f3d4", "g8f6", "b1c3", "a7a6"], "Sicilian Defense: Najdorf"],
    [["e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4", "f3d4", "g8f6", "b1c3", "g7g6"], "Sicilian Defense: Dragon"],
    [["e2e4", "c7c5", "g1f3", "e7e6", "d2d4", "c5d4", "f3d4", "b8c6"], "Sicilian: Taimanov"],
    [["e2e4", "c7c5", "c2c3"], "Sicilian: Alapin"],
    [["e2e4", "c7c5"], "Sicilian Defense"],
    [["e2e4", "e7e6", "d2d4", "d7d5", "b1c3", "f8b4"], "French Defense: Winawer"],
    [["e2e4", "e7e6", "d2d4", "d7d5", "e4e5"], "French Defense: Advance"],
    [["e2e4", "e7e6"], "French Defense"],
    [["e2e4", "c7c6", "d2d4", "d7d5", "e4e5"], "Caro-Kann: Advance"],
    [["e2e4", "c7c6"], "Caro-Kann Defense"],
    [["e2e4", "d7d5"], "Scandinavian Defense"],
    [["e2e4", "d7d6", "d2d4", "g8f6", "b1c3", "g7g6"], "Pirc Defense"],
    [["e2e4", "e7e5"], "Open Game"],
    [["e2e4"], "King's Pawn Opening"],
    [["d2d4", "d7d5", "c2c4", "c7c6"], "Slav Defense"],
    [["d2d4", "d7d5", "c2c4", "d5c4"], "Queen's Gambit Accepted"],
    [["d2d4", "d7d5", "c2c4", "e7e6"], "Queen's Gambit Declined"],
    [["d2d4", "d7d5", "c2c4"], "Queen's Gambit"],
    [["d2d4", "d7d5", "c1f4"], "London System"],
    [["d2d4", "g8f6", "c2c4", "e7e6", "b1c3", "f8b4"], "Nimzo-Indian Defense"],
    [["d2d4", "g8f6", "c2c4", "g7g6", "b1c3", "f8g7", "e2e4"], "King's Indian Defense"],
    [["d2d4", "g8f6", "c2c4", "g7g6", "b1c3", "d7d5"], "Grunfeld Defense"],
    [["d2d4", "g8f6"], "Indian Defense"],
    [["d2d4", "d7d5"], "Closed Game"],
    [["d2d4"], "Queen's Pawn Opening"],
    [["c2c4"], "English Opening"],
    [["g1f3"], "Reti Opening"],
    [["f2f4"], "Bird's Opening"],
  ].sort((a, b) => b[0].length - a[0].length);

  // Small curated opening book (FEN prefix -> candidate UCI moves)
  const BOOK_MOVES = {
    "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w": ["e2e4", "d2d4", "c2c4", "g1f3"],
    "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b": ["c7c5", "e7e5", "e7e6", "c7c6"],
    "rnbqkbnr/pppppppp/8/8/3P4/8/PPP1PPPP/RNBQKBNR b": ["g8f6", "d7d5"],
    "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w": ["g1f3", "b1c3"],
    "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b": ["b8c6", "g8f6"],
    "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w": ["f1b5", "f1c4", "d2d4"],
    "rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w": ["g1f3", "c2c3"],
    "rnbqkbnr/ppp1pppp/8/3p4/3P4/8/PPP1PPPP/RNBQKBNR w": ["c2c4", "c1f4"],
    "rnbqkbnr/ppp1pppp/8/3p4/2PP4/8/PP2PPPP/RNBQKBNR b": ["e7e6", "c7c6", "d5c4"],
  };

  function sqToRc(sq) {
    return [8 - parseInt(sq[1], 10), sq.charCodeAt(0) - 97];
  }

  function rcToSq(r, c) {
    return FILES[c] + (8 - r);
  }

  function isWhitePiece(p) {
    return p >= "A" && p <= "Z";
  }

  function sameColor(p1, p2) {
    if (p1 === "." || p2 === ".") return false;
    return isWhitePiece(p1) === isWhitePiece(p2);
  }

  // Deterministic PRNG for Zobrist hashing
  const ZOBRIST_PIECES = {};
  const PIECE_CHARS = "PNBRQKpnbrqk";
  let seed = 0x9e3779b9;
  function nextRand32() {
    seed ^= seed << 13;
    seed ^= seed >>> 17;
    seed ^= seed << 5;
    return seed >>> 0;
  }
  for (let i = 0; i < PIECE_CHARS.length; i++) {
    const ch = PIECE_CHARS[i];
    ZOBRIST_PIECES[ch] = new Uint32Array(64);
    for (let sq = 0; sq < 64; sq++) ZOBRIST_PIECES[ch][sq] = nextRand32();
  }
  const ZOBRIST_SIDE = nextRand32();
  const ZOBRIST_CASTLE = new Uint32Array(16);
  for (let i = 0; i < 16; i++) ZOBRIST_CASTLE[i] = nextRand32();
  const ZOBRIST_EP = new Uint32Array(8);
  for (let i = 0; i < 8; i++) ZOBRIST_EP[i] = nextRand32();

  class ChessGame {
    constructor(fen = STANDARD_START_FEN) {
      this.setFen(fen);
    }

    setFen(fen) {
      const parts = (fen || STANDARD_START_FEN).trim().split(/\s+/);
      const rows = parts[0].split("/");
      this.board = Array.from({ length: 8 }, () => Array(8).fill("."));
      for (let r = 0; r < 8; r++) {
        let c = 0;
        const rowStr = rows[r] || "8";
        for (let i = 0; i < rowStr.length; i++) {
          const ch = rowStr[i];
          if (ch >= "1" && ch <= "8") {
            c += parseInt(ch, 10);
          } else if (c < 8) {
            this.board[r][c] = ch;
            c++;
          }
        }
      }
      this.turn = parts[1] === "b" ? "b" : "w";
      this.castling = { wK: -1, wQ: -1, bK: -1, bQ: -1 };
      const cStr = parts[2] || "-";

      // Locate initial king files
      this.wKingStartCol = this.board[7].indexOf("K");
      this.bKingStartCol = this.board[0].indexOf("k");

      if (cStr !== "-") {
        for (const ch of cStr) {
          if (ch === "K") {
            for (let c = 7; c > this.wKingStartCol; c--) {
              if (this.board[7][c] === "R") { this.castling.wK = c; break; }
            }
          } else if (ch === "Q") {
            for (let c = 0; c < this.wKingStartCol; c++) {
              if (this.board[7][c] === "R") { this.castling.wQ = c; break; }
            }
          } else if (ch === "k") {
            for (let c = 7; c > this.bKingStartCol; c--) {
              if (this.board[0][c] === "r") { this.castling.bK = c; break; }
            }
          } else if (ch === "q") {
            for (let c = 0; c < this.bKingStartCol; c++) {
              if (this.board[0][c] === "r") { this.castling.bQ = c; break; }
            }
          } else if (ch >= "A" && ch <= "H") {
            const col = ch.charCodeAt(0) - 65;
            if (col > this.wKingStartCol) this.castling.wK = col;
            else if (col < this.wKingStartCol) this.castling.wQ = col;
          } else if (ch >= "a" && ch <= "h") {
            const col = ch.charCodeAt(0) - 97;
            if (col > this.bKingStartCol) this.castling.bK = col;
            else if (col < this.bKingStartCol) this.castling.bQ = col;
          }
        }
      }

      this.isChess960 =
        this.wKingStartCol !== 4 ||
        (this.castling.wK !== -1 && this.castling.wK !== 7) ||
        (this.castling.wQ !== -1 && this.castling.wQ !== 0) ||
        this.bKingStartCol !== 4 ||
        (this.castling.bK !== -1 && this.castling.bK !== 7) ||
        (this.castling.bQ !== -1 && this.castling.bQ !== 0);

      this.ep = parts[3] && parts[3] !== "-" ? sqToRc(parts[3]) : null;
      this.halfmove = parseInt(parts[4] || "0", 10) || 0;
      this.fullmove = parseInt(parts[5] || "1", 10) || 1;
      this.history = [];
      this.repCounts = new Map();
      const k = this.positionKey();
      this.repCounts.set(k, 1);
    }

    castlingString() {
      let s = "";
      if (this.isChess960) {
        if (this.castling.wK !== -1) s += FILES[this.castling.wK].toUpperCase();
        if (this.castling.wQ !== -1) s += FILES[this.castling.wQ].toUpperCase();
        if (this.castling.bK !== -1) s += FILES[this.castling.bK];
        if (this.castling.bQ !== -1) s += FILES[this.castling.bQ];
      } else {
        if (this.castling.wK !== -1) s += "K";
        if (this.castling.wQ !== -1) s += "Q";
        if (this.castling.bK !== -1) s += "k";
        if (this.castling.bQ !== -1) s += "q";
      }
      return s || "-";
    }

    boardFen() {
      const ranks = [];
      for (let r = 0; r < 8; r++) {
        let rowStr = "";
        let empty = 0;
        for (let c = 0; c < 8; c++) {
          const p = this.board[r][c];
          if (p === ".") {
            empty++;
          } else {
            if (empty > 0) { rowStr += empty; empty = 0; }
            rowStr += p;
          }
        }
        if (empty > 0) rowStr += empty;
        ranks.push(rowStr);
      }
      return ranks.join("/");
    }

    getFen() {
      const epStr = this.ep ? rcToSq(this.ep[0], this.ep[1]) : "-";
      return `${this.boardFen()} ${this.turn} ${this.castlingString()} ${epStr} ${this.halfmove} ${this.fullmove}`;
    }

    positionKey() {
      const epStr = this.ep ? rcToSq(this.ep[0], this.ep[1]) : "-";
      return `${this.boardFen()} ${this.turn} ${this.castlingString()} ${epStr}`;
    }

    hash32() {
      let h = this.turn === "b" ? ZOBRIST_SIDE : 0;
      for (let r = 0; r < 8; r++) {
        for (let c = 0; c < 8; c++) {
          const p = this.board[r][c];
          if (p !== ".") h ^= ZOBRIST_PIECES[p][(r << 3) | c];
        }
      }
      let cmask = 0;
      if (this.castling.wK !== -1) cmask |= 1;
      if (this.castling.wQ !== -1) cmask |= 2;
      if (this.castling.bK !== -1) cmask |= 4;
      if (this.castling.bQ !== -1) cmask |= 8;
      h ^= ZOBRIST_CASTLE[cmask];
      if (this.ep) h ^= ZOBRIST_EP[this.ep[1]];
      return h >>> 0;
    }

    findKing(white) {
      const target = white ? "K" : "k";
      for (let r = 0; r < 8; r++) {
        for (let c = 0; c < 8; c++) {
          if (this.board[r][c] === target) return [r, c];
        }
      }
      return null;
    }

    isSquareAttacked(tr, tc, byWhite) {
      const b = this.board;
      // Pawns
      const pDir = byWhite ? 1 : -1;
      const pawn = byWhite ? "P" : "p";
      const pr = tr + pDir;
      if (pr >= 0 && pr < 8) {
        if (tc > 0 && b[pr][tc - 1] === pawn) return true;
        if (tc < 7 && b[pr][tc + 1] === pawn) return true;
      }
      // Knights
      const knight = byWhite ? "N" : "n";
      const kOff = [[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]];
      for (let i = 0; i < 8; i++) {
        const nr = tr + kOff[i][0], nc = tc + kOff[i][1];
        if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr][nc] === knight) return true;
      }
      // Kings
      const king = byWhite ? "K" : "k";
      for (let dr = -1; dr <= 1; dr++) {
        for (let dc = -1; dc <= 1; dc++) {
          if (dr === 0 && dc === 0) continue;
          const nr = tr + dr, nc = tc + dc;
          if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && b[nr][nc] === king) return true;
        }
      }
      // Rook / Queen orthogonal
      const rook = byWhite ? "R" : "r";
      const queen = byWhite ? "Q" : "q";
      const ortho = [[-1,0],[1,0],[0,-1],[0,1]];
      for (let i = 0; i < 4; i++) {
        let nr = tr + ortho[i][0], nc = tc + ortho[i][1];
        while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {
          const p = b[nr][nc];
          if (p !== ".") {
            if (p === rook || p === queen) return true;
            break;
          }
          nr += ortho[i][0]; nc += ortho[i][1];
        }
      }
      // Bishop / Queen diagonal
      const bishop = byWhite ? "B" : "b";
      const diag = [[-1,-1],[-1,1],[1,-1],[1,1]];
      for (let i = 0; i < 4; i++) {
        let nr = tr + diag[i][0], nc = tc + diag[i][1];
        while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {
          const p = b[nr][nc];
          if (p !== ".") {
            if (p === bishop || p === queen) return true;
            break;
          }
          nr += diag[i][0]; nc += diag[i][1];
        }
      }
      return false;
    }

    inCheck(white = (this.turn === "w")) {
      const kp = this.findKing(white);
      if (!kp) return false;
      return this.isSquareAttacked(kp[0], kp[1], !white);
    }

    pseudoMoves() {
      const moves = [];
      const white = this.turn === "w";
      const b = this.board;

      for (let r = 0; r < 8; r++) {
        for (let c = 0; c < 8; c++) {
          const p = b[r][c];
          if (p === "." || isWhitePiece(p) !== white) continue;
          const kind = p.toLowerCase();

          if (kind === "p") {
            const dir = white ? -1 : 1;
            const startRow = white ? 6 : 1;
            const promRow = white ? 0 : 7;
            const nr = r + dir;
            if (nr >= 0 && nr < 8 && b[nr][c] === ".") {
              if (nr === promRow) {
                for (const pr of ["q", "r", "b", "n"]) moves.push({ sr: r, sc: c, er: nr, ec: c, promo: pr });
              } else {
                moves.push({ sr: r, sc: c, er: nr, ec: c, promo: "" });
                if (r === startRow && b[r + 2 * dir][c] === ".") {
                  moves.push({ sr: r, sc: c, er: r + 2 * dir, ec: c, promo: "" });
                }
              }
            }
            for (const dc of [-1, 1]) {
              const nc = c + dc;
              if (nc < 0 || nc >= 8 || nr < 0 || nr >= 8) continue;
              const target = b[nr][nc];
              if (target !== "." && isWhitePiece(target) !== white) {
                if (nr === promRow) {
                  for (const pr of ["q", "r", "b", "n"]) moves.push({ sr: r, sc: c, er: nr, ec: nc, promo: pr });
                } else {
                  moves.push({ sr: r, sc: c, er: nr, ec: nc, promo: "" });
                }
              } else if (this.ep && this.ep[0] === nr && this.ep[1] === nc) {
                moves.push({ sr: r, sc: c, er: nr, ec: nc, promo: "", ep: true });
              }
            }
          } else if (kind === "n") {
            const kOff = [[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]];
            for (let i = 0; i < 8; i++) {
              const nr = r + kOff[i][0], nc = c + kOff[i][1];
              if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && !sameColor(p, b[nr][nc])) {
                moves.push({ sr: r, sc: c, er: nr, ec: nc, promo: "" });
              }
            }
          } else if (kind === "b" || kind === "r" || kind === "q") {
            const dirs = kind === "b"
              ? [[-1,-1],[-1,1],[1,-1],[1,1]]
              : kind === "r"
              ? [[-1,0],[1,0],[0,-1],[0,1]]
              : [[-1,-1],[-1,1],[1,-1],[1,1],[-1,0],[1,0],[0,-1],[0,1]];
            for (let i = 0; i < dirs.length; i++) {
              let nr = r + dirs[i][0], nc = c + dirs[i][1];
              while (nr >= 0 && nr < 8 && nc >= 0 && nc < 8) {
                const target = b[nr][nc];
                if (target === ".") {
                  moves.push({ sr: r, sc: c, er: nr, ec: nc, promo: "" });
                } else {
                  if (!sameColor(p, target)) moves.push({ sr: r, sc: c, er: nr, ec: nc, promo: "" });
                  break;
                }
                nr += dirs[i][0]; nc += dirs[i][1];
              }
            }
          } else if (kind === "k") {
            for (let dr = -1; dr <= 1; dr++) {
              for (let dc = -1; dc <= 1; dc++) {
                if (dr === 0 && dc === 0) continue;
                const nr = r + dr, nc = c + dc;
                if (nr >= 0 && nr < 8 && nc >= 0 && nc < 8 && !sameColor(p, b[nr][nc])) {
                  moves.push({ sr: r, sc: c, er: nr, ec: nc, promo: "" });
                }
              }
            }
            // Castling (Standard & Chess960)
            const homeRow = white ? 7 : 0;
            const rookChar = white ? "R" : "r";
            if (r === homeRow && !this.isSquareAttacked(r, c, !white)) {
              const sides = white
                ? [[this.castling.wK, 6, 5], [this.castling.wQ, 2, 3]]
                : [[this.castling.bK, 6, 5], [this.castling.bQ, 2, 3]];
              for (const [rookCol, kingDest, rookDest] of sides) {
                if (rookCol === -1 || b[homeRow][rookCol] !== rookChar) continue;
                // Check clear path between min/max of {king, rook, kingDest, rookDest}
                const minC = Math.min(c, rookCol, kingDest, rookDest);
                const maxC = Math.max(c, rookCol, kingDest, rookDest);
                let clear = true;
                for (let x = minC; x <= maxC; x++) {
                  if (x === c || x === rookCol) continue;
                  if (b[homeRow][x] !== ".") { clear = false; break; }
                }
                if (!clear) continue;
                // King path cannot pass through check
                const step = kingDest >= c ? 1 : -1;
                let safe = true;
                for (let x = c; ; x += step) {
                  if (this.isSquareAttacked(homeRow, x, !white)) { safe = false; break; }
                  if (x === kingDest) break;
                }
                if (!safe) continue;
                const uciEc = this.isChess960 ? rookCol : kingDest;
                moves.push({
                  sr: r, sc: c, er: homeRow, ec: uciEc,
                  promo: "", castle: true, kingDest, rookDest, rookCol,
                });
              }
            }
          }
        }
      }
      return moves;
    }

    applyRaw(m) {
      const b = this.board;
      const white = this.turn === "w";
      const piece = b[m.sr][m.sc];
      const captured = b[m.er][m.ec];
      let epCaptured = ".";
      const prevState = {
        m,
        piece,
        captured,
        epCaptured: ".",
        ep: this.ep ? [...this.ep] : null,
        castling: { ...this.castling },
        halfmove: this.halfmove,
        fullmove: this.fullmove,
        turn: this.turn,
      };

      if (m.castle) {
        const homeRow = m.sr;
        const rook = b[homeRow][m.rookCol];
        b[homeRow][m.sc] = ".";
        b[homeRow][m.rookCol] = ".";
        b[homeRow][m.kingDest] = piece;
        b[homeRow][m.rookDest] = rook;
      } else {
        b[m.er][m.ec] = m.promo
          ? (white ? m.promo.toUpperCase() : m.promo.toLowerCase())
          : piece;
        b[m.sr][m.sc] = ".";
        if (m.ep) {
          const capRow = m.sr;
          epCaptured = b[capRow][m.ec];
          prevState.epCaptured = epCaptured;
          b[capRow][m.ec] = ".";
        }
      }

      // Update castling rights
      if (piece === "K") { this.castling.wK = -1; this.castling.wQ = -1; }
      else if (piece === "k") { this.castling.bK = -1; this.castling.bQ = -1; }
      if (piece === "R" && m.sr === 7) {
        if (m.sc === this.castling.wK) this.castling.wK = -1;
        if (m.sc === this.castling.wQ) this.castling.wQ = -1;
      }
      if (piece === "r" && m.sr === 0) {
        if (m.sc === this.castling.bK) this.castling.bK = -1;
        if (m.sc === this.castling.bQ) this.castling.bQ = -1;
      }
      if (m.er === 7 && captured === "R") {
        if (m.ec === this.castling.wK) this.castling.wK = -1;
        if (m.ec === this.castling.wQ) this.castling.wQ = -1;
      }
      if (m.er === 0 && captured === "r") {
        if (m.ec === this.castling.bK) this.castling.bK = -1;
        if (m.ec === this.castling.bQ) this.castling.bQ = -1;
      }

      // En passant square
      if ((piece === "P" || piece === "p") && Math.abs(m.er - m.sr) === 2) {
        this.ep = [(m.sr + m.er) >> 1, m.sc];
      } else {
        this.ep = null;
      }

      // Halfmove & fullmove
      if (piece === "P" || piece === "p" || (captured !== "." && !m.castle) || epCaptured !== ".") {
        this.halfmove = 0;
      } else {
        this.halfmove++;
      }
      if (!white) this.fullmove++;
      this.turn = white ? "b" : "w";

      const key = this.positionKey();
      prevState.posKey = key;
      this.repCounts.set(key, (this.repCounts.get(key) || 0) + 1);
      this.history.push(prevState);
      return prevState;
    }

    undoRaw() {
      const st = this.history.pop();
      if (!st) return null;
      const cnt = (this.repCounts.get(st.posKey) || 1) - 1;
      if (cnt <= 0) this.repCounts.delete(st.posKey);
      else this.repCounts.set(st.posKey, cnt);

      const m = st.m;
      const b = this.board;
      this.turn = st.turn;
      this.ep = st.ep;
      this.castling = st.castling;
      this.halfmove = st.halfmove;
      this.fullmove = st.fullmove;

      if (m.castle) {
        const homeRow = m.sr;
        const rook = this.turn === "w" ? "R" : "r";
        b[homeRow][m.kingDest] = ".";
        b[homeRow][m.rookDest] = ".";
        b[homeRow][m.sc] = st.piece;
        b[homeRow][m.rookCol] = rook;
      } else {
        b[m.sr][m.sc] = st.piece;
        b[m.er][m.ec] = st.captured;
        if (m.ep) b[m.sr][m.ec] = st.epCaptured;
      }
      return st;
    }

    moveToUci(m) {
      return rcToSq(m.sr, m.sc) + rcToSq(m.er, m.ec) + (m.promo || "");
    }

    getLegalMoveObjects() {
      const white = this.turn === "w";
      const pseudo = this.pseudoMoves();
      const legal = [];
      for (let i = 0; i < pseudo.length; i++) {
        const m = pseudo[i];
        const dest = this.board[m.er][m.ec];
        if (!m.castle && (dest === "k" || dest === "K")) continue;
        this.applyRaw(m);
        const ok = !this.inCheck(white);
        this.undoRaw();
        if (ok) legal.push(m);
      }
      return legal;
    }

    getLegalMoves() {
      return this.getLegalMoveObjects().map((m) => this.moveToUci(m));
    }

    makeUciMove(uci) {
      const norm = (uci || "").trim().toLowerCase();
      const objs = this.getLegalMoveObjects();
      for (const m of objs) {
        const muci = this.moveToUci(m);
        if (muci === norm) {
          this.applyRaw(m);
          return m;
        }
        // Also accept king-target square click in Chess960 castling or king-onto-rook in standard
        if (m.castle) {
          const destUci = rcToSq(m.sr, m.sc) + rcToSq(m.er, m.kingDest);
          const rookUci = rcToSq(m.sr, m.sc) + rcToSq(m.er, m.rookCol);
          if (norm === destUci || norm === rookUci) {
            this.applyRaw(m);
            return m;
          }
        }
      }
      return null;
    }

    isInsufficientMaterial() {
      const minors = [];
      for (let r = 0; r < 8; r++) {
        for (let c = 0; c < 8; c++) {
          const p = this.board[r][c];
          if (p === "." || p === "K" || p === "k") continue;
          const k = p.toLowerCase();
          if (k === "p" || k === "r" || k === "q") return false;
          minors.push({ k, color: (r + c) & 1 });
        }
      }
      if (minors.length <= 1) return true;
      if (minors.length === 2 && minors[0].k === "b" && minors[1].k === "b") {
        return minors[0].color === minors[1].color;
      }
      return false;
    }

    getStatus(legalCount = null) {
      const cnt = legalCount === null ? this.getLegalMoveObjects().length : legalCount;
      const checked = this.inCheck();
      if (cnt === 0) return checked ? "CHECKMATE" : "STALEMATE";
      if (this.halfmove >= 100) return "DRAW_FIFTY_MOVE";
      const key = this.positionKey();
      if ((this.repCounts.get(key) || 0) >= 3) return "DRAW_THREEFOLD_REPETITION";
      if (this.isInsufficientMaterial()) return "DRAW_INSUFFICIENT_MATERIAL";
      return checked ? "CHECK" : "NORMAL";
    }

    formatSan(legalObjs, m, nextStatus = "NORMAL") {
      if (!m) return "";
      const b = this.board;
      const piece = b[m.sr][m.sc];
      const kind = piece.toLowerCase();
      let san = "";
      if (m.castle) {
        san = m.kingDest === 6 ? "O-O" : "O-O-O";
      } else {
        const isCap = b[m.er][m.ec] !== "." || !!m.ep;
        const destSq = rcToSq(m.er, m.ec);
        if (kind === "p") {
          san = (isCap ? FILES[m.sc] + "x" : "") + destSq;
          if (m.promo) san += "=" + m.promo.toUpperCase();
        } else {
          let disamb = "";
          const sameDest = legalObjs.filter(
            (o) => (o !== m && (o.sr !== m.sr || o.sc !== m.sc)) &&
              b[o.sr][o.sc] === piece && o.er === m.er && o.ec === m.ec && !o.castle
          );
          if (sameDest.length > 0) {
            const needFile = sameDest.some((o) => o.sc !== m.sc);
            const needRank = sameDest.some((o) => o.sc === m.sc);
            if (needFile) disamb += FILES[m.sc];
            if (needRank) disamb += String(8 - m.sr);
          }
          san = kind.toUpperCase() + disamb + (isCap ? "x" : "") + destSq;
        }
      }
      if (nextStatus === "CHECKMATE") san += "#";
      else if (nextStatus === "CHECK") san += "+";
      return san;
    }

    // Tapered evaluation from White's perspective (centipawns)
    evaluateWhiteCp() {
      const b = this.board;
      let mgScore = 0;
      let egScore = 0;
      let phase = 0;
      let wBishops = 0;
      let bBishops = 0;
      let wKing = null;
      let bKing = null;

      for (let r = 0; r < 8; r++) {
        for (let c = 0; c < 8; c++) {
          const p = b[r][c];
          if (p === ".") continue;
          const white = isWhitePiece(p);
          const pr = white ? r : 7 - r;
          const sign = white ? 1 : -1;
          const k = p.toLowerCase();

          if (k === "p") {
            mgScore += sign * (100 + PAWN_MG_PST[pr][c]);
            egScore += sign * (100 + PAWN_EG_PST[pr][c]);
          } else if (k === "n") {
            phase += 1;
            const v = 320 + KNIGHT_PST[pr][c];
            mgScore += sign * v;
            egScore += sign * v;
          } else if (k === "b") {
            phase += 1;
            if (white) wBishops++; else bBishops++;
            const v = 330 + BISHOP_PST[pr][c];
            mgScore += sign * v;
            egScore += sign * v;
          } else if (k === "r") {
            phase += 2;
            const v = 500 + ROOK_PST[pr][c];
            mgScore += sign * v;
            egScore += sign * v;
          } else if (k === "q") {
            phase += 4;
            const v = 900 + QUEEN_PST[pr][c];
            mgScore += sign * v;
            egScore += sign * v;
          } else if (k === "k") {
            if (white) wKing = [r, c]; else bKing = [r, c];
            mgScore += sign * KING_MID_PST[pr][c];
            egScore += sign * KING_END_PST[pr][c];
          }
        }
      }

      if (wBishops >= 2) { mgScore += 28; egScore += 40; }
      if (bBishops >= 2) { mgScore -= 28; egScore -= 40; }

      // Passed pawn bonus + mop-up
      for (let r = 1; r < 7; r++) {
        for (let c = 0; c < 8; c++) {
          const p = b[r][c];
          if (p === "P") {
            let passed = true;
            for (let rr = r - 1; rr >= 0 && passed; rr--) {
              for (let cc = Math.max(0, c - 1); cc <= Math.min(7, c + 1); cc++) {
                if (b[rr][cc] === "p") { passed = false; break; }
              }
            }
            if (passed) {
              const adv = 7 - r;
              mgScore += adv * 8;
              egScore += adv * 20;
            }
          } else if (p === "p") {
            let passed = true;
            for (let rr = r + 1; rr < 8 && passed; rr++) {
              for (let cc = Math.max(0, c - 1); cc <= Math.min(7, c + 1); cc++) {
                if (b[rr][cc] === "P") { passed = false; break; }
              }
            }
            if (passed) {
              const adv = r;
              mgScore -= adv * 8;
              egScore -= adv * 20;
            }
          }
        }
      }

      if (phase > 24) phase = 24;
      let evalCp = Math.trunc((mgScore * phase + egScore * (24 - phase)) / 24);

      // Winning endgame mop-up: push enemy king to edge & close king distance
      if (phase <= 6 && wKing && bKing && Math.abs(evalCp) >= 250) {
        const losing = evalCp > 0 ? bKing : wKing;
        const winning = evalCp > 0 ? wKing : bKing;
        const centerDist = Math.abs(losing[0] - 3.5) + Math.abs(losing[1] - 3.5);
        const kingDist = Math.abs(winning[0] - losing[0]) + Math.abs(winning[1] - losing[1]);
        const mop = Math.trunc(centerDist * 14 + (14 - kingDist) * 8);
        evalCp += evalCp > 0 ? mop : -mop;
      }

      return evalCp;
    }

    evaluateSideCp() {
      const cp = this.evaluateWhiteCp();
      return this.turn === "w" ? cp : -cp;
    }
  }

  // ---------------- SEARCH ENGINE ----------------
  const INF = 10000000;
  const MATE = 100000;

  class SearchEngine {
    constructor() {
      this.tt = new Map();
      this.killers = Array.from({ length: 64 }, () => [null, null]);
      this.history = new Int32Array(64 * 64);
      this.nodes = 0;
      this.stopTime = Infinity;
      this.aborted = false;
    }

    moveKey(m) {
      return `${m.sr}${m.sc}${m.er}${m.ec}${m.promo || ""}`;
    }

    scoreMove(game, m, ttKey, ply) {
      if (ttKey && this.moveKey(m) === ttKey) return 2000000;
      const cap = m.castle ? "." : (m.ep ? "P" : game.board[m.er][m.ec]);
      let sc = 0;
      if (cap !== ".") {
        const att = game.board[m.sr][m.sc];
        sc += 1000000 + PIECE_VALUES[cap.toUpperCase()] * 10 - PIECE_VALUES[att.toUpperCase()];
      }
      if (m.promo) sc += 900000 + PIECE_VALUES[m.promo.toUpperCase()];
      if (sc > 0) return sc;
      const mk = this.moveKey(m);
      if (ply < 64) {
        if (this.killers[ply][0] === mk) return 800000;
        if (this.killers[ply][1] === mk) return 750000;
      }
      const fromSq = (m.sr << 3) | m.sc;
      const toSq = (m.er << 3) | m.ec;
      return this.history[(fromSq << 6) | toSq];
    }

    quiesce(game, alpha, beta, ply) {
      if ((this.nodes & 2047) === 0 && Date.now() >= this.stopTime) {
        this.aborted = true;
        return alpha;
      }
      this.nodes++;
      const standPat = game.evaluateSideCp();
      if (standPat >= beta) return beta;
      if (alpha < standPat) alpha = standPat;

      const moves = game.getLegalMoveObjects().filter(
        (m) => (!m.castle && (game.board[m.er][m.ec] !== "." || m.ep)) || m.promo
      );
      moves.sort((a, b) => this.scoreMove(game, b, null, ply) - this.scoreMove(game, a, null, ply));

      for (let i = 0; i < moves.length; i++) {
        const m = moves[i];
        game.applyRaw(m);
        const score = -this.quiesce(game, -beta, -alpha, ply + 1);
        game.undoRaw();
        if (this.aborted) return alpha;
        if (score >= beta) return beta;
        if (score > alpha) alpha = score;
      }
      return alpha;
    }

    alphaBeta(game, depth, alpha, beta, ply) {
      if ((this.nodes & 2047) === 0 && Date.now() >= this.stopTime) {
        this.aborted = true;
        return alpha;
      }
      if (ply > 0) {
        const k = game.positionKey();
        if ((game.repCounts.get(k) || 0) >= 2 || game.halfmove >= 100 || game.isInsufficientMaterial()) {
          return 0;
        }
      }

      const key = game.hash32();
      const ttEntry = this.tt.get(key);
      if (ttEntry && ttEntry.depth >= depth && ply > 0) {
        if (ttEntry.flag === 0) return ttEntry.score;
        if (ttEntry.flag === 1 && ttEntry.score >= beta) return ttEntry.score;
        if (ttEntry.flag === 2 && ttEntry.score <= alpha) return ttEntry.score;
      }

      if (depth <= 0) return this.quiesce(game, alpha, beta, ply);
      this.nodes++;

      const legal = game.getLegalMoveObjects();
      if (legal.length === 0) {
        return game.inCheck() ? -MATE + ply : 0;
      }

      const ttKey = ttEntry ? ttEntry.bestKey : null;
      legal.sort((a, b) => this.scoreMove(game, b, ttKey, ply) - this.scoreMove(game, a, ttKey, ply));

      let bestMove = legal[0];
      let bestScore = -INF;
      const origAlpha = alpha;

      for (let i = 0; i < legal.length; i++) {
        const m = legal[i];
        game.applyRaw(m);
        let score;
        if (i === 0) {
          score = -this.alphaBeta(game, depth - 1, -beta, -alpha, ply + 1);
        } else {
          score = -this.alphaBeta(game, depth - 1, -alpha - 1, -alpha, ply + 1);
          if (!this.aborted && score > alpha && score < beta) {
            score = -this.alphaBeta(game, depth - 1, -beta, -alpha, ply + 1);
          }
        }
        game.undoRaw();
        if (this.aborted) return alpha;

        if (score > bestScore) {
          bestScore = score;
          bestMove = m;
        }
        if (score > alpha) alpha = score;
        if (alpha >= beta) {
          const cap = m.castle ? "." : game.board[m.er][m.ec];
          if (cap === "." && !m.ep && ply < 64) {
            const mk = this.moveKey(m);
            if (this.killers[ply][0] !== mk) {
              this.killers[ply][1] = this.killers[ply][0];
              this.killers[ply][0] = mk;
            }
            const fromSq = (m.sr << 3) | m.sc;
            const toSq = (m.er << 3) | m.ec;
            this.history[(fromSq << 6) | toSq] += depth * depth;
          }
          break;
        }
      }

      if (this.tt.size > 60000) this.tt.clear();
      const flag = bestScore <= origAlpha ? 2 : bestScore >= beta ? 1 : 0;
      this.tt.set(key, { depth, score: bestScore, flag, bestKey: this.moveKey(bestMove) });
      return bestScore;
    }

    searchBestMove(fen, maxDepth = 4, timeLimitMs = 1500, useBook = true) {
      const game = new ChessGame(fen);
      const legal = game.getLegalMoveObjects();
      if (legal.length === 0) return { move: null, cp: 0, depth: 0 };

      if (useBook) {
        const prefix = `${game.boardFen()} ${game.turn}`;
        const book = BOOK_MOVES[prefix];
        if (book && book.length > 0) {
          const validBook = book.filter((u) => legal.some((m) => game.moveToUci(m) === u));
          if (validBook.length > 0) {
            const pick = validBook[Math.floor(Math.random() * validBook.length)];
            return { move: pick, cp: game.evaluateWhiteCp(), depth: 1, book: true };
          }
        }
      }

      this.nodes = 0;
      this.aborted = false;
      this.stopTime = Date.now() + Math.max(120, timeLimitMs);
      this.history.fill(0);

      let bestMove = legal[0];
      let bestWhiteCp = game.evaluateWhiteCp();
      let reachedDepth = 0;

      for (let d = 1; d <= maxDepth; d++) {
        let curBest = legal[0];
        let curBestScore = -INF;
        let alpha = -INF;
        const beta = INF;

        const ttEntry = this.tt.get(game.hash32());
        const ttKey = ttEntry ? ttEntry.bestKey : null;
        legal.sort((a, b) => this.scoreMove(game, b, ttKey, 0) - this.scoreMove(game, a, ttKey, 0));

        for (let i = 0; i < legal.length; i++) {
          const m = legal[i];
          game.applyRaw(m);
          const sc = -this.alphaBeta(game, d - 1, -beta, -alpha, 1);
          game.undoRaw();
          if (this.aborted) break;
          if (sc > curBestScore) {
            curBestScore = sc;
            curBest = m;
          }
          if (sc > alpha) alpha = sc;
        }
        if (this.aborted) break;

        bestMove = curBest;
        bestWhiteCp = game.turn === "w" ? curBestScore : -curBestScore;
        reachedDepth = d;
        this.tt.set(game.hash32(), { depth: d, score: curBestScore, flag: 0, bestKey: this.moveKey(bestMove) });
        if (Math.abs(curBestScore) >= MATE - 100) break;
      }

      return {
        move: game.moveToUci(bestMove),
        cp: bestWhiteCp,
        depth: reachedDepth || 1,
        nodes: this.nodes,
      };
    }

    multiPv(fen, count = 3, depth = 3, timeLimitMs = 1200) {
      const game = new ChessGame(fen);
      const legal = game.getLegalMoveObjects();
      if (legal.length === 0) return [];
      this.aborted = false;
      this.stopTime = Date.now() + Math.max(150, timeLimitMs);

      const results = [];
      for (const m of legal) {
        game.applyRaw(m);
        const sc = -this.alphaBeta(game, Math.max(0, depth - 1), -INF, INF, 1);
        game.undoRaw();
        if (this.aborted && results.length > 0) break;
        const whiteCp = game.turn === "w" ? sc : -sc;
        results.push({ move: game.moveToUci(m), whiteCp, sideCp: sc });
      }
      results.sort((a, b) => b.sideCp - a.sideCp);
      return results.slice(0, count).map((r) => ({ move: r.move, cp: r.whiteCp }));
    }
  }

  function detectOpeningName(moveHistory, initialFen = STANDARD_START_FEN) {
    if (initialFen && initialFen !== STANDARD_START_FEN) return "Custom / Chess960";
    if (!moveHistory || moveHistory.length === 0) return "Starting Position";
    const seq = moveHistory.map((m) => String(m).slice(0, 4).toLowerCase());
    for (const [prefix, name] of OPENING_LINES) {
      if (seq.length >= prefix.length && prefix.every((p, idx) => seq[idx] === p)) {
        return name;
      }
    }
    return "Unclassified Opening";
  }

  function generateChess960Fen() {
    const slots = Array(8).fill(null);
    slots[[0, 2, 4, 6][Math.floor(Math.random() * 4)]] = "B";
    slots[[1, 3, 5, 7][Math.floor(Math.random() * 4)]] = "B";
    const empty = [];
    for (let i = 0; i < 8; i++) if (!slots[i]) empty.push(i);
    const qi = empty.splice(Math.floor(Math.random() * empty.length), 1)[0];
    slots[qi] = "Q";
    const n1 = empty.splice(Math.floor(Math.random() * empty.length), 1)[0];
    slots[n1] = "N";
    const n2 = empty.splice(Math.floor(Math.random() * empty.length), 1)[0];
    slots[n2] = "N";
    empty.sort((a, b) => a - b);
    slots[empty[0]] = "R";
    slots[empty[1]] = "K";
    slots[empty[2]] = "R";
    const wRank = slots.join("");
    return `${wRank.toLowerCase()}/pppppppp/8/8/8/8/PPPPPPPP/${wRank} w KQkq - 0 1`;
  }

  function formatCapturedTray(capturedPieces) {
    const order = { q: 0, r: 1, b: 2, n: 3, p: 4 };
    const vals = { q: 9, r: 5, b: 3, n: 3, p: 1 };
    const glyphs = { P: "♟", N: "♞", B: "♝", R: "♜", Q: "♛", p: "♟", n: "♞", b: "♝", r: "♜", q: "♛" };
    const white = capturedPieces.filter((p) => isWhitePiece(p)).sort((a, b) => order[a.toLowerCase()] - order[b.toLowerCase()]);
    const black = capturedPieces.filter((p) => !isWhitePiece(p)).sort((a, b) => order[a.toLowerCase()] - order[b.toLowerCase()]);
    const sum = (arr) => arr.reduce((acc, ch) => acc + (vals[ch.toLowerCase()] || 0), 0);
    const wCapVal = sum(black); // White captured black pieces
    const bCapVal = sum(white);
    return {
      whiteStr: black.map((p) => glyphs[p]).join(""),
      blackStr: white.map((p) => glyphs[p]).join(""),
      whiteAdv: Math.max(0, wCapVal - bCapVal),
      blackAdv: Math.max(0, bCapVal - wCapVal),
    };
  }

  const exported = {
    STANDARD_START_FEN,
    ChessGame,
    SearchEngine,
    detectOpeningName,
    generateChess960Fen,
    formatCapturedTray,
    sqToRc,
    rcToSq,
    isWhitePiece,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = exported;
  } else {
    globalScope.GambitEngine = exported;
  }
})(typeof self !== "undefined" ? self : globalThis);
