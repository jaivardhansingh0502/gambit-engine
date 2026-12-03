(function () {
  "use strict";

  const {
    STANDARD_START_FEN,
    ChessGame,
    SearchEngine,
    detectOpeningName,
    generateChess960Fen,
    formatCapturedTray,
    sqToRc,
    rcToSq,
    isWhitePiece,
  } = window.GambitEngine;

  const {
    PUZZLES,
    ENDGAME_DRILLS,
    OPENING_DRILLS,
    BOARD_THEMES,
    UI_THEMES,
  } = window.GambitData;

  const TIME_CONTROLS = {
    Untimed: null,
    "Bullet (1+0)": [60, 0],
    "Blitz (3+2)": [180, 2],
    "Blitz (5+3)": [300, 3],
    "Rapid (10+0)": [600, 0],
    "Rapid (15+10)": [900, 10],
  };

  const DIFFICULTY_CFG = {
    "Rookie Leo (650)": { depth: 1, ms: 250, elo: 650, style: "balanced", blunderRate: 0.35 },
    "Tactician Mira (1050)": { depth: 2, ms: 450, elo: 1050, style: "aggressive", blunderRate: 0.16 },
    "Tal Bot (1450)": { depth: 3, ms: 950, elo: 1450, style: "aggressive", blunderRate: 0.05 },
    "Iron Tigran (1550)": { depth: 3, ms: 1050, elo: 1550, style: "defensive", blunderRate: 0.04 },
    "Endgame Aria (1750)": { depth: 4, ms: 1600, elo: 1750, style: "balanced", blunderRate: 0.0 },
    "Grandmaster Rex (2050)": { depth: 5, ms: 2400, elo: 2050, style: "balanced", blunderRate: 0.0 },
    "Easy (Depth 2)": { depth: 2, ms: 400, elo: 900, style: "balanced", blunderRate: 0.18 },
    "Medium (Depth 4)": { depth: 4, ms: 1300, elo: 1450, style: "balanced", blunderRate: 0.0 },
    "Hard (Depth 5)": { depth: 5, ms: 2400, elo: 1950, style: "balanced", blunderRate: 0.0 },
  };

  function computeEloUpdate(playerElo, oppElo, score, kFactor = 32) {
    const p = Math.max(100, Math.round(playerElo || 1200));
    const o = Math.max(100, Math.round(oppElo || 1200));
    const expected = 1.0 / (1.0 + Math.pow(10, (o - p) / 400));
    const delta = Math.round(kFactor * (score - expected));
    return { newElo: Math.max(100, p + delta), delta };
  }

  // ---------------- SETTINGS & STORAGE ----------------
  const LS_SETTINGS_KEY = "gambit_mobile_settings_v1";
  const LS_GAMES_KEY = "gambit_mobile_games_v1";

  const defaultSettings = {
    boardTheme: "Classic Green",
    uiTheme: "Obsidian Emerald",
    pieceStyle: "Vector Staunton",
    difficulty: "Medium (Depth 4)",
    timeControl: "Untimed",
    playAs: "WHITE",
    soundEnabled: true,
    showEvalBar: true,
    blindfold: false,
    board3d: false,
    autoFlipPvp: false,
    playerName: "Mobile",
    wifiServerUrl: "",
    eloRating: 1200,
    eloPeak: 1200,
    puzzleSolved: 0,
    puzzleStreak: 0,
    puzzleBestStreak: 0,
    puzzleRushBest: 0,
    puzzleSurvivalBest: 0,
  };

  let settings = loadSettings();
  function loadSettings() {
    try {
      const raw = localStorage.getItem(LS_SETTINGS_KEY);
      if (!raw) return { ...defaultSettings };
      return { ...defaultSettings, ...JSON.parse(raw) };
    } catch {
      return { ...defaultSettings };
    }
  }
  function saveSettings() {
    try {
      localStorage.setItem(LS_SETTINGS_KEY, JSON.stringify(settings));
    } catch {}
  }

  function loadSavedGames() {
    try {
      const raw = localStorage.getItem(LS_GAMES_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }
  function saveCompletedGame(record) {
    try {
      const list = loadSavedGames();
      list.unshift(record);
      if (list.length > 60) list.length = 60;
      localStorage.setItem(LS_GAMES_KEY, JSON.stringify(list));
      updateSavedCount();
    } catch {}
  }

  // ---------------- WEB AUDIO WOOD SOUNDS ----------------
  let audioCtx = null;
  function playWoodSound(kind) {
    if (!settings.soundEnabled) return;
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!audioCtx) audioCtx = new Ctx();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const now = audioCtx.currentTime;
      const playTone = (freq, dur, delay = 0, gainVal = 0.22, type = "triangle") => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = type;
        osc.frequency.setValueAtTime(freq, now + delay);
        osc.frequency.exponentialRampToValueAtTime(Math.max(40, freq * 0.45), now + delay + dur);
        gain.gain.setValueAtTime(gainVal, now + delay);
        gain.gain.exponentialRampToValueAtTime(0.001, now + delay + dur);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + delay);
        osc.stop(now + delay + dur + 0.01);
      };
      if (kind === "move") {
        playTone(190, 0.065, 0, 0.22);
        playTone(410, 0.035, 0, 0.12);
      } else if (kind === "capture") {
        playTone(260, 0.08, 0, 0.28);
        playTone(620, 0.055, 0.008, 0.18);
      } else if (kind === "castle") {
        playTone(180, 0.055, 0, 0.2);
        playTone(235, 0.065, 0.07, 0.2);
      } else if (kind === "check") {
        playTone(230, 0.06, 0, 0.22);
        playTone(880, 0.14, 0.01, 0.18, "sine");
      } else if (kind === "gameover") {
        playTone(523.25, 0.22, 0, 0.18, "sine");
        playTone(659.25, 0.24, 0.08, 0.18, "sine");
        playTone(783.99, 0.28, 0.16, 0.2, "sine");
      }
    } catch {}
  }

  // ---------------- SCULPTED SVG PIECES ----------------
  function renderPieceSvg(piece, style) {
    if (settings.blindfold || !piece || piece === ".") return "";
    const white = isWhitePiece(piece);
    const kind = piece.toLowerCase();

    if (style === "Classic Unicode") {
      const map = { k: "♚", q: "♛", r: "♜", b: "♝", n: "♞", p: "♟" };
      const col = white ? "#FFF8E7" : "#181B22";
      const stroke = white ? "#2A1F16" : "#CBD5E1";
      return `<div class="piece-unicode" style="color:${col};-webkit-text-stroke:1.4px ${stroke};text-shadow:0 2px 4px rgba(0,0,0,0.45);">${map[kind]}</div>`;
    }

    const pal = white
      ? { fill: "#FFF8E7", shade: "#DEC597", hi: "#FFFFFF", out: "#2A1F16", det: "#6A5033", gem: "#D97706" }
      : { fill: "#272A34", shade: "#161820", hi: "#64748B", out: "#0A0C10", det: "#CBD5E1", gem: "#F59E0B" };

    const plinth = (hw, nw) => `
      <ellipse cx="50" cy="87" rx="${hw * 32}" ry="4.5" fill="rgba(0,0,0,0.28)"/>
      <polygon points="${50 - hw * 30},84 ${50 + hw * 30},84 ${50 + (hw - 0.05) * 30},76 ${50 - (hw - 0.05) * 30},76" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.4" stroke-linejoin="round"/>
      <polygon points="${50 - (nw + 0.04) * 30},76 ${50 + (nw + 0.04) * 30},76 ${50 + nw * 30},70 ${50 - nw * 30},70" fill="${white ? pal.shade : pal.fill}" stroke="${pal.out}" stroke-width="2.2" stroke-linejoin="round"/>
    `;

    let inner = "";
    if (kind === "p") {
      inner = `
        ${plinth(0.56, 0.42)}
        <path d="M 38 70 Q 43 56 44 45 L 56 45 Q 57 56 62 70 Z" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.4" stroke-linejoin="round"/>
        <ellipse cx="50" cy="43" rx="8.5" ry="2.6" fill="${white ? pal.shade : pal.fill}" stroke="${pal.out}" stroke-width="2"/>
        <circle cx="50" cy="31" r="10.5" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.4"/>
        <ellipse cx="46.5" cy="27.5" rx="3" ry="2.2" fill="${pal.hi}"/>
      `;
    } else if (kind === "r") {
      inner = `
        ${plinth(0.62, 0.47)}
        <polygon points="36,70 64,70 61,39 39,39" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.4" stroke-linejoin="round"/>
        <polygon points="52,69 62.5,69 59.8,40 52,40" fill="${pal.shade}"/>
        <line x1="42" y1="66" x2="43.5" y2="43" stroke="${pal.hi}" stroke-width="1.8" stroke-linecap="round"/>
        <polygon points="33,39 67,39 67,22 60,22 60,29 54,29 54,22 46,22 46,29 40,29 40,22 33,22" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.4" stroke-linejoin="round"/>
        <line x1="36" y1="36.5" x2="64" y2="36.5" stroke="${pal.det}" stroke-width="1.8"/>
      `;
    } else if (kind === "b") {
      inner = `
        ${plinth(0.60, 0.46)}
        <path d="M 38 70 C 37 56 36 45 41 35 C 44 29 47 26 50 24 C 53 26 56 29 59 35 C 64 45 63 56 62 70 Z" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.4" stroke-linejoin="round"/>
        <path d="M 51 69 C 56 60 58 46 54 31 L 50 26 C 53 38 52 55 51 69 Z" fill="${pal.shade}"/>
        <ellipse cx="50" cy="56" rx="9" ry="2.5" fill="${white ? pal.shade : pal.fill}" stroke="${pal.out}" stroke-width="2"/>
        <line x1="44" y1="45" x2="55" y2="34" stroke="${pal.det}" stroke-width="2.4" stroke-linecap="round"/>
        <circle cx="50" cy="20.5" r="4.6" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.2"/>
      `;
    } else if (kind === "n") {
      inner = `
        ${plinth(0.62, 0.48)}
        <path d="M 37 70 L 65 70 C 66 54 64 38 58 26 L 54 18 L 49 25 L 44 19 L 42 27 C 34 33 27 40 25 45 L 29 49 C 35 48 40 46 46 50 L 38 59 Z" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.4" stroke-linejoin="round"/>
        <path d="M 55 68 L 63 68 C 64 53 62 39 56 28 L 52 31 C 56 42 56 56 55 68 Z" fill="${pal.shade}"/>
        <circle cx="40.5" cy="36" r="2.5" fill="${white ? pal.out : "#E2E8F0"}"/>
        <circle cx="29.5" cy="44" r="1.4" fill="${pal.det}"/>
        <path d="M 52 30 Q 59 42 58 60" fill="none" stroke="${pal.hi}" stroke-width="1.6" stroke-linecap="round"/>
      `;
    } else if (kind === "q") {
      inner = `
        ${plinth(0.64, 0.50)}
        <polygon points="35,70 65,70 73,36 60,48 62,28 53,46 50,24 47,46 38,28 40,48 27,36" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.3" stroke-linejoin="round"/>
        <polygon points="51,69 63.5,69 70,39 59,49 51,51" fill="${pal.shade}"/>
        <line x1="36" y1="64" x2="64" y2="64" stroke="${pal.det}" stroke-width="1.8"/>
        <circle cx="50" cy="59" r="2.6" fill="${pal.gem}" stroke="${pal.out}" stroke-width="1.2"/>
        ${[[27,34],[38,26],[50,22],[62,26],[73,34]].map(([px, py]) => `<circle cx="${px}" cy="${py}" r="3.4" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2"/>`).join("")}
      `;
    } else if (kind === "k") {
      inner = `
        ${plinth(0.64, 0.50)}
        <rect x="47.2" y="16" width="5.6" height="20" rx="1.4" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.1"/>
        <rect x="41" y="21.5" width="18" height="5.2" rx="1.4" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.1"/>
        <path d="M 35 70 L 65 70 L 71 45 C 70 36 62 32 54 41 L 50 36 L 46 41 C 38 32 30 36 29 45 Z" fill="${pal.fill}" stroke="${pal.out}" stroke-width="2.4" stroke-linejoin="round"/>
        <path d="M 51 69 L 63.5 69 L 69 46 C 68 38 61 35 54 42 L 51 44 Z" fill="${pal.shade}"/>
        <line x1="50" y1="68" x2="50" y2="40" stroke="${pal.det}" stroke-width="1.8"/>
        <line x1="36" y1="64" x2="64" y2="64" stroke="${pal.det}" stroke-width="1.8"/>
      `;
    }

    if (style === "Modern Minimal") {
      return `<svg class="piece-svg" viewBox="0 0 100 100">
        <circle cx="51" cy="52" r="39" fill="rgba(0,0,0,0.34)"/>
        <circle cx="50" cy="50" r="39" fill="${pal.fill}" stroke="${pal.out}" stroke-width="4"/>
        <circle cx="50" cy="50" r="31" fill="none" stroke="${pal.det}" stroke-width="1.6" opacity="0.65"/>
        <g transform="translate(15,15) scale(0.70)">${inner}</g>
      </svg>`;
    }

    if (style === "3D Sculpted") {
      const pedCol = white ? "#B89A6C" : "#111319";
      return `<svg class="piece-svg" viewBox="0 0 100 100" style="filter:drop-shadow(1.5px 4px 2.2px rgba(0,0,0,0.48));">
        <ellipse cx="52" cy="87" rx="28" ry="6.2" fill="rgba(0,0,0,0.42)"/>
        <ellipse cx="50" cy="83.5" rx="25" ry="5.5" fill="${pedCol}" stroke="${pal.out}" stroke-width="2.1"/>
        <g transform="translate(0,-5.5) scale(1.02)">${inner}</g>
      </svg>`;
    }

    return `<svg class="piece-svg" viewBox="0 0 100 100">${inner}</svg>`;
  }

  // ---------------- AI WORKER BRIDGE ----------------
  let worker = null;
  let workerReqId = 0;
  const workerPending = new Map();
  const fallbackSearch = new SearchEngine();

  try {
    worker = new Worker("./ai_worker.js");
    worker.onmessage = (ev) => {
      const { id, ok, result, error } = ev.data || {};
      const cb = workerPending.get(id);
      if (!cb) return;
      workerPending.delete(id);
      if (ok) cb.resolve(result);
      else cb.reject(new Error(error || "Worker error"));
    };
    worker.onerror = () => { worker = null; };
  } catch {
    worker = null;
  }

  function runWorker(action, payload) {
    if (!worker) {
      if (action === "BEST_MOVE") {
        return Promise.resolve(fallbackSearch.searchBestMove(payload.fen, payload.depth, payload.timeLimitMs, payload.useBook));
      }
      if (action === "MULTI_PV") {
        return Promise.resolve(fallbackSearch.multiPv(payload.fen, payload.count, payload.depth, payload.timeLimitMs));
      }
      const g = new ChessGame(payload.fen);
      return Promise.resolve({ cp: g.evaluateWhiteCp() });
    }
    return new Promise((resolve, reject) => {
      const id = ++workerReqId;
      workerPending.set(id, { resolve, reject });
      worker.postMessage({ id, action, ...payload });
    });
  }

  // ---------------- GAME STATE ----------------
  let game = new ChessGame();
  let initialFen = STANDARD_START_FEN;
  let gameMode = "PvAI"; // PvAI | PvP | WIFI | AIvAI | Puzzle
  let humanColor = "WHITE";
  let flipped = false;
  let selectedSq = null;
  let legalObjsCache = [];
  let moveHistory = [];
  let sanHistory = [];
  let capturedPieces = [];
  let positionTimeline = []; // [{fen, lastMove, evalCp, captured}]
  let viewIndex = 0;
  let liveStatus = "NORMAL";
  let lastMoveUci = "";
  let hintArrows = [];
  let liveEvalCp = 0;
  let aiThinking = false;

  // Clocks
  let whiteClock = null;
  let blackClock = null;
  let clockInc = 0;
  let clockTimer = null;

  // AI vs AI Pause & What-If Snapshot
  let aiVsAiPaused = false;
  let aiVsAiWhatIf = false;
  let aiVsAiSnapshot = null;

  // Auto Replay
  let autoReplayTimer = null;

  // Wi-Fi 1v1 Room State
  let wifiRoomCode = "";
  let wifiMyColor = "WHITE";
  let wifiMyRole = "HOST";
  let wifiPeerName = "Peer";
  let wifiPollTimer = null;
  let wifiLastCount = 0;
  let wifiLastEventSeq = 0;
  let wifiPingMs = null;
  let wifiChatMessages = [];

  // Training State
  let trainCategory = "Tactics";
  let trainIndex = 0;
  let activePuzzle = null;
  let puzzleStepIdx = 0;
  let rushActive = false;
  let rushScore = 0;
  let rushStrikes = 0;
  let rushEndsAt = 0;
  let rushTimer = null;
  let coordTargetSq = "";
  let coordScore = 0;
  let coordEndsAt = 0;
  let coordTimer = null;
  let coordFlashSq = "";

  // Pending Promotion
  let pendingPromo = null;

  // ---------------- THEME APPLICATION ----------------
  function applyThemes() {
    const ui = UI_THEMES[settings.uiTheme] || UI_THEMES["Obsidian Emerald"];
    const bd = BOARD_THEMES[settings.boardTheme] || BOARD_THEMES["Classic Green"];
    const root = document.documentElement.style;
    root.setProperty("--bg", ui.bg);
    root.setProperty("--surface", ui.surface);
    root.setProperty("--card", ui.card);
    root.setProperty("--border", ui.border);
    root.setProperty("--text", ui.text);
    root.setProperty("--muted", ui.muted);
    root.setProperty("--accent", ui.accent);
    root.setProperty("--accent-soft", ui.accentSoft);
    root.setProperty("--btn", ui.btn);
    root.setProperty("--sq-light", bd.light);
    root.setProperty("--sq-dark", bd.dark);
    root.setProperty("--sq-sel", bd.selected);
    root.setProperty("--sq-last-light", bd.lastLight);
    root.setProperty("--sq-last-dark", bd.lastDark);
    root.setProperty("--sq-check", bd.check);
    root.setProperty("--dot-light", bd.dotLight);
    root.setProperty("--dot-dark", bd.dotDark);
    document.getElementById("evalBarWrap").classList.toggle("hidden", !settings.showEvalBar);
    const stage = document.querySelector(".board-stage");
    if (stage) stage.classList.toggle("mode-3d", !!settings.board3d);
    const btn3d = document.getElementById("btnToggle3dHeader");
    if (btn3d) btn3d.classList.toggle("active-3d", !!settings.board3d);
  }

  // ---------------- HELPERS ----------------
  function isGameOverStatus(st) {
    return [
      "CHECKMATE",
      "STALEMATE",
      "DRAW_INSUFFICIENT_MATERIAL",
      "DRAW_FIFTY_MOVE",
      "DRAW_THREEFOLD_REPETITION",
      "DRAW_AGREED",
      "RESIGNED_WHITE",
      "RESIGNED_BLACK",
      "TIMEOUT_WHITE",
      "TIMEOUT_BLACK",
    ].includes(st);
  }

  function formatClock(secs) {
    if (secs === null || secs === undefined) return "∞";
    const s = Math.max(0, Math.ceil(secs));
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${String(m).padStart(2, "0")}:${String(r).padStart(2, "0")}`;
  }

  function updateSavedCount() {
    document.getElementById("savedCountBadge").textContent = String(loadSavedGames().length);
  }

  function resetTimeline() {
    positionTimeline = [{
      fen: game.getFen(),
      lastMove: "",
      evalCp: game.evaluateWhiteCp(),
      captured: [],
    }];
    viewIndex = 0;
  }

  function isViewingHistory() {
    return viewIndex < positionTimeline.length - 1;
  }

  function initClocks() {
    const spec = TIME_CONTROLS[settings.timeControl];
    if (!spec) {
      whiteClock = null; blackClock = null; clockInc = 0;
    } else {
      whiteClock = spec[0];
      blackClock = spec[0];
      clockInc = spec[1];
    }
    startClockTicker();
    renderClocks();
  }

  function startClockTicker() {
    if (clockTimer) clearInterval(clockTimer);
    clockTimer = setInterval(() => {
      if (whiteClock === null || isGameOverStatus(liveStatus) || gameMode === "Puzzle") return;
      if (gameMode === "AIvAI" && aiVsAiPaused && !aiVsAiWhatIf) return;
      if (moveHistory.length === 0) return;
      if (game.turn === "w") {
        whiteClock = Math.max(0, whiteClock - 0.5);
        if (whiteClock <= 0) handleTimeout("WHITE");
      } else {
        blackClock = Math.max(0, blackClock - 0.5);
        if (blackClock <= 0) handleTimeout("BLACK");
      }
      renderClocks();
    }, 500);
  }

  function handleTimeout(side) {
    liveStatus = side === "WHITE" ? "TIMEOUT_WHITE" : "TIMEOUT_BLACK";
    playWoodSound("gameover");
    recordCompletedIfNeeded();
    renderAll();
  }

  function canHumanInteract() {
    if (aiThinking || isGameOverStatus(liveStatus) || isViewingHistory()) return false;
    if (gameMode === "AIvAI") return aiVsAiPaused && aiVsAiWhatIf;
    if (gameMode === "PvP") return true;
    if (gameMode === "Puzzle") return trainCategory !== "Coord";
    if (gameMode === "WIFI") {
      if (!wifiRoomCode) return false;
      const turnColor = game.turn === "w" ? "WHITE" : "BLACK";
      return turnColor === wifiMyColor;
    }
    const turnColor = game.turn === "w" ? "WHITE" : "BLACK";
    return turnColor === humanColor;
  }

  function shouldAiMove() {
    if (isGameOverStatus(liveStatus) || isViewingHistory()) return false;
    if (gameMode === "AIvAI") return !aiVsAiPaused && !aiVsAiWhatIf;
    if (gameMode === "PvAI") {
      const turnColor = game.turn === "w" ? "WHITE" : "BLACK";
      return turnColor !== humanColor;
    }
    return false;
  }

  // ---------------- MOVE EXECUTION ----------------
  function executeMoveUci(uci, opts = {}) {
    const beforeBoard = game.board.map((r) => [...r]);
    const legalObjs = game.getLegalMoveObjects();
    const moveObj = game.makeUciMove(uci);
    if (!moveObj) return false;

    const normUci = game.moveToUci(moveObj);
    const nextLegal = game.getLegalMoveObjects();
    liveStatus = game.getStatus(nextLegal.length);

    // Format SAN using pre-move board snapshot
    const tempGame = new ChessGame();
    tempGame.board = beforeBoard;
    const san = tempGame.formatSan(legalObjs, moveObj, liveStatus);

    // Track captured piece
    if (!moveObj.castle) {
      const cap = moveObj.ep
        ? (isWhitePiece(beforeBoard[moveObj.sr][moveObj.sc]) ? "p" : "P")
        : beforeBoard[moveObj.er][moveObj.ec];
      if (cap !== ".") capturedPieces.push(cap);
    }

    // Increment clock of side that just moved
    if (whiteClock !== null && !opts.skipClockInc) {
      if (game.turn === "b") whiteClock += clockInc;
      else blackClock += clockInc;
    }

    moveHistory.push(normUci);
    sanHistory.push(san);
    lastMoveUci = normUci;
    selectedSq = null;
    hintArrows = [];

    liveEvalCp = game.evaluateWhiteCp();
    positionTimeline.push({
      fen: game.getFen(),
      lastMove: normUci,
      evalCp: liveEvalCp,
      captured: [...capturedPieces],
    });
    viewIndex = positionTimeline.length - 1;

    if (isGameOverStatus(liveStatus)) {
      playWoodSound("gameover");
      if (!opts.skipSave) recordCompletedIfNeeded();
    } else if (liveStatus === "CHECK") {
      playWoodSound("check");
    } else if (moveObj.castle) {
      playWoodSound("castle");
    } else if (capturedPieces.length > positionTimeline[viewIndex - 1].captured.length) {
      playWoodSound("capture");
    } else {
      playWoodSound("move");
    }

    if (gameMode === "PvP" && settings.autoFlipPvp && !isGameOverStatus(liveStatus)) {
      flipped = game.turn === "b";
    }

    if (gameMode === "WIFI" && wifiRoomCode && !opts.fromRemote) {
      sendWifiMove(normUci, game.getFen(), san);
    }

    renderAll();

    // Update live eval asynchronously cleanly
    if (!isGameOverStatus(liveStatus) && gameMode !== "Puzzle") {
      const snapIdx = viewIndex;
      runWorker("EVAL", { fen: game.getFen() }).then((res) => {
        if (snapIdx === viewIndex && res && typeof res.cp === "number") {
          liveEvalCp = res.cp;
          positionTimeline[snapIdx].evalCp = res.cp;
          renderEvalUi();
        }
      }).catch(() => {});
    }

    if (gameMode === "Puzzle") {
      handlePuzzleMoveFeedback(normUci);
    } else if (shouldAiMove()) {
      scheduleAiMove();
    }
    return true;
  }

  function recordCompletedIfNeeded() {
    if (gameMode === "Puzzle" || moveHistory.length === 0) return;
    let resStr = "1/2-1/2";
    if (liveStatus === "CHECKMATE") resStr = game.turn === "b" ? "1-0" : "0-1";
    else if (liveStatus === "RESIGNED_WHITE" || liveStatus === "TIMEOUT_WHITE") resStr = "0-1";
    else if (liveStatus === "RESIGNED_BLACK" || liveStatus === "TIMEOUT_BLACK") resStr = "1-0";

    let eloInfo = null;
    if (gameMode === "PvAI") {
      const score = resStr === "1/2-1/2"
        ? 0.5
        : ((humanColor === "WHITE" && resStr === "1-0") || (humanColor === "BLACK" && resStr === "0-1") ? 1.0 : 0.0);
      const cfg = DIFFICULTY_CFG[settings.difficulty] || DIFFICULTY_CFG["Medium (Depth 4)"];
      eloInfo = computeEloUpdate(settings.eloRating || 1200, cfg.elo || 1450, score);
      settings.eloRating = eloInfo.newElo;
      settings.eloPeak = Math.max(settings.eloPeak || 1200, eloInfo.newElo);
      saveSettings();
      const sign = eloInfo.delta >= 0 ? "+" : "";
      document.getElementById("evalReadout").textContent = `Elo ${eloInfo.newElo} (${sign}${eloInfo.delta})`;
    }

    saveCompletedGame({
      date: new Date().toISOString().slice(0, 16).replace("T", " "),
      mode: gameMode,
      result: resStr,
      opening: detectOpeningName(moveHistory, initialFen),
      moves: sanHistory.length,
      san: sanHistory.join(" "),
      fen: game.getFen(),
      humanColor,
      eloAfter: eloInfo ? eloInfo.newElo : undefined,
      opponentBot: gameMode === "PvAI" ? settings.difficulty : undefined,
    });
  }

  function scheduleAiMove() {
    if (aiThinking || !shouldAiMove()) return;
    aiThinking = true;
    renderStatus();
    const cfg = DIFFICULTY_CFG[settings.difficulty] || DIFFICULTY_CFG["Medium (Depth 4)"];
    const startTurn = game.turn;
    const startFen = game.getFen();
    const delayMs = gameMode === "AIvAI" ? 420 : 180;

    setTimeout(() => {
      if (!shouldAiMove() || game.getFen() !== startFen) {
        aiThinking = false;
        renderStatus();
        return;
      }
      runWorker("BEST_MOVE", {
        fen: startFen,
        depth: cfg.depth,
        timeLimitMs: cfg.ms,
        useBook: !game.isChess960,
        style: gameMode === "PvAI" ? (cfg.style || "balanced") : "balanced",
        blunderRate: gameMode === "PvAI" ? (cfg.blunderRate || 0) : 0,
      })
        .then((res) => {
          aiThinking = false;
          if (!shouldAiMove() || game.getFen() !== startFen || game.turn !== startTurn) {
            renderStatus();
            return;
          }
          if (res && res.move) {
            executeMoveUci(res.move);
          } else {
            renderStatus();
          }
        })
        .catch(() => {
          aiThinking = false;
          renderStatus();
        });
    }, delayMs);
  }

  // ---------------- AI vs AI PAUSE / WHAT-IF / ORIGINAL ----------------
  function cloneSnapshot() {
    return {
      fen: game.getFen(),
      moveHistory: [...moveHistory],
      sanHistory: [...sanHistory],
      capturedPieces: [...capturedPieces],
      timeline: positionTimeline.map((x) => ({ ...x, captured: [...x.captured] })),
      viewIndex,
      liveStatus,
      lastMoveUci,
      liveEvalCp,
      whiteClock,
      blackClock,
    };
  }

  function restoreSnapshot(snap) {
    if (!snap) return;
    game.setFen(snap.fen);
    moveHistory = [...snap.moveHistory];
    sanHistory = [...snap.sanHistory];
    capturedPieces = [...snap.capturedPieces];
    positionTimeline = snap.timeline.map((x) => ({ ...x, captured: [...x.captured] }));
    viewIndex = snap.viewIndex;
    liveStatus = snap.liveStatus;
    lastMoveUci = snap.lastMoveUci;
    liveEvalCp = snap.liveEvalCp;
    whiteClock = snap.whiteClock;
    blackClock = snap.blackClock;
    selectedSq = null;
    hintArrows = [];
  }

  function updateAiVsAiButtons() {
    const bar = document.getElementById("aiVsAiBar");
    bar.classList.toggle("visible", gameMode === "AIvAI");
    const btnPause = document.getElementById("btnAiPause");
    const btnWhatIf = document.getElementById("btnWhatIf");
    const btnRet = document.getElementById("btnReturnOriginal");

    btnPause.textContent = aiVsAiPaused ? "▶ Resume AI" : "⏸ Pause AI";
    btnPause.disabled = isGameOverStatus(liveStatus);
    btnWhatIf.disabled = !aiVsAiPaused || aiVsAiWhatIf;
    btnWhatIf.textContent = aiVsAiWhatIf ? "🌿 What-If Active" : "🌿 Play What-If";
    btnRet.disabled = !aiVsAiSnapshot;
  }

  // ---------------- TRAINING SUITE ----------------
  function stopRushTimer() {
    if (rushTimer) { clearInterval(rushTimer); rushTimer = null; }
  }

  function getTrainingDeck(category) {
    if (category === "Endgames") return ENDGAME_DRILLS;
    if (category === "Openings") return OPENING_DRILLS;
    if (category === "Puzzle Rush" || category === "Survival") {
      const rank = { Easy: 0, Medium: 1, Hard: 2 };
      return [...PUZZLES, ...ENDGAME_DRILLS].sort(
        (a, b) => (rank[a.difficulty] ?? 1) - (rank[b.difficulty] ?? 1)
      );
    }
    return PUZZLES;
  }

  function finishRushSession(reason) {
    stopRushTimer();
    rushActive = false;
    if (trainCategory === "Puzzle Rush") {
      settings.puzzleRushBest = Math.max(settings.puzzleRushBest || 0, rushScore);
    } else if (trainCategory === "Survival") {
      settings.puzzleSurvivalBest = Math.max(settings.puzzleSurvivalBest || 0, rushScore);
    }
    saveSettings();
    updateTrainingStatsUi();
    const bestVal = trainCategory === "Puzzle Rush" ? settings.puzzleRushBest : settings.puzzleSurvivalBest;
    updateTrainingCard(`🏁 <strong>${trainCategory} Over</strong> (${reason}) — Score: <strong>${rushScore}</strong> (Best: <strong>${bestVal}</strong>). Tap <strong>▶ Start / Retry</strong>!`);
    playWoodSound("gameover");
  }

  function updateRushBanner(extra = "") {
    if (gameMode !== "Puzzle" || !rushActive) return;
    const lives = "❤️".repeat(Math.max(0, 3 - rushStrikes)) + "🖤".repeat(Math.min(3, rushStrikes));
    if (trainCategory === "Puzzle Rush") {
      const rem = Math.max(0, Math.ceil((rushEndsAt - Date.now()) / 1000));
      if (rem <= 0) {
        finishRushSession("Time's Up!");
        return;
      }
      const m = Math.floor(rem / 60);
      const s = String(rem % 60).padStart(2, "0");
      updateTrainingCard(`🔥 Rush <strong>${rushScore}</strong> · ⏱ <strong>${m}:${s}</strong> · ${lives}${extra ? "<br>" + extra : ""}`);
    } else if (trainCategory === "Survival") {
      updateTrainingCard(`❤️ Survival <strong>${rushScore}</strong> · ${lives}${extra ? "<br>" + extra : ""}`);
    }
  }

  function startTrainingItem(idx = trainIndex, opts = {}) {
    stopCoordTimer();
    hintArrows = [];
    selectedSq = null;
    if (trainCategory === "Coord") {
      stopRushTimer();
      rushActive = false;
      game.setFen(STANDARD_START_FEN);
      initialFen = STANDARD_START_FEN;
      moveHistory = []; sanHistory = []; capturedPieces = [];
      resetTimeline();
      coordScore = 0;
      coordEndsAt = Date.now() + 60000;
      nextCoordTarget();
      coordTimer = setInterval(updateCoordUi, 250);
      renderAll();
      return;
    }

    const isRushMode = trainCategory === "Puzzle Rush" || trainCategory === "Survival";
    if (isRushMode && !opts.continueRush) {
      stopRushTimer();
      rushActive = true;
      rushScore = 0;
      rushStrikes = 0;
      rushEndsAt = Date.now() + 180000;
      if (trainCategory === "Puzzle Rush") {
        rushTimer = setInterval(() => updateRushBanner(), 500);
      }
    } else if (!isRushMode) {
      stopRushTimer();
      rushActive = false;
    }

    const deck = getTrainingDeck(trainCategory);
    trainIndex = ((idx % deck.length) + deck.length) % deck.length;
    activePuzzle = deck[trainIndex];
    puzzleStepIdx = 0;
    initialFen = activePuzzle.fen;
    game.setFen(activePuzzle.fen);
    flipped = game.turn === "b";
    moveHistory = []; sanHistory = []; capturedPieces = [];
    liveStatus = game.getStatus();
    lastMoveUci = "";
    resetTimeline();
    const promptLine = `<strong>${activePuzzle.title}</strong> (${activePuzzle.difficulty}) — Play for <strong>${game.turn === "w" ? "White" : "Black"}</strong>`;
    if (isRushMode && rushActive) updateRushBanner(promptLine);
    else updateTrainingCard(`${promptLine} (${activePuzzle.theme}).`);
    renderAll();
  }

  function handlePuzzleMoveFeedback(playedUci) {
    if (!activePuzzle) return;
    const isRushMode = (trainCategory === "Puzzle Rush" || trainCategory === "Survival") && rushActive;
    const expected = activePuzzle.moves[puzzleStepIdx];
    if (playedUci.slice(0, expected.length) === expected) {
      puzzleStepIdx++;
      if (puzzleStepIdx >= activePuzzle.moves.length) {
        settings.puzzleSolved++;
        settings.puzzleStreak++;
        settings.puzzleBestStreak = Math.max(settings.puzzleBestStreak, settings.puzzleStreak);
        if (isRushMode) {
          rushScore++;
          if (trainCategory === "Puzzle Rush") settings.puzzleRushBest = Math.max(settings.puzzleRushBest || 0, rushScore);
          else settings.puzzleSurvivalBest = Math.max(settings.puzzleSurvivalBest || 0, rushScore);
        }
        saveSettings();
        updateTrainingStatsUi();
        if (isRushMode) {
          updateRushBanner(`✅ Solved <strong>${activePuzzle.title}</strong>!`);
          setTimeout(() => {
            if (gameMode === "Puzzle" && rushActive) startTrainingItem(trainIndex + 1, { continueRush: true });
          }, 420);
        } else {
          updateTrainingCard(`✅ <strong>Solved!</strong> ${activePuzzle.title} complete! Tap <strong>Next ▶</strong> for the next challenge.`);
        }
        return;
      }
      // Opponent reply move
      const reply = activePuzzle.moves[puzzleStepIdx];
      puzzleStepIdx++;
      updateTrainingCard(`👍 Good move! Opponent replies... find the follow-up.`);
      setTimeout(() => {
        if (gameMode === "Puzzle" && activePuzzle) {
          // Execute reply cleanly without triggering feedback loop twice
          const beforeB = game.board.map((r) => [...r]);
          const legal = game.getLegalMoveObjects();
          const mv = game.makeUciMove(reply);
          if (mv) {
            const tmp = new ChessGame(); tmp.board = beforeB;
            liveStatus = game.getStatus();
            moveHistory.push(reply);
            sanHistory.push(tmp.formatSan(legal, mv, liveStatus));
            lastMoveUci = reply;
            positionTimeline.push({ fen: game.getFen(), lastMove: reply, evalCp: game.evaluateWhiteCp(), captured: [...capturedPieces] });
            viewIndex = positionTimeline.length - 1;
            playWoodSound("move");
            if (puzzleStepIdx >= activePuzzle.moves.length) {
              settings.puzzleSolved++;
              settings.puzzleStreak++;
              settings.puzzleBestStreak = Math.max(settings.puzzleBestStreak, settings.puzzleStreak);
              if (isRushMode) {
                rushScore++;
                if (trainCategory === "Puzzle Rush") settings.puzzleRushBest = Math.max(settings.puzzleRushBest || 0, rushScore);
                else settings.puzzleSurvivalBest = Math.max(settings.puzzleSurvivalBest || 0, rushScore);
              }
              saveSettings();
              updateTrainingStatsUi();
              if (isRushMode) {
                updateRushBanner(`✅ Solved!`);
                setTimeout(() => {
                  if (gameMode === "Puzzle" && rushActive) startTrainingItem(trainIndex + 1, { continueRush: true });
                }, 420);
              } else {
                updateTrainingCard(`✅ <strong>Solved!</strong> Tap <strong>Next ▶</strong>.`);
              }
            } else {
              updateTrainingCard(`Your turn — find the winning continuation!`);
            }
            renderAll();
          }
        }
      }, 420);
    } else {
      settings.puzzleStreak = 0;
      if (isRushMode) {
        rushStrikes++;
        if (rushStrikes >= 3) {
          finishRushSession("3 Strikes Used!");
          return;
        }
        updateRushBanner(`❌ Wrong! ${3 - rushStrikes} lives left.`);
        setTimeout(() => {
          if (gameMode === "Puzzle" && rushActive) startTrainingItem(trainIndex + 1, { continueRush: true });
        }, 420);
        return;
      }
      saveSettings();
      updateTrainingStatsUi();
      updateTrainingCard(`❌ Not quite! Tap <strong>◀ Back</strong> or <strong>▶ Start / Retry</strong> and try again.`);
    }
  }

  function stopCoordTimer() {
    if (coordTimer) { clearInterval(coordTimer); coordTimer = null; }
  }

  function nextCoordTarget() {
    const files = "abcdefgh";
    let sq = "";
    do {
      sq = files[Math.floor(Math.random() * 8)] + (1 + Math.floor(Math.random() * 8));
    } while (sq === coordTargetSq);
    coordTargetSq = sq;
    updateCoordUi();
  }

  function updateCoordUi() {
    if (gameMode !== "Puzzle" || trainCategory !== "Coord") return;
    const rem = Math.max(0, Math.ceil((coordEndsAt - Date.now()) / 1000));
    if (rem <= 0) {
      stopCoordTimer();
      updateTrainingCard(`⏱️ <strong>Time's up!</strong> Score: <strong>${coordScore}</strong> squares in 60s. Tap <strong>▶ Start / Retry</strong> to beat it!`);
      return;
    }
    updateTrainingCard(`🎯 Tap square: <strong style="font-size:1.15rem;color:var(--accent-soft);">${coordTargetSq.toUpperCase()}</strong> &nbsp;|&nbsp; Score: <strong>${coordScore}</strong> &nbsp;|&nbsp; ${rem}s`);
  }

  function updateTrainingCard(html) {
    document.getElementById("trainCard").innerHTML = html;
  }

  function updateTrainingStatsUi() {
    document.getElementById("trainStats").textContent =
      `Solved: ${settings.puzzleSolved} | Streak: ${settings.puzzleStreak} | Rush: ${settings.puzzleRushBest || 0} | Surv: ${settings.puzzleSurvivalBest || 0}`;
  }

  // ---------------- WI-FI / HOTSPOT & CROSS-DEVICE RELAY ----------------
  function stopWifiPolling() {
    if (wifiPollTimer) { clearInterval(wifiPollTimer); wifiPollTimer = null; }
  }

  function getNativeHotspotPlugin() {
    return (window.Capacitor && window.Capacitor.Plugins && window.Capacitor.Plugins.GambitHotspot) || null;
  }

  let activeNativeServerUrl = "";

  function getWifiApiBase() {
    const inp = document.getElementById("wifiServerUrl");
    let raw = (inp ? inp.value : settings.wifiServerUrl || "").trim().replace(/\/+$/, "");
    if (!raw) return activeNativeServerUrl || ".";
    if (!/^https?:\/\//i.test(raw)) raw = "http://" + raw;
    return raw;
  }

  function syncWifiPrefsFromInputs() {
    const nameEl = document.getElementById("wifiPlayerName");
    const urlEl = document.getElementById("wifiServerUrl");
    if (nameEl) settings.playerName = (nameEl.value || "Mobile").trim().slice(0, 18) || "Mobile";
    if (urlEl) settings.wifiServerUrl = urlEl.value.trim();
    saveSettings();
  }

  function appendWifiChat(sender, text) {
    wifiChatMessages.push({ sender, text });
    if (wifiChatMessages.length > 50) wifiChatMessages.shift();
    const box = document.getElementById("wifiChatLog");
    if (box) {
      box.innerHTML = wifiChatMessages.map((m) => `<div><strong>${m.sender}:</strong> ${m.text.replace(/</g, "&lt;")}</div>`).join("");
      box.scrollTop = box.scrollHeight;
    }
  }

  async function sendWifiEvent(type, extra = {}) {
    if (!wifiRoomCode) return;
    try {
      await fetch(`${getWifiApiBase()}/api/room/event`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: wifiRoomCode, sender: wifiMyRole, type, ...extra }),
      });
    } catch {}
  }

  function applyLocalTakeback() {
    if (moveHistory.length === 0) return;
    const undone = game.undoRaw();
    if (!undone) return;
    moveHistory.pop();
    sanHistory.pop();
    if (positionTimeline.length > 1) positionTimeline.pop();
    const tail = positionTimeline[positionTimeline.length - 1];
    capturedPieces = tail ? [...tail.captured] : [];
    lastMoveUci = tail ? tail.lastMove : "";
    viewIndex = Math.max(0, positionTimeline.length - 1);
    liveStatus = game.getStatus();
    liveEvalCp = tail ? tail.evalCp : game.evaluateWhiteCp();
    selectedSq = null;
    hintArrows = [];
    renderAll();
  }

  async function scanWifiRooms() {
    syncWifiPrefsFromInputs();
    const box = document.getElementById("wifiRoomsBox");
    box.innerHTML = `<div style="font-size:0.76rem;color:var(--muted);">Scanning Hotspot / Wi-Fi for hosts & rooms...</div>`;

    const candidateBases = [];
    const addBase = (u) => {
      const clean = (u || "").trim().replace(/\/+$/, "");
      if (clean && !candidateBases.includes(clean)) candidateBases.push(clean);
    };

    const urlInp = (document.getElementById("wifiServerUrl")?.value || "").trim();
    if (urlInp) addBase(getWifiApiBase());
    if (activeNativeServerUrl) addBase(activeNativeServerUrl);

    const nativePlugin = getNativeHotspotPlugin();
    if (nativePlugin) {
      try {
        const scan = await nativePlugin.scanHosts({ timeoutMs: 1100 });
        for (const h of (scan?.hosts || [])) {
          if (h && h.url) addBase(h.url);
        }
      } catch {}
    } else if (!urlInp) {
      addBase(".");
    }

    const foundRooms = [];
    for (const base of candidateBases) {
      try {
        const resp = await fetch(`${base}/api/room/list`);
        if (!resp.ok) continue;
        const data = await resp.json();
        const rooms = Array.isArray(data.rooms) ? data.rooms : [];
        for (const rm of rooms) foundRooms.push({ ...rm, hostBase: base });
      } catch {}
    }

    if (foundRooms.length === 0) {
      const hint = nativePlugin
        ? (candidateBases.length > 0
            ? `Found host (${candidateBases[0]}), no open rooms yet.`
            : "No Hotspot/Wi-Fi hosts found. Connect to Phone 1's Hotspot first, or type IP:8080 above.")
        : "No open rooms found. Connect to same Wi-Fi/Hotspot and set Host URL if using APK.";
      box.innerHTML = `<div style="font-size:0.76rem;color:var(--muted);">${hint}</div>`;
      return;
    }

    box.innerHTML = foundRooms.map((rm) => `
      <button data-join-code="${rm.code}" data-host-url="${rm.hostBase}" style="text-align:left;background:var(--bg);border:1px solid var(--border);">
        <strong>[${rm.code}]</strong> ${rm.hostName || "Host"} • ${rm.timeControl || "Untimed"} (${rm.guestJoined ? "In Game" : "Open"})
        <div style="font-size:0.68rem;color:var(--muted);">${rm.hostBase === "." ? "Current Server" : rm.hostBase}</div>
      </button>
    `).join("");
    box.querySelectorAll("button[data-join-code]").forEach((btn) => {
      btn.onclick = () => {
        if (btn.dataset.hostUrl && btn.dataset.hostUrl !== ".") {
          document.getElementById("wifiServerUrl").value = btn.dataset.hostUrl;
        }
        document.getElementById("wifiRoomInput").value = btn.dataset.joinCode;
        joinWifiRoom();
      };
    });
  }

  let activeWifiInviteUrl = "";

  function showWifiQrInvite(url, titleText) {
    const box = document.getElementById("wifiQrBox");
    const svgBox = document.getElementById("wifiQrSvg");
    const urlEl = document.getElementById("wifiQrUrl");
    const titleEl = document.getElementById("wifiQrTitle");
    if (!box || !svgBox) return;
    activeWifiInviteUrl = url || "";
    if (!url) {
      box.classList.add("hidden");
      return;
    }
    if (titleEl) titleEl.textContent = titleText || "Scan QR to Join";
    if (urlEl) urlEl.textContent = url;
    if (window.GambitQR && typeof window.GambitQR.renderQrSvg === "function") {
      svgBox.innerHTML = window.GambitQR.renderQrSvg(url, 116);
    }
    box.classList.remove("hidden");
  }

  async function createWifiRoom() {
    syncWifiPrefsFromInputs();
    const nativePlugin = getNativeHotspotPlugin();
    let shareIpsMsg = "";
    let resolvedShareBase = "";
    const explicitUrl = (document.getElementById("wifiServerUrl")?.value || "").trim();

    if (nativePlugin && (!explicitUrl || explicitUrl.includes("127.0.0.1") || explicitUrl.includes("localhost"))) {
      try {
        const srv = await nativePlugin.startServer({ port: 8080 });
        activeNativeServerUrl = `http://127.0.0.1:${srv.port}`;
        const ips = Array.isArray(srv.ips) ? srv.ips : [];
        resolvedShareBase = ips.length ? `http://${ips[0]}:${srv.port}` : (srv.primaryUrl || activeNativeServerUrl);
        shareIpsMsg = `<br>Hotspot/Wi-Fi IP: <strong style="color:var(--accent-soft)">${resolvedShareBase}</strong>`;
      } catch {}
    } else if (explicitUrl) {
      resolvedShareBase = /^https?:\/\//i.test(explicitUrl) ? explicitUrl.replace(/\/+$/, "") : `http://${explicitUrl.replace(/\/+$/, "")}`;
    } else if (window.location && /^https?:/i.test(window.location.protocol)) {
      resolvedShareBase = window.location.origin;
    }

    try {
      const wantColor = document.getElementById("wifiHostColor").value;
      const wantClock = document.getElementById("wifiHostClock").value;
      const resp = await fetch(`${getWifiApiBase()}/api/room/create`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          hostColor: wantColor,
          hostName: settings.playerName,
          timeControl: wantClock,
          fen: STANDARD_START_FEN,
        }),
      });
      if (!resp.ok) throw new Error("Server returned " + resp.status);
      const data = await resp.json();
      wifiRoomCode = data.code;
      wifiMyColor = data.hostColor;
      wifiMyRole = "HOST";
      wifiPeerName = "Waiting...";
      wifiLastCount = 0;
      wifiLastEventSeq = 0;
      wifiChatMessages = [];
      document.getElementById("wifiChatLog").innerHTML = "Waiting for opponent...";
      if (data.timeControl && TIME_CONTROLS[data.timeControl] !== undefined) {
        settings.timeControl = data.timeControl;
        saveSettings();
      }
      flipped = wifiMyColor === "BLACK";
      document.getElementById("wifiRoomInput").value = wifiRoomCode;
      document.getElementById("wifiInfo").innerHTML =
        `🏠 Room <strong style="color:var(--accent-soft)">${wifiRoomCode}</strong> (${data.timeControl}) ready! You are <strong>${wifiMyColor}</strong>.${shareIpsMsg}`;
      if (resolvedShareBase) {
        showWifiQrInvite(`${resolvedShareBase}/?room=${wifiRoomCode}`, `Room ${wifiRoomCode} — Scan QR`);
      }
      startNewGameState({ mode: "WIFI", fen: STANDARD_START_FEN, keepWifi: true });
      startWifiPolling();
    } catch {
      showWifiQrInvite("");
      document.getElementById("wifiInfo").innerHTML =
        `⚠️ Could not start Wi-Fi room. Connect to Hotspot/Wi-Fi and check Host URL.`;
    }
  }

  async function joinWifiRoom() {
    syncWifiPrefsFromInputs();
    const code = (document.getElementById("wifiRoomInput").value || "").trim().toUpperCase();
    if (!code) return;

    const nativePlugin = getNativeHotspotPlugin();
    const explicitUrl = (document.getElementById("wifiServerUrl")?.value || "").trim();
    if (nativePlugin && !explicitUrl && !activeNativeServerUrl) {
      try {
        const scan = await nativePlugin.scanHosts({ timeoutMs: 950 });
        if (scan?.hosts?.length) {
          document.getElementById("wifiServerUrl").value = scan.hosts[0].url;
          syncWifiPrefsFromInputs();
        }
      } catch {}
    }

    try {
      const resp = await fetch(`${getWifiApiBase()}/api/room/join`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code, guestName: settings.playerName }),
      });
      if (!resp.ok) throw new Error("Room not found");
      const data = await resp.json();
      wifiRoomCode = data.code;
      wifiMyColor = data.guestColor;
      wifiMyRole = "GUEST";
      wifiPeerName = data.hostName || "Host";
      wifiLastCount = 0;
      wifiLastEventSeq = Array.isArray(data.events) ? data.events.length : 0;
      wifiChatMessages = [];
      document.getElementById("wifiChatLog").innerHTML = "Connected! Say hi 👋";
      if (data.timeControl && TIME_CONTROLS[data.timeControl] !== undefined) {
        settings.timeControl = data.timeControl;
        saveSettings();
      }
      flipped = wifiMyColor === "BLACK";
      document.getElementById("wifiInfo").innerHTML =
        `🔗 Connected to <strong style="color:var(--accent-soft)">${wifiRoomCode}</strong> vs <strong>${wifiPeerName}</strong> as <strong>${wifiMyColor}</strong>!`;
      startNewGameState({ mode: "WIFI", fen: data.initialFen || data.fen || STANDARD_START_FEN, keepWifi: true });
      if (Array.isArray(data.moves)) {
        for (const m of data.moves) {
          executeMoveUci(m.uci, { fromRemote: true, skipSave: true });
          if (typeof m.wClock === "number" && typeof m.bClock === "number") {
            whiteClock = m.wClock;
            blackClock = m.bClock;
          }
        }
        wifiLastCount = data.moves.length;
        renderClocks();
      }
      startWifiPolling();
    } catch {
      document.getElementById("wifiInfo").innerHTML =
        `⚠️ Could not join room <strong>${code}</strong>. Check Room Code & Relay URL.`;
    }
  }

  async function sendWifiMove(uci, fen, san) {
    try {
      const payload = { code: wifiRoomCode, uci, fen, san };
      if (whiteClock !== null && blackClock !== null) {
        payload.wClock = Math.round(whiteClock * 100) / 100;
        payload.bClock = Math.round(blackClock * 100) / 100;
      }
      await fetch(`${getWifiApiBase()}/api/room/move`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      wifiLastCount = moveHistory.length;
    } catch {}
  }

  function handleRemoteWifiEvent(ev) {
    const t = ev.type;
    if (t === "CHAT" && ev.text) {
      appendWifiChat(ev.from_name || wifiPeerName, ev.text);
      document.getElementById("wifiInfo").innerHTML = `💬 <strong>${ev.from_name || wifiPeerName}:</strong> ${String(ev.text).replace(/</g, "&lt;")}`;
    } else if (t === "RESIGN" && !isGameOverStatus(liveStatus)) {
      liveStatus = ev.side === "WHITE" ? "RESIGNED_WHITE" : "RESIGNED_BLACK";
      playWoodSound("gameover");
      recordCompletedIfNeeded();
      renderStatus();
    } else if (t === "DRAW_OFFER" && !isGameOverStatus(liveStatus)) {
      const ok = window.confirm(`${wifiPeerName} offers a draw. Accept?`);
      sendWifiEvent("DRAW_RESPONSE", { accepted: ok });
      if (ok) {
        liveStatus = "DRAW_AGREED";
        playWoodSound("gameover");
        recordCompletedIfNeeded();
        renderStatus();
      }
    } else if (t === "DRAW_RESPONSE" && ev.accepted && !isGameOverStatus(liveStatus)) {
      liveStatus = "DRAW_AGREED";
      playWoodSound("gameover");
      recordCompletedIfNeeded();
      renderStatus();
    } else if (t === "TAKEBACK_REQ" && !isGameOverStatus(liveStatus)) {
      const ok = window.confirm(`${wifiPeerName} requests a Takeback (undo last move). Accept?`);
      sendWifiEvent(ok ? "TAKEBACK_ACC" : "TAKEBACK_DEC");
      if (ok) applyLocalTakeback();
    } else if (t === "TAKEBACK_ACC" && !isGameOverStatus(liveStatus)) {
      applyLocalTakeback();
    } else if (t === "TAKEBACK_DEC") {
      appendWifiChat("System", "Takeback declined.");
    } else if (t === "REMATCH_REQ") {
      const ok = window.confirm(`${wifiPeerName} wants a Rematch (swapped colors). Accept?`);
      if (ok) sendWifiEvent("REMATCH_ACC", { initialFen: STANDARD_START_FEN });
      if (ok) {
        wifiMyColor = wifiMyColor === "WHITE" ? "BLACK" : "WHITE";
        flipped = wifiMyColor === "BLACK";
        wifiLastCount = 0;
        startNewGameState({ mode: "WIFI", fen: STANDARD_START_FEN, keepWifi: true });
      }
    } else if (t === "REMATCH_ACC") {
      wifiMyColor = wifiMyRole === "HOST" ? (ev.hostColor || (wifiMyColor === "WHITE" ? "BLACK" : "WHITE")) : (ev.guestColor || (wifiMyColor === "WHITE" ? "BLACK" : "WHITE"));
      flipped = wifiMyColor === "BLACK";
      wifiLastCount = 0;
      startNewGameState({ mode: "WIFI", fen: ev.initialFen || STANDARD_START_FEN, keepWifi: true });
    }
  }

  function startWifiPolling() {
    stopWifiPolling();
    wifiPollTimer = setInterval(async () => {
      if (gameMode !== "WIFI" || !wifiRoomCode) return;
      const t0 = performance.now();
      try {
        const resp = await fetch(`${getWifiApiBase()}/api/room/state?code=${encodeURIComponent(wifiRoomCode)}`);
        if (!resp.ok) return;
        const data = await resp.json();
        wifiPingMs = Math.max(1, Math.round(performance.now() - t0));
        if (wifiMyRole === "HOST" && data.guestJoined && data.guestName) {
          wifiPeerName = data.guestName;
        } else if (wifiMyRole === "GUEST" && data.hostName) {
          wifiPeerName = data.hostName;
        }
        if (Array.isArray(data.moves) && data.moves.length > wifiLastCount) {
          for (let i = wifiLastCount; i < data.moves.length; i++) {
            const mv = data.moves[i];
            if (typeof mv.wClock === "number" && typeof mv.bClock === "number") {
              whiteClock = mv.wClock;
              blackClock = mv.bClock;
            }
            if (i >= moveHistory.length) {
              executeMoveUci(mv.uci, { fromRemote: true });
            }
          }
          wifiLastCount = data.moves.length;
        }
        if (Array.isArray(data.events) && data.events.length > wifiLastEventSeq) {
          for (let i = wifiLastEventSeq; i < data.events.length; i++) {
            const ev = data.events[i];
            if (ev.sender !== wifiMyRole) {
              handleRemoteWifiEvent(ev);
            }
          }
          wifiLastEventSeq = data.events.length;
        }
        renderPlayerStrips();
        renderStatus();
      } catch {}
    }, 750);
  }

  // ---------------- GAME RESET ----------------
  function startNewGameState({ mode = gameMode, fen = STANDARD_START_FEN, keepWifi = false } = {}) {
    stopCoordTimer();
    if (autoReplayTimer) { clearInterval(autoReplayTimer); autoReplayTimer = null; }
    aiThinking = false;
    aiVsAiPaused = false;
    aiVsAiWhatIf = false;
    aiVsAiSnapshot = null;

    if (!keepWifi && mode !== "WIFI") {
      stopWifiPolling();
      wifiRoomCode = "";
    }

    gameMode = mode;
    if (settings.playAs === "RANDOM") {
      humanColor = Math.random() < 0.5 ? "WHITE" : "BLACK";
    } else {
      humanColor = settings.playAs;
    }

    initialFen = fen;
    game.setFen(fen);
    moveHistory = [];
    sanHistory = [];
    capturedPieces = [];
    selectedSq = null;
    hintArrows = [];
    lastMoveUci = "";
    liveStatus = game.getStatus();
    liveEvalCp = game.evaluateWhiteCp();
    resetTimeline();

    if (mode === "PvAI") flipped = humanColor === "BLACK";
    else if (mode === "WIFI" && wifiRoomCode) flipped = wifiMyColor === "BLACK";
    else flipped = false;

    initClocks();

    document.querySelectorAll(".mode-tab").forEach((el) => {
      el.classList.toggle("active", el.dataset.mode === gameMode);
    });

    if (gameMode === "Puzzle") {
      startTrainingItem(trainIndex);
      return;
    }

    renderAll();
    if (shouldAiMove()) scheduleAiMove();
  }

  // ---------------- POINTER TAP & DRAG INPUT ----------------
  let dragInfo = null; // { sr, sc, fromSq, legalTargets, ghostEl, startX, startY, moved }

  function getSquareFromPoint(clientX, clientY) {
    if (document.elementFromPoint) {
      const el = document.elementFromPoint(clientX, clientY);
      const sqCell = el && el.closest ? el.closest(".square") : null;
      if (sqCell && sqCell.dataset && sqCell.dataset.sq) {
        return [parseInt(sqCell.dataset.r, 10), parseInt(sqCell.dataset.c, 10), sqCell.dataset.sq];
      }
    }
    const wrap = document.getElementById("boardWrap");
    const rect = wrap.getBoundingClientRect();
    if (clientX < rect.left || clientX > rect.right || clientY < rect.top || clientY > rect.bottom) {
      return null;
    }
    const dispCol = Math.min(7, Math.max(0, Math.floor(((clientX - rect.left) / rect.width) * 8)));
    const dispRow = Math.min(7, Math.max(0, Math.floor(((clientY - rect.top) / rect.height) * 8)));
    const r = flipped ? 7 - dispRow : dispRow;
    const c = flipped ? 7 - dispCol : dispCol;
    return [r, c, rcToSq(r, c)];
  }

  function findMatchingMove(fromSq, toSq) {
    return legalObjsCache.filter((m) => {
      const mFrom = rcToSq(m.sr, m.sc);
      if (mFrom !== fromSq) return false;
      if (m.castle) {
        return toSq === rcToSq(m.er, m.kingDest) || toSq === rcToSq(m.er, m.rookCol) || toSq === rcToSq(m.er, m.ec);
      }
      return rcToSq(m.er, m.ec) === toSq;
    });
  }

  function attemptBoardMove(fromSq, toSq) {
    const candidates = findMatchingMove(fromSq, toSq);
    if (candidates.length === 0) return false;
    if (candidates.length > 1 || candidates[0].promo) {
      showPromoModal(fromSq, toSq);
      return true;
    }
    return executeMoveUci(game.moveToUci(candidates[0]));
  }

  function showPromoModal(fromSq, toSq) {
    pendingPromo = { fromSq, toSq };
    const isW = game.turn === "w";
    const grid = document.getElementById("promoChoices");
    grid.innerHTML = "";
    const labels = { q: "Queen", r: "Rook", b: "Bishop", n: "Knight" };
    for (const pr of ["q", "r", "b", "n"]) {
      const btn = document.createElement("button");
      btn.className = "promo-btn";
      const pieceChar = isW ? pr.toUpperCase() : pr;
      btn.innerHTML = `<div style="width:44px;height:44px;">${renderPieceSvg(pieceChar, settings.pieceStyle)}</div><span>${labels[pr]}</span>`;
      btn.onclick = () => {
        document.getElementById("promoModal").classList.add("hidden");
        const p = pendingPromo;
        pendingPromo = null;
        if (p) executeMoveUci(p.fromSq + p.toSq + pr);
      };
      grid.appendChild(btn);
    }
    document.getElementById("promoModal").classList.remove("hidden");
  }

  function onBoardPointerDown(ev) {
    const sqInfo = getSquareFromPoint(ev.clientX, ev.clientY);
    if (!sqInfo) return;
    const [r, c, sq] = sqInfo;

    // Coordinate Speed Quiz mode
    if (gameMode === "Puzzle" && trainCategory === "Coord") {
      if (Date.now() < coordEndsAt) {
        if (sq === coordTargetSq) {
          coordScore++;
          playWoodSound("capture");
          nextCoordTarget();
        } else {
          coordFlashSq = sq;
          playWoodSound("move");
          setTimeout(() => { coordFlashSq = ""; renderBoard(); }, 220);
        }
        renderBoard();
      }
      return;
    }

    if (!canHumanInteract()) return;

    legalObjsCache = game.getLegalMoveObjects();

    // Check if clicking destination square of already selected piece
    if (selectedSq && selectedSq !== sq) {
      if (attemptBoardMove(selectedSq, sq)) return;
    }

    const piece = game.board[r][c];
    const isMyPiece = piece !== "." && (isWhitePiece(piece) === (game.turn === "w"));
    if (!isMyPiece) {
      selectedSq = null;
      renderBoard();
      return;
    }

    selectedSq = sq;
    renderBoard();

    // Prepare drag ghost
    const ghost = document.createElement("div");
    ghost.className = "drag-ghost";
    ghost.innerHTML = renderPieceSvg(piece, settings.pieceStyle);
    ghost.style.left = ev.clientX + "px";
    ghost.style.top = ev.clientY + "px";
    ghost.style.display = "none";
    document.body.appendChild(ghost);

    dragInfo = {
      sr: r, sc: c, fromSq: sq, ghostEl: ghost,
      startX: ev.clientX, startY: ev.clientY, moved: false,
    };
    ev.currentTarget.setPointerCapture(ev.pointerId);
  }

  function onBoardPointerMove(ev) {
    if (!dragInfo) return;
    const dist = Math.hypot(ev.clientX - dragInfo.startX, ev.clientY - dragInfo.startY);
    if (dist > 6) {
      dragInfo.moved = true;
      dragInfo.ghostEl.style.display = "block";
    }
    if (dragInfo.moved) {
      dragInfo.ghostEl.style.left = ev.clientX + "px";
      dragInfo.ghostEl.style.top = ev.clientY + "px";
    }
  }

  function onBoardPointerUp(ev) {
    if (!dragInfo) return;
    const info = dragInfo;
    dragInfo = null;
    if (info.ghostEl && info.ghostEl.parentNode) info.ghostEl.parentNode.removeChild(info.ghostEl);
    if (info.moved) {
      const dropInfo = getSquareFromPoint(ev.clientX, ev.clientY);
      if (dropInfo && dropInfo[2] !== info.fromSq) {
        attemptBoardMove(info.fromSq, dropInfo[2]);
      }
    }
  }

  // ---------------- RENDERING ----------------
  function renderBoard() {
    const grid = document.getElementById("boardGrid");
    grid.innerHTML = "";
    const curState = positionTimeline[viewIndex] || { fen: game.getFen(), lastMove: lastMoveUci };
    const viewGame = isViewingHistory() ? new ChessGame(curState.fen) : game;
    const lm = curState.lastMove || "";
    const lmFrom = lm.length >= 4 ? lm.slice(0, 2) : "";
    const lmTo = lm.length >= 4 ? lm.slice(2, 4) : "";

    const legalDests = new Set();
    const captureDests = new Set();
    if (selectedSq && canHumanInteract()) {
      for (const m of legalObjsCache) {
        if (rcToSq(m.sr, m.sc) !== selectedSq) continue;
        const targets = m.castle ? [rcToSq(m.er, m.kingDest), rcToSq(m.er, m.rookCol)] : [rcToSq(m.er, m.ec)];
        for (const t of targets) {
          legalDests.add(t);
          const [tr, tc] = sqToRc(t);
          if (!m.castle && (viewGame.board[tr][tc] !== "." || m.ep)) captureDests.add(t);
        }
      }
    }

    const kingInCheckSq = viewGame.inCheck() ? (() => {
      const k = viewGame.findKing(viewGame.turn === "w");
      return k ? rcToSq(k[0], k[1]) : "";
    })() : "";

    for (let dispR = 0; dispR < 8; dispR++) {
      for (let dispC = 0; dispC < 8; dispC++) {
        const r = flipped ? 7 - dispR : dispR;
        const c = flipped ? 7 - dispC : dispC;
        const sq = rcToSq(r, c);
        const isLight = (r + c) % 2 === 0;
        const cell = document.createElement("div");
        cell.className = `square ${isLight ? "light" : "dark"}`;
        cell.dataset.r = String(r);
        cell.dataset.c = String(c);
        cell.dataset.sq = sq;
        if (sq === lmFrom || sq === lmTo) cell.classList.add("last");
        if (sq === selectedSq) cell.classList.add("selected");
        if (sq === kingInCheckSq) cell.classList.add("in-check");
        if (sq === coordFlashSq) cell.classList.add("coord-flash");

        if (dispC === 0) {
          const rk = document.createElement("span");
          rk.className = "coord-rank";
          rk.textContent = String(8 - r);
          cell.appendChild(rk);
        }
        if (dispR === 7) {
          const fl = document.createElement("span");
          fl.className = "coord-file";
          fl.textContent = "abcdefgh"[c];
          cell.appendChild(fl);
        }

        const piece = viewGame.board[r][c];
        if (piece !== ".") {
          cell.insertAdjacentHTML("beforeend", renderPieceSvg(piece, settings.pieceStyle));
        }

        if (legalDests.has(sq)) {
          const ind = document.createElement("div");
          ind.className = captureDests.has(sq) ? "legal-ring" : "legal-dot";
          cell.appendChild(ind);
        }
        grid.appendChild(cell);
      }
    }

    renderHintArrows();
  }

  function renderHintArrows() {
    const svg = document.getElementById("arrowOverlay");
    svg.innerHTML = "";
    if (!hintArrows.length) return;
    const colors = ["#F59E0B", "#14B8A6", "#38BDF8"];
    const defs = document.createElementNS("http://www.w3.org/2000/svg", "defs");
    hintArrows.forEach((_, idx) => {
      const col = colors[idx % colors.length];
      defs.innerHTML += `<marker id="ah${idx}" markerWidth="4" markerHeight="4" refX="2.5" refY="2" orient="auto"><polygon points="0 0, 4 2, 0 4" fill="${col}"/></marker>`;
    });
    svg.appendChild(defs);

    hintArrows.forEach((h, idx) => {
      if (!h.move || h.move.length < 4) return;
      const [sr, sc] = sqToRc(h.move.slice(0, 2));
      const [er, ec] = sqToRc(h.move.slice(2, 4));
      const x1 = ((flipped ? 7 - sc : sc) + 0.5) * 100;
      const y1 = ((flipped ? 7 - sr : sr) + 0.5) * 100;
      const x2 = ((flipped ? 7 - ec : ec) + 0.5) * 100;
      const y2 = ((flipped ? 7 - er : er) + 0.5) * 100;
      const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
      line.setAttribute("x1", x1);
      line.setAttribute("y1", y1);
      line.setAttribute("x2", x2);
      line.setAttribute("y2", y2);
      line.setAttribute("stroke", colors[idx % colors.length]);
      line.setAttribute("stroke-width", idx === 0 ? "16" : "11");
      line.setAttribute("stroke-linecap", "round");
      line.setAttribute("opacity", idx === 0 ? "0.88" : "0.65");
      line.setAttribute("marker-end", `url(#ah${idx})`);
      svg.appendChild(line);
    });
  }

  function renderEvalUi() {
    const cur = positionTimeline[viewIndex] || { evalCp: liveEvalCp };
    const cp = typeof cur.evalCp === "number" ? cur.evalCp : 0;
    const pawns = (cp / 100).toFixed(2);
    const pct = Math.max(4, Math.min(96, 50 + (50 * (2 / (1 + Math.exp(-0.004 * cp)) - 1))));
    document.getElementById("evalBarWhite").style.height = `${pct}%`;

    const isMate = Math.abs(cp) >= 90000;
    const shortTxt = isMate ? "M" : (Math.abs(cp / 100)).toFixed(1);
    document.getElementById("evalTopLbl").textContent = cp < 0 ? shortTxt : "";
    document.getElementById("evalBottomLbl").textContent = cp >= 0 ? shortTxt : "";

    let desc = "Equal: 0.0";
    if (isMate) desc = cp > 0 ? "White Mating!" : "Black Mating!";
    else if (cp >= 200) desc = `White Winning (+${pawns})`;
    else if (cp >= 50) desc = `White Better (+${pawns})`;
    else if (cp <= -200) desc = `Black Winning (${pawns})`;
    else if (cp <= -50) desc = `Black Better (${pawns})`;
    else desc = `Balanced (${cp >= 0 ? "+" : ""}${pawns})`;
    document.getElementById("evalReadout").textContent = desc;
  }

  function renderPlayerStrips() {
    const curState = positionTimeline[viewIndex] || { captured: capturedPieces };
    const tray = formatCapturedTray(curState.captured || []);
    const whiteTurn = game.turn === "w";

    const nameFor = (isWhite) => {
      if (gameMode === "PvAI") return isWhite === (humanColor === "WHITE") ? (isWhite ? "White (You)" : "Black (You)") : (isWhite ? "White (AI)" : "Black (AI)");
      if (gameMode === "AIvAI") return isWhite ? "White (Gambit AI)" : "Black (Gambit AI)";
      if (gameMode === "WIFI") return isWhite === (wifiMyColor === "WHITE") ? `${isWhite ? "White" : "Black"} (${settings.playerName || "You"})` : `${isWhite ? "White" : "Black"} (${wifiPeerName || "Peer"})`;
      return isWhite ? "White" : "Black";
    };

    const topIsWhite = flipped;
    document.getElementById("topPlayerName").textContent = nameFor(topIsWhite);
    document.getElementById("bottomPlayerName").textContent = nameFor(!topIsWhite);

    document.getElementById("topCaptured").textContent = topIsWhite ? tray.whiteStr : tray.blackStr;
    document.getElementById("bottomCaptured").textContent = topIsWhite ? tray.blackStr : tray.whiteStr;

    const topAdv = topIsWhite ? tray.whiteAdv : tray.blackAdv;
    const botAdv = topIsWhite ? tray.blackAdv : tray.whiteAdv;
    const topBadge = document.getElementById("topAdvBadge");
    const botBadge = document.getElementById("bottomAdvBadge");
    topBadge.textContent = topAdv > 0 ? `+${topAdv}` : "";
    topBadge.classList.toggle("hidden", topAdv <= 0);
    botBadge.textContent = botAdv > 0 ? `+${botAdv}` : "";
    botBadge.classList.toggle("hidden", botAdv <= 0);

    document.getElementById("topPlayerStrip").classList.toggle("active", !isGameOverStatus(liveStatus) && (topIsWhite === whiteTurn));
    document.getElementById("bottomPlayerStrip").classList.toggle("active", !isGameOverStatus(liveStatus) && (topIsWhite !== whiteTurn));
  }

  function renderClocks() {
    const topIsWhite = flipped;
    document.getElementById("topClock").textContent = formatClock(topIsWhite ? whiteClock : blackClock);
    document.getElementById("bottomClock").textContent = formatClock(topIsWhite ? blackClock : whiteClock);
  }

  function renderStatus() {
    let txt = game.turn === "w" ? "White to move" : "Black to move";
    if (aiThinking) txt = `${game.turn === "w" ? "White" : "Black"} AI thinking...`;
    else if (isViewingHistory()) txt = `Viewing move ${viewIndex} / ${positionTimeline.length - 1}`;
    else if (liveStatus === "CHECK") txt += " — CHECK!";
    else if (liveStatus === "CHECKMATE") txt = `Checkmate! ${game.turn === "b" ? "White" : "Black"} wins!`;
    else if (liveStatus === "STALEMATE") txt = "Stalemate — Draw";
    else if (liveStatus === "DRAW_FIFTY_MOVE") txt = "Draw (50-Move Rule)";
    else if (liveStatus === "DRAW_THREEFOLD_REPETITION") txt = "Draw (Threefold Repetition)";
    else if (liveStatus === "DRAW_INSUFFICIENT_MATERIAL") txt = "Draw (Insufficient Material)";
    else if (liveStatus === "DRAW_AGREED") txt = "Draw Agreed (½ - ½)";
    else if (liveStatus === "RESIGNED_WHITE") txt = "White Resigned — Black Wins";
    else if (liveStatus === "RESIGNED_BLACK") txt = "Black Resigned — White Wins";
    else if (liveStatus === "TIMEOUT_WHITE") txt = "White Flagged — Black Wins";
    else if (liveStatus === "TIMEOUT_BLACK") txt = "Black Flagged — White Wins";
    else if (gameMode === "AIvAI" && aiVsAiWhatIf) txt += " (What-If Branch)";
    else if (gameMode === "AIvAI" && aiVsAiPaused) txt += " (AI Paused)";

    document.getElementById("statusLabel").textContent = txt;
    document.getElementById("modeBadge").textContent =
      gameMode === "Puzzle"
        ? trainCategory
        : (gameMode === "WIFI" && wifiPingMs ? `WIFI ${wifiPingMs}ms` : gameMode);
    document.getElementById("openingBanner").textContent = detectOpeningName(moveHistory, initialFen);
    const trainBox = document.getElementById("playTrainBox");
    if (trainBox) trainBox.classList.toggle("hidden", gameMode !== "Puzzle");
    updateAiVsAiButtons();
  }

  function renderMovesList() {
    const el = document.getElementById("movesList");
    if (sanHistory.length === 0) {
      el.innerHTML = `<span style="color:var(--muted);font-size:0.78rem;">No moves played yet.</span>`;
      return;
    }
    let html = "";
    for (let i = 0; i < sanHistory.length; i++) {
      if (i % 2 === 0) html += `<span class="move-num">${Math.floor(i / 2) + 1}.</span>`;
      const active = viewIndex === i + 1 ? "current" : "";
      html += `<button class="move-chip ${active}" data-ply="${i + 1}">${sanHistory[i]}</button>`;
    }
    el.innerHTML = html;
    el.querySelectorAll(".move-chip").forEach((btn) => {
      btn.onclick = () => {
        viewIndex = parseInt(btn.dataset.ply, 10);
        selectedSq = null;
        hintArrows = [];
        renderAll();
      };
    });
    el.scrollTop = el.scrollHeight;
  }

  function renderAll() {
    renderPlayerStrips();
    renderClocks();
    renderBoard();
    renderEvalUi();
    renderStatus();
    renderMovesList();
  }

  // ---------------- PAGE NAVIGATION & CONTROLLERS ----------------
  function syncSettingsInputsUi() {
    const map = [
      ["setDifficulty", settings.difficulty],
      ["setTimeControl", settings.timeControl],
      ["setPlayAs", settings.playAs],
      ["setPieceStyle", settings.pieceStyle],
      ["setBoardTheme", settings.boardTheme],
      ["setUiTheme", settings.uiTheme],
    ];
    for (const [id, val] of map) {
      const el = document.getElementById(id);
      if (el) el.value = val;
    }
    const eb = document.getElementById("btnToggleEvalBar");
    const bf = document.getElementById("btnToggleBlindfold");
    const af = document.getElementById("btnToggleAutoFlip");
    const b3d = document.getElementById("btnToggleBoard3d");
    if (eb) eb.textContent = `Eval Bar: ${settings.showEvalBar ? "ON" : "OFF"}`;
    if (bf) bf.textContent = `Blindfold: ${settings.blindfold ? "ON" : "OFF"}`;
    if (af) af.textContent = `PvP Auto-Flip: ${settings.autoFlipPvp ? "ON" : "OFF"}`;
    if (b3d) b3d.textContent = `🧊 3D View: ${settings.board3d ? "ON" : "OFF"}`;
    const modesElo = document.getElementById("modesEloText");
    if (modesElo) modesElo.textContent = `Gambit Elo: ${settings.eloRating || 1200} (Peak ${settings.eloPeak || 1200})`;
    const profCard = document.getElementById("profileEloCard");
    if (profCard) {
      profCard.textContent = `Elo: ${settings.eloRating || 1200} (Peak ${settings.eloPeak || 1200}) · Rush Best: ${settings.puzzleRushBest || 0} · Survival Best: ${settings.puzzleSurvivalBest || 0}`;
    }
  }

  function switchAppPage(pageName) {
    ["play", "modes", "train", "wifi", "profile"].forEach((p) => {
      const pg = document.getElementById(`page-${p}`);
      if (pg) pg.classList.toggle("active", p === pageName);
    });
    document.querySelectorAll(".bottom-nav-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.page === pageName);
    });
    if (pageName === "modes" || pageName === "profile") syncSettingsInputsUi();
    if (pageName === "train") updateTrainingStatsUi();
    if (pageName === "play") renderBoard();
  }

  function bindUiEvents() {
    const boardWrap = document.getElementById("boardWrap");
    boardWrap.addEventListener("pointerdown", onBoardPointerDown);
    boardWrap.addEventListener("pointermove", onBoardPointerMove);
    boardWrap.addEventListener("pointerup", onBoardPointerUp);
    boardWrap.addEventListener("pointercancel", onBoardPointerUp);

    document.querySelectorAll(".bottom-nav-btn").forEach((btn) => {
      btn.onclick = () => switchAppPage(btn.dataset.page);
    });

    const btnResume = document.getElementById("btnResumePlayPage");
    if (btnResume) btnResume.onclick = () => switchAppPage("play");
    const btnWifiBoard = document.getElementById("btnWifiOpenBoard");
    if (btnWifiBoard) btnWifiBoard.onclick = () => switchAppPage("play");

    const btnStartBot = document.getElementById("btnStartBotMatch");
    if (btnStartBot) {
      btnStartBot.onclick = () => {
        settings.difficulty = document.getElementById("setDifficulty").value;
        settings.playAs = document.getElementById("setPlayAs").value;
        settings.timeControl = document.getElementById("setTimeControl").value;
        saveSettings();
        initClocks();
        startNewGameState({ mode: "PvAI", fen: STANDARD_START_FEN });
        switchAppPage("play");
      };
    }

    const btnModes960 = document.getElementById("btnModesChess960");
    if (btnModes960) {
      btnModes960.onclick = () => {
        startNewGameState({ mode: "PvAI", fen: generateChess960Fen() });
        switchAppPage("play");
      };
    }

    document.querySelectorAll(".mode-tab").forEach((btn) => {
      btn.onclick = () => {
        const m = btn.dataset.mode;
        if (m === "WIFI") {
          gameMode = "WIFI";
          switchAppPage("wifi");
          renderStatus();
          return;
        }
        startNewGameState({ mode: m, fen: STANDARD_START_FEN });
        switchAppPage("play");
      };
    });

    document.querySelectorAll(".train-launch-card").forEach((btn) => {
      btn.onclick = () => {
        const cat = btn.dataset.trainCat || "Tactics";
        trainCategory = cat;
        const sel = document.getElementById("trainCategory");
        if (sel) sel.value = cat;
        trainIndex = 0;
        gameMode = "Puzzle";
        switchAppPage("play");
        startTrainingItem(0);
      };
    });

    const btnPlayMore = document.getElementById("btnPlayMore");
    if (btnPlayMore) {
      btnPlayMore.onclick = () => {
        const drawer = document.getElementById("playMoreDrawer");
        if (drawer) drawer.classList.toggle("hidden");
      };
    }

    document.getElementById("btnSoundToggle").onclick = () => {
      settings.soundEnabled = !settings.soundEnabled;
      document.getElementById("btnSoundToggle").textContent = settings.soundEnabled ? "🔊" : "🔇";
      saveSettings();
    };
    document.getElementById("btnSoundToggle").textContent = settings.soundEnabled ? "🔊" : "🔇";

    document.getElementById("btnFlip").onclick = () => { flipped = !flipped; renderAll(); };
    document.getElementById("btnBack").onclick = () => { if (viewIndex > 0) { viewIndex--; renderAll(); } };
    document.getElementById("btnNext").onclick = () => { if (viewIndex < positionTimeline.length - 1) { viewIndex++; renderAll(); } };
    document.getElementById("btnLive").onclick = () => { viewIndex = positionTimeline.length - 1; renderAll(); };
    document.getElementById("btnNewGame").onclick = () => {
      if (gameMode === "Puzzle") startTrainingItem(trainIndex);
      else startNewGameState({ mode: gameMode === "WIFI" ? "PvAI" : gameMode, fen: STANDARD_START_FEN });
    };

    document.getElementById("btnHint").onclick = () => {
      if (gameMode === "Puzzle" && activePuzzle) {
        const nextMv = activePuzzle.moves[puzzleStepIdx];
        if (nextMv) { hintArrows = [{ move: nextMv }]; renderHintArrows(); }
        return;
      }
      const cur = positionTimeline[viewIndex] || { fen: game.getFen() };
      runWorker("MULTI_PV", { fen: cur.fen, count: 3, depth: 3, timeLimitMs: 900 }).then((list) => {
        hintArrows = Array.isArray(list) ? list : [];
        renderHintArrows();
      });
    };

    // AI vs AI Controls
    document.getElementById("btnAiPause").onclick = () => {
      if (gameMode !== "AIvAI") return;
      if (!aiVsAiPaused) {
        aiVsAiPaused = true;
        if (!aiVsAiSnapshot) aiVsAiSnapshot = cloneSnapshot();
      } else {
        aiVsAiPaused = false;
        aiVsAiWhatIf = false;
      }
      renderStatus();
      if (shouldAiMove()) scheduleAiMove();
    };

    document.getElementById("btnWhatIf").onclick = () => {
      if (gameMode !== "AIvAI" || !aiVsAiPaused) return;
      if (!aiVsAiSnapshot) aiVsAiSnapshot = cloneSnapshot();
      aiVsAiWhatIf = true;
      viewIndex = positionTimeline.length - 1;
      renderStatus();
    };

    document.getElementById("btnReturnOriginal").onclick = () => {
      if (!aiVsAiSnapshot) return;
      restoreSnapshot(aiVsAiSnapshot);
      aiVsAiSnapshot = null;
      aiVsAiWhatIf = false;
      aiVsAiPaused = true;
      renderAll();
    };

    // Game actions
    document.getElementById("btnResign").onclick = () => {
      if (isGameOverStatus(liveStatus) || gameMode === "Puzzle") return;
      if (gameMode === "WIFI" && wifiRoomCode) {
        liveStatus = wifiMyColor === "WHITE" ? "RESIGNED_WHITE" : "RESIGNED_BLACK";
        sendWifiEvent("RESIGN", { side: wifiMyColor });
      } else {
        liveStatus = game.turn === "w" ? "RESIGNED_WHITE" : "RESIGNED_BLACK";
      }
      playWoodSound("gameover");
      recordCompletedIfNeeded();
      renderStatus();
    };
    document.getElementById("btnDraw").onclick = () => {
      if (isGameOverStatus(liveStatus) || gameMode === "Puzzle") return;
      if (gameMode === "WIFI" && wifiRoomCode) {
        sendWifiEvent("DRAW_OFFER", { side: wifiMyColor });
        appendWifiChat("System", "Draw offer sent.");
        return;
      }
      liveStatus = "DRAW_AGREED";
      playWoodSound("gameover");
      recordCompletedIfNeeded();
      renderStatus();
    };
    document.getElementById("btnAutoReplay").onclick = () => {
      if (autoReplayTimer) {
        clearInterval(autoReplayTimer);
        autoReplayTimer = null;
        document.getElementById("btnAutoReplay").textContent = "▶ Replay";
        return;
      }
      viewIndex = 0;
      renderAll();
      document.getElementById("btnAutoReplay").textContent = "⏸ Stop";
      autoReplayTimer = setInterval(() => {
        if (viewIndex < positionTimeline.length - 1) {
          viewIndex++;
          renderAll();
        } else {
          clearInterval(autoReplayTimer);
          autoReplayTimer = null;
          document.getElementById("btnAutoReplay").textContent = "▶ Replay";
        }
      }, 650);
    };
    document.getElementById("btnChess960").onclick = () => {
      startNewGameState({ mode: gameMode === "Puzzle" ? "PvAI" : gameMode, fen: generateChess960Fen() });
    };

    // Training buttons
    document.getElementById("trainCategory").onchange = (e) => {
      trainCategory = e.target.value;
      trainIndex = 0;
      if (gameMode === "Puzzle") startTrainingItem(0);
    };
    document.getElementById("btnTrainStart").onclick = () => {
      gameMode = "Puzzle";
      startTrainingItem(trainIndex);
    };
    document.getElementById("btnTrainHint").onclick = () => {
      if (!activePuzzle) return;
      const mv = activePuzzle.moves[puzzleStepIdx];
      if (mv) { hintArrows = [{ move: mv }]; renderHintArrows(); }
    };
    document.getElementById("btnTrainNext").onclick = () => {
      gameMode = "Puzzle";
      startTrainingItem(trainIndex + 1);
    };

    // Wi-Fi 1v1
    document.getElementById("wifiPlayerName").value = settings.playerName || "Mobile";
    document.getElementById("wifiServerUrl").value = settings.wifiServerUrl || "";
    document.getElementById("btnWifiHost").onclick = createWifiRoom;
    document.getElementById("btnWifiScanRooms").onclick = scanWifiRooms;
    document.getElementById("btnWifiJoin").onclick = joinWifiRoom;
    document.getElementById("btnWifiLeave").onclick = () => {
      stopWifiPolling();
      wifiRoomCode = "";
      wifiPingMs = null;
      activeNativeServerUrl = "";
      showWifiQrInvite("");
      const np = getNativeHotspotPlugin();
      if (np) { try { np.stopServer(); } catch {} }
      document.getElementById("wifiInfo").textContent = "Disconnected from Wi-Fi room.";
      startNewGameState({ mode: "PvAI" });
      switchAppPage("play");
    };
    const copyInvBtn = document.getElementById("btnCopyWifiInvite");
    if (copyInvBtn) {
      copyInvBtn.onclick = () => {
        if (activeWifiInviteUrl) {
          navigator.clipboard?.writeText(activeWifiInviteUrl).catch(() => {});
          copyInvBtn.textContent = "✓ Copied!";
          setTimeout(() => { copyInvBtn.textContent = "📋 Copy Invite Link"; }, 1400);
        }
      };
    }
    document.getElementById("btnWifiTakeback").onclick = () => {
      if (gameMode === "WIFI" && wifiRoomCode && moveHistory.length > 0 && !isGameOverStatus(liveStatus)) {
        sendWifiEvent("TAKEBACK_REQ");
        appendWifiChat("System", "Takeback request sent.");
      }
    };
    document.getElementById("btnWifiRematch").onclick = () => {
      if (gameMode === "WIFI" && wifiRoomCode) {
        sendWifiEvent("REMATCH_REQ");
        appendWifiChat("System", "Rematch request sent.");
      }
    };
    document.querySelectorAll(".wifi-rx").forEach((btn) => {
      btn.onclick = () => {
        if (gameMode === "WIFI" && wifiRoomCode) {
          sendWifiEvent("CHAT", { from_name: settings.playerName, text: btn.dataset.rx });
          appendWifiChat(settings.playerName, btn.dataset.rx);
        }
      };
    });
    const sendMobileChat = () => {
      const inp = document.getElementById("wifiChatInput");
      const msg = (inp.value || "").trim();
      if (!msg || !wifiRoomCode) return;
      inp.value = "";
      sendWifiEvent("CHAT", { from_name: settings.playerName, text: msg });
      appendWifiChat(settings.playerName, msg);
    };
    document.getElementById("btnWifiSendChat").onclick = sendMobileChat;
    document.getElementById("wifiChatInput").addEventListener("keydown", (e) => {
      if (e.key === "Enter") sendMobileChat();
    });

    // Tools: FEN / PGN / Library
    document.getElementById("btnCopyFen").onclick = () => {
      const fen = (positionTimeline[viewIndex] || {}).fen || game.getFen();
      document.getElementById("fenPgnInput").value = fen;
      navigator.clipboard?.writeText(fen).catch(() => {});
    };
    document.getElementById("btnPasteFen").onclick = () => {
      const val = document.getElementById("fenPgnInput").value.trim();
      if (val && val.split("/").length === 8) {
        startNewGameState({ mode: gameMode === "Puzzle" ? "PvAI" : gameMode, fen: val });
        switchAppPage("play");
      }
    };
    document.getElementById("btnCopyPgn").onclick = () => {
      const pgn = sanHistory.map((m, i) => (i % 2 === 0 ? `${Math.floor(i / 2) + 1}. ${m}` : m)).join(" ");
      document.getElementById("fenPgnInput").value = pgn || "(No moves)";
      navigator.clipboard?.writeText(pgn).catch(() => {});
    };
    document.getElementById("btnSavedGames").onclick = openLibraryModal;
    document.getElementById("btnLibraryClose").onclick = () => document.getElementById("libraryModal").classList.add("hidden");

    // Appearance & Settings routed smoothly to Profile Page
    document.getElementById("btnSettingsOpen").onclick = () => switchAppPage("profile");
    const toggle3dMode = () => {
      settings.board3d = !settings.board3d;
      if (settings.board3d && settings.pieceStyle === "Vector Staunton") settings.pieceStyle = "3D Sculpted";
      else if (!settings.board3d && settings.pieceStyle === "3D Sculpted") settings.pieceStyle = "Vector Staunton";
      const psEl = document.getElementById("setPieceStyle");
      if (psEl) psEl.value = settings.pieceStyle;
      const b3d = document.getElementById("btnToggleBoard3d");
      if (b3d) b3d.textContent = `🧊 3D View: ${settings.board3d ? "ON" : "OFF"}`;
      applyThemes();
      renderBoard();
      saveSettings();
    };
    const btn3dHdr = document.getElementById("btnToggle3dHeader");
    if (btn3dHdr) btn3dHdr.onclick = toggle3dMode;
    const btn3dProf = document.getElementById("btnToggleBoard3d");
    if (btn3dProf) btn3dProf.onclick = toggle3dMode;
    document.getElementById("btnToggleEvalBar").onclick = (e) => {
      settings.showEvalBar = !settings.showEvalBar;
      e.target.textContent = `Eval Bar: ${settings.showEvalBar ? "ON" : "OFF"}`;
      applyThemes();
      saveSettings();
    };
    document.getElementById("btnToggleBlindfold").onclick = (e) => {
      settings.blindfold = !settings.blindfold;
      e.target.textContent = `Blindfold: ${settings.blindfold ? "ON" : "OFF"}`;
      renderBoard();
      saveSettings();
    };
    document.getElementById("btnToggleAutoFlip").onclick = (e) => {
      settings.autoFlipPvp = !settings.autoFlipPvp;
      e.target.textContent = `PvP Auto-Flip: ${settings.autoFlipPvp ? "ON" : "OFF"}`;
      saveSettings();
    };
    document.getElementById("btnApplySettings").onclick = () => {
      const oldTc = settings.timeControl;
      const oldPlayAs = settings.playAs;
      settings.difficulty = document.getElementById("setDifficulty").value;
      settings.timeControl = document.getElementById("setTimeControl").value;
      settings.playAs = document.getElementById("setPlayAs").value;
      settings.pieceStyle = document.getElementById("setPieceStyle").value;
      settings.boardTheme = document.getElementById("setBoardTheme").value;
      settings.uiTheme = document.getElementById("setUiTheme").value;
      saveSettings();
      applyThemes();
      if (oldTc !== settings.timeControl) initClocks();
      if (oldPlayAs !== settings.playAs && gameMode === "PvAI" && moveHistory.length === 0) {
        startNewGameState({ mode: "PvAI", fen: initialFen });
      } else {
        renderAll();
      }
      switchAppPage("play");
    };
    syncSettingsInputsUi();
  }

  function openLibraryModal() {
    const games = loadSavedGames();
    let wins = 0, losses = 0, draws = 0;
    for (const g of games) {
      if (g.result === "1/2-1/2") draws++;
      else if (g.mode === "PvAI") {
        const won = (g.humanColor === "WHITE" && g.result === "1-0") || (g.humanColor === "BLACK" && g.result === "0-1");
        if (won) wins++; else losses++;
      }
    }
    document.getElementById("statsSummary").innerHTML =
      `Elo: <strong>${settings.eloRating || 1200}</strong> (Peak <strong>${settings.eloPeak || 1200}</strong>) | Games: <strong>${games.length}</strong> (PvAI <strong>${wins}-${losses}-${draws}</strong>)<br>` +
      `Puzzles: <strong>${settings.puzzleSolved}</strong> | Rush Best: <strong>${settings.puzzleRushBest || 0}</strong> | Survival Best: <strong>${settings.puzzleSurvivalBest || 0}</strong>`;

    const listEl = document.getElementById("savedGamesList");
    listEl.innerHTML = games.length === 0
      ? `<div style="color:var(--muted);font-size:0.84rem;">No completed games saved yet.</div>`
      : games.slice(0, 20).map((g, i) => `
        <div style="background:var(--bg);border:1px solid var(--border);border-radius:9px;padding:8px 10px;display:flex;justify-content:space-between;align-items:center;gap:8px;">
          <div style="min-width:0;">
            <div style="font-weight:700;font-size:0.84rem;">${g.mode} • ${g.result} • ${g.moves} moves</div>
            <div style="font-size:0.74rem;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${g.opening} (${g.date})</div>
          </div>
          <button data-gidx="${i}" style="flex-shrink:0;">Load FEN</button>
        </div>
      `).join("");

    listEl.querySelectorAll("button[data-gidx]").forEach((btn) => {
      btn.onclick = () => {
        const g = games[parseInt(btn.dataset.gidx, 10)];
        document.getElementById("libraryModal").classList.add("hidden");
        if (g && g.fen) {
          startNewGameState({ mode: "PvAI", fen: g.fen });
          switchAppPage("play");
        }
      };
    });
    document.getElementById("libraryModal").classList.remove("hidden");
  }

  // ---------------- PWA INSTALL & SERVICE WORKER ----------------
  let deferredInstallPrompt = null;
  function initPwa() {
    if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
      navigator.serviceWorker.register("./sw.js").catch(() => {});
    }
    const banner = document.getElementById("installBanner");
    window.addEventListener("beforeinstallprompt", (ev) => {
      ev.preventDefault();
      deferredInstallPrompt = ev;
      banner.classList.remove("hidden");
    });
    document.getElementById("btnInstallApp").onclick = async () => {
      if (deferredInstallPrompt) {
        deferredInstallPrompt.prompt();
        await deferredInstallPrompt.userChoice;
        deferredInstallPrompt = null;
        banner.classList.add("hidden");
      }
    };
    document.getElementById("btnDismissInstall").onclick = () => banner.classList.add("hidden");

    // iOS Safari Add to Home Screen helper
    const isIos = /iphone|ipad|ipod/i.test(navigator.userAgent);
    const isStandalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone;
    if (isIos && !isStandalone) {
      document.getElementById("installBannerText").textContent = "On iPhone/iPad: tap Share (⬆️) -> Add to Home Screen to install offline!";
      document.getElementById("btnInstallApp").classList.add("hidden");
      banner.classList.remove("hidden");
    }
  }

  // ---------------- BOOT ----------------
  applyThemes();
  updateTrainingStatsUi();
  updateSavedCount();
  bindUiEvents();
  initPwa();
  startNewGameState({ mode: "PvAI", fen: STANDARD_START_FEN });

  try {
    const qp = new URLSearchParams(window.location.search || "");
    const roomParam = (qp.get("room") || "").trim().toUpperCase();
    const relayParam = (qp.get("relay") || "").trim();
    if (relayParam) {
      document.getElementById("wifiServerUrl").value = relayParam;
      settings.wifiServerUrl = relayParam;
      saveSettings();
    }
    if (roomParam) {
      document.querySelectorAll(".mode-tab").forEach((x) => x.classList.toggle("active", x.dataset.mode === "WIFI"));
      gameMode = "WIFI";
      switchAppPage("wifi");
      document.getElementById("wifiRoomInput").value = roomParam;
      renderStatus();
      setTimeout(() => joinWifiRoom(), 200);
    }
  } catch {}
})();
