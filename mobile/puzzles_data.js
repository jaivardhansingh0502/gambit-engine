(function (globalScope) {
  "use strict";

  const PUZZLES = [
    { id: 1, category: "Tactics", title: "Scholar's Strike", theme: "Mate in 1", difficulty: "Easy", fen: "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4", moves: ["h5f7"] },
    { id: 2, category: "Tactics", title: "Fool's Punish", theme: "Mate in 1", difficulty: "Easy", fen: "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq - 0 2", moves: ["d8h4"] },
    { id: 3, category: "Tactics", title: "Back-Rank Execution", theme: "Back-Rank Mate", difficulty: "Easy", fen: "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1", moves: ["d1d8"] },
    { id: 4, category: "Tactics", title: "Black Back-Rank Blitz", theme: "Back-Rank Mate", difficulty: "Easy", fen: "3r2k1/5ppp/8/8/8/8/5PPP/6K1 b - - 0 1", moves: ["d8d1"] },
    { id: 5, category: "Tactics", title: "Battery on h7", theme: "Mate in 1", difficulty: "Easy", fen: "r1bq1rk1/ppp2ppp/2np4/2b1p1N1/4P3/2NP3Q/PPP2PPP/R1B2RK1 w - - 0 8", moves: ["h3h7"] },
    { id: 6, category: "Tactics", title: "Cornered King", theme: "Mate in 1", difficulty: "Easy", fen: "7k/6p1/6P1/8/8/8/8/5R1K w - - 0 1", moves: ["f1f8"] },
    { id: 7, category: "Tactics", title: "Smothered Finale", theme: "Smothered Mate", difficulty: "Easy", fen: "6rk/6pp/8/4N3/8/8/8/6K1 w - - 0 1", moves: ["e5f7"] },
    { id: 8, category: "Tactics", title: "Arabian Mate", theme: "Arabian Mate", difficulty: "Easy", fen: "7k/8/5N2/8/8/8/6R1/6K1 w - - 0 1", moves: ["g2g8"] },
    { id: 9, category: "Tactics", title: "Damiano's Kiss", theme: "Mate in 1", difficulty: "Easy", fen: "6k1/5ppp/5P2/6Q1/8/8/8/6K1 w - - 0 1", moves: ["g5g7"] },
    { id: 10, category: "Tactics", title: "Rook & Bishop Trap", theme: "Mate in 1", difficulty: "Easy", fen: "6k1/5ppp/8/8/8/1B6/8/4R1K1 w - - 0 1", moves: ["e1e8"] },
    { id: 11, category: "Tactics", title: "Boden's Diagonal", theme: "Bishop Mate", difficulty: "Easy", fen: "2kr4/3p4/8/8/5B2/8/4B3/6K1 w - - 0 1", moves: ["e2a6"] },
    { id: 12, category: "Tactics", title: "Queen Corner Squeeze", theme: "Mate in 1", difficulty: "Easy", fen: "7k/5Q2/6K1/8/8/8/8/8 w - - 0 1", moves: ["f7g7"] },
    { id: 13, category: "Tactics", title: "Ladder Crush", theme: "Mate in 1", difficulty: "Easy", fen: "6k1/1R6/8/8/8/8/R7/6K1 w - - 0 1", moves: ["a2a8"] },
    { id: 14, category: "Tactics", title: "Epaulette Mate", theme: "Mate in 1", difficulty: "Easy", fen: "3rkr2/8/8/8/8/7Q/8/6K1 w - - 0 1", moves: ["h3e6"] },
    { id: 15, category: "Tactics", title: "Black Queen Precision", theme: "Mate in 1", difficulty: "Easy", fen: "6k1/8/8/8/6q1/5p2/8/7K b - - 0 1", moves: ["g4g2"] },
    { id: 16, category: "Tactics", title: "Black Arabian Strike", theme: "Arabian Mate", difficulty: "Easy", fen: "6k1/8/8/8/8/5n2/6r1/7K b - - 0 1", moves: ["g2g1"] },
    { id: 17, category: "Tactics", title: "Back-Rank Deflection", theme: "Mate in 2", difficulty: "Medium", fen: "2r3k1/5ppp/8/8/8/3Q4/5PPP/3R2K1 w - - 0 1", moves: ["d3d8", "c8d8", "d1d8"] },
    { id: 18, category: "Tactics", title: "Queen Sacrifice on e8", theme: "Mate in 2", difficulty: "Medium", fen: "3q2k1/5ppp/8/8/8/4Q3/5PPP/4R1K1 w - - 0 1", moves: ["e3e8", "d8e8", "e1e8"] },
    { id: 19, category: "Tactics", title: "Black Queen Sac on e1", theme: "Mate in 2", difficulty: "Medium", fen: "4r1k1/5ppp/8/8/8/4q3/5PPP/3Q2K1 b - - 0 1", moves: ["e3e1", "d1e1", "e8e1"] },
    { id: 20, category: "Tactics", title: "Opera Box Finish", theme: "Mate in 2", difficulty: "Medium", fen: "4kb1r/p2n1ppp/4q3/4p1B1/4P3/1Q6/PPP2PPP/2KR4 w - - 1 16", moves: ["b3b8", "d7b8", "d1d8"] },
    { id: 21, category: "Tactics", title: "Promotion Finish", theme: "Mate in 2", difficulty: "Medium", fen: "2r3k1/4Pppp/8/8/8/8/5PPP/3R2K1 w - - 0 1", moves: ["d1d8", "c8d8", "e7d8q"] },
    { id: 22, category: "Tactics", title: "Bishop Clearance Blitz", theme: "Mate in 2", difficulty: "Medium", fen: "6k1/5ppp/8/8/4B3/8/5Q2/6K1 w - - 0 1", moves: ["f2f7", "g8h8", "f7f8"] },
    { id: 23, category: "Tactics", title: "Royal Knight Fork", theme: "Knight Fork", difficulty: "Easy", fen: "2q3k1/8/8/5N2/8/8/8/6K1 w - - 0 1", moves: ["f5e7"] },
    { id: 24, category: "Tactics", title: "Black Rook-Knight Squeeze", theme: "Mate in 2", difficulty: "Medium", fen: "6k1/8/8/8/2b3n1/8/r5PP/6K1 b - - 0 1", moves: ["a2g2", "g1h1", "g2h2"] },
  ];

  const ENDGAME_DRILLS = [
    { id: 101, category: "Endgames", title: "Queen Box Mate in 1", theme: "Endgame Mate", difficulty: "Beginner", fen: "7k/8/5K2/8/8/8/8/6Q1 w - - 0 1", moves: ["g1g7"] },
    { id: 102, category: "Endgames", title: "Rook Corner Mate", theme: "Rook Endgame", difficulty: "Beginner", fen: "6k1/8/6K1/8/8/8/8/R7 w - - 0 1", moves: ["a1a8"] },
    { id: 103, category: "Endgames", title: "Promotion With Check!", theme: "Pawn Promotion", difficulty: "Beginner", fen: "6k1/4P3/5K2/8/8/8/8/8 w - - 0 1", moves: ["e7e8q"] },
    { id: 104, category: "Endgames", title: "Two Rooks Ladder Mate", theme: "Ladder Finish", difficulty: "Beginner", fen: "4k3/8/8/8/8/8/R7/1R2K3 w - - 0 1", moves: ["a2a8"] },
    { id: 105, category: "Endgames", title: "Bishop & Knight Corner Mate", theme: "B+N Mate", difficulty: "Advanced", fen: "7k/8/5K2/8/5N2/5B2/8/8 w - - 0 1", moves: ["f4g6", "h8g8", "f3d5"] },
    { id: 106, category: "Endgames", title: "Queen Coordinate Mate", theme: "Queen Endgame", difficulty: "Intermediate", fen: "6k1/Q7/5K2/8/8/8/8/8 w - - 0 1", moves: ["a7g7"] },
  ];

  const OPENING_DRILLS = [
    { id: 201, category: "Openings", title: "Italian Game: Giuoco Piano", theme: "1.e4 e5 2.Nf3 Nc6 3.Bc4 Bc5", difficulty: "White Repertoire", fen: "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3", moves: ["f1c4", "f8c5", "c2c3"] },
    { id: 202, category: "Openings", title: "Ruy Lopez: Spanish Setup", theme: "3.Bb5 a6 4.Ba4", difficulty: "White Repertoire", fen: "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3", moves: ["f1b5", "a7a6", "b5a4"] },
    { id: 203, category: "Openings", title: "Queen's Gambit", theme: "1.d4 d5 2.c4 e6 3.Nc3", difficulty: "White Repertoire", fen: "rnbqkbnr/ppp1pppp/8/3p4/3P4/8/PPP1PPPP/RNBQKBNR w KQkq - 0 2", moves: ["c2c4", "e7e6", "b1c3"] },
    { id: 204, category: "Openings", title: "Sicilian Defense: Najdorf Setup", theme: "2.Nf3 d6 3.d4 cxd4 4.Nxd4 Nf6", difficulty: "Black Repertoire", fen: "rnbqkbnr/pp1ppppp/8/2p5/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2", moves: ["d7d6", "d2d4", "c5d4", "f3d4", "g8f6"] },
    { id: 205, category: "Openings", title: "French Defense: Advance Counter", theme: "3.e5 c5 4.c3 Nc6", difficulty: "Black Repertoire", fen: "rnbqkbnr/ppp2ppp/4p3/3pP3/3P4/8/PPP2PPP/RNBQKBNR b KQkq - 0 3", moves: ["c7c5", "c2c3", "b8c6"] },
    { id: 206, category: "Openings", title: "London System Development", theme: "1.d4 d5 2.Bf4", difficulty: "White Repertoire", fen: "rnbqkbnr/ppp1pppp/8/3p4/3P4/8/PPP1PPPP/RNBQKBNR w KQkq - 0 2", moves: ["c1f4", "g8f6", "e2e3"] },
  ];

  const BOARD_THEMES = {
    "Classic Green": { light: "#EEEED5", dark: "#739552", selected: "#F6F669", lastLight: "#F5F682", lastDark: "#BACA44", check: "#E04F5F", dotLight: "#7B9361", dotDark: "#4A6B35" },
    "Walnut Wood": { light: "#F2DCB8", dark: "#B2825A", selected: "#FDE68A", lastLight: "#EAD57B", lastDark: "#C69F4B", check: "#E04F5F", dotLight: "#A58A68", dotDark: "#7B573B" },
    "Emerald Marble": { light: "#ECFDF5", dark: "#3E7B63", selected: "#FACC15", lastLight: "#D9F99D", lastDark: "#65A36A", check: "#E11D48", dotLight: "#6EA38B", dotDark: "#285945" },
    "Cherry Mahogany": { light: "#F7E3C6", dark: "#8C3B2B", selected: "#FDE047", lastLight: "#F0D18A", lastDark: "#B55D3C", check: "#FB7185", dotLight: "#AD7560", dotDark: "#62251A" },
    "Slate Blue": { light: "#E2E8F0", dark: "#7C97A8", selected: "#93C5FD", lastLight: "#BAE6FD", lastDark: "#5F92B8", check: "#E04F5F", dotLight: "#7690A0", dotDark: "#4B6576" },
    "Tournament Charcoal": { light: "#E4E6EB", dark: "#5F6B7A", selected: "#FDE047", lastLight: "#E5E79D", lastDark: "#9CA85E", check: "#E04F5F", dotLight: "#848C98", dotDark: "#434E5C" },
  };

  const UI_THEMES = {
    "Obsidian Emerald": { bg: "#080C10", surface: "#10161D", card: "#17202A", border: "#253242", text: "#F1F5F9", muted: "#94A3B8", accent: "#10B981", accentSoft: "#34D399", btn: "#1F2A36" },
    "Midnight Indigo": { bg: "#0A0E1A", surface: "#11182A", card: "#1A233B", border: "#2B3A5C", text: "#F1F5F9", muted: "#94A3B8", accent: "#3B82F6", accentSoft: "#93C5FD", btn: "#232E4B" },
    "Royal Amethyst": { bg: "#0D0916", surface: "#151024", card: "#201836", border: "#362859", text: "#F5F3FF", muted: "#A78BFA", accent: "#8B5CF6", accentSoft: "#DDD6FE", btn: "#2A2045" },
    "Warm Espresso": { bg: "#110C09", surface: "#1A130F", card: "#251C16", border: "#3F3026", text: "#FAF5F0", muted: "#B8A89A", accent: "#F59E0B", accentSoft: "#FDE68A", btn: "#32261E" },
    "Sunset Crimson": { bg: "#120A0E", surface: "#1C1016", card: "#271720", border: "#422735", text: "#FFF1F2", muted: "#FDA4AF", accent: "#E11D48", accentSoft: "#FDA4AF", btn: "#331F2A" },
    "Arctic Light": { bg: "#E2E8F0", surface: "#F8FAFC", card: "#FFFFFF", border: "#DCE4EE", text: "#0F172A", muted: "#475569", accent: "#0D9488", accentSoft: "#0F766E", btn: "#E2E8F0" },
  };

  globalScope.GambitData = {
    PUZZLES,
    ENDGAME_DRILLS,
    OPENING_DRILLS,
    BOARD_THEMES,
    UI_THEMES,
  };
})(typeof self !== "undefined" ? self : globalThis);
