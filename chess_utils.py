from datetime import datetime
import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import threading
import wave

try:
    import winsound
except ImportError:
    winsound = None


STANDARD_START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


def is_frozen_app():
    return bool(getattr(sys, "frozen", False))


def get_resource_dir():
    if is_frozen_app():
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass and os.path.exists(meipass):
            return meipass
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(*parts):
    return os.path.join(get_resource_dir(), *parts)


def get_engine_executable_name():
    return "gambit.exe" if sys.platform.startswith("win") else "gambit"


def get_engine_path():
    candidate = get_resource_path(get_engine_executable_name())
    if os.path.exists(candidate):
        return candidate
    if is_frozen_app():
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        alt = os.path.join(exe_dir, get_engine_executable_name())
        if os.path.exists(alt):
            return alt
        if sys.platform == "darwin":
            res_alt = os.path.normpath(
                os.path.join(exe_dir, "..", "Resources", get_engine_executable_name())
            )
            if os.path.exists(res_alt):
                return res_alt
    return candidate


def get_user_data_dir():
    if not is_frozen_app():
        return os.path.dirname(os.path.abspath(__file__))
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "GambitChess")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/GambitChess")
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "GambitChess")


DEFAULT_SETTINGS_PATH = os.path.join(
    get_user_data_dir(),
    "settings.json",
)
DEFAULT_GAMES_PATH = os.path.join(
    get_user_data_dir(),
    "games",
    "saved_games.json",
)
DEFAULT_APP_ICON_PATH = get_resource_path("assets", "gambit.ico")
DEFAULT_SOUNDS_DIR = os.path.join(get_user_data_dir(), "sounds")

DEFAULT_TIME_CONTROLS = {
    "Untimed": None,
    "Bullet (1+0)": (60, 0),
    "Blitz (3+2)": (180, 2),
    "Blitz (5+3)": (300, 3),
    "Rapid (10+0)": (600, 0),
    "Rapid (15+10)": (900, 10),
}

APP_VERSION = "2.0.0"
GITHUB_RELEASES_URL = "https://github.com/jaivardhansingh0502/gambit-engine/releases"

DEFAULT_USER_SETTINGS = {
    "board_theme": "Classic Green",
    "sidebar_theme": "Obsidian Emerald",
    "piece_style": "Vector Staunton",
    "show_eval_bar": True,
    "blindfold_mode": False,
    "board_3d_mode": False,
    "auto_flip_pvp": True,
    "sound_enabled": True,
    "difficulty": "Medium (Depth 4)",
    "time_control": "Untimed",
    "game_mode": "PvAI",
    "human_color": "WHITE",
    "puzzle_solved": 0,
    "puzzle_best_streak": 0,
    "drill_solved": 0,
    "external_uci_path": "",
    "external_uci_name": "",
    "use_external_uci": False,
    "player_name": "",
    "relay_server_url": "",
    "elo_rating": 1200,
    "elo_peak": 1200,
    "puzzle_rush_best": 0,
    "puzzle_survival_best": 0,
}

OPENING_LINES = [
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6", "b5a4", "g8f6", "e1g1", "f8e7"), "Ruy Lopez: Closed Morphy"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6", "b5c6"), "Ruy Lopez: Exchange Variation"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "g8f6"), "Ruy Lopez: Berlin Defense"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6"), "Ruy Lopez: Morphy Defense"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1b5"), "Ruy Lopez"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5", "b2b4"), "Italian Game: Evans Gambit"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5"), "Italian Game: Giuoco Piano"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6", "f3g5"), "Italian Game: Fried Liver Attack"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6"), "Italian Game: Two Knights"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "f1c4"), "Italian Game"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "d2d4", "e5d4", "f3d4"), "Scotch Game"),
    (("e2e4", "e7e5", "g1f3", "b8c6", "d2d4"), "Scotch Opening"),
    (("e2e4", "e7e5", "g1f3", "g8f6"), "Petroff Defense"),
    (("e2e4", "e7e5", "g1f3", "d7d6"), "Philidor Defense"),
    (("e2e4", "e7e5", "b1c3"), "Vienna Game"),
    (("e2e4", "e7e5", "f2f4"), "King's Gambit"),
    (("e2e4", "e7e5", "f1c4"), "Bishop's Opening"),
    (("e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4", "f3d4", "g8f6", "b1c3", "a7a6"), "Sicilian Defense: Najdorf"),
    (("e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4", "f3d4", "g8f6", "b1c3", "g7g6"), "Sicilian Defense: Dragon"),
    (("e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4", "f3d4", "g8f6", "b1c3", "b8c6"), "Sicilian Defense: Classical"),
    (("e2e4", "c7c5", "g1f3", "e7e6", "d2d4", "c5d4", "f3d4", "b8c6"), "Sicilian Defense: Taimanov"),
    (("e2e4", "c7c5", "g1f3", "b8c6", "d2d4", "c5d4", "f3d4", "g7g6"), "Sicilian: Accelerated Dragon"),
    (("e2e4", "c7c5", "g1f3", "b8c6", "f1b5"), "Sicilian Defense: Rossolimo"),
    (("e2e4", "c7c5", "c2c3"), "Sicilian Defense: Alapin"),
    (("e2e4", "c7c5"), "Sicilian Defense"),
    (("e2e4", "e7e6", "d2d4", "d7d5", "b1c3", "f8b4"), "French Defense: Winawer"),
    (("e2e4", "e7e6", "d2d4", "d7d5", "b1c3", "g8f6"), "French Defense: Classical"),
    (("e2e4", "e7e6", "d2d4", "d7d5", "b1d2"), "French Defense: Tarrasch"),
    (("e2e4", "e7e6", "d2d4", "d7d5", "e4e5"), "French Defense: Advance"),
    (("e2e4", "e7e6"), "French Defense"),
    (("e2e4", "c7c6", "d2d4", "d7d5", "b1c3", "d5e4", "c3e4", "c8f5"), "Caro-Kann: Classical"),
    (("e2e4", "c7c6", "d2d4", "d7d5", "e4e5"), "Caro-Kann: Advance"),
    (("e2e4", "c7c6", "d2d4", "d7d5", "e4d5", "c6d5", "c2c4"), "Caro-Kann: Panov Attack"),
    (("e2e4", "c7c6"), "Caro-Kann Defense"),
    (("e2e4", "d7d5"), "Scandinavian Defense"),
    (("e2e4", "d7d6", "d2d4", "g8f6", "b1c3", "g7g6"), "Pirc Defense"),
    (("e2e4", "g8f6"), "Alekhine's Defense"),
    (("e2e4", "g7g6"), "Modern Defense"),
    (("e2e4", "e7e5"), "Open Game"),
    (("e2e4",), "King's Pawn Opening"),
    (("d2d4", "d7d5", "c2c4", "c7c6", "g1f3", "g8f6", "b1c3", "e7e6"), "Semi-Slav Defense"),
    (("d2d4", "d7d5", "c2c4", "c7c6"), "Slav Defense"),
    (("d2d4", "d7d5", "c2c4", "d5c4"), "Queen's Gambit Accepted"),
    (("d2d4", "d7d5", "c2c4", "e7e6"), "Queen's Gambit Declined"),
    (("d2d4", "d7d5", "c2c4"), "Queen's Gambit"),
    (("d2d4", "d7d5", "c1f4"), "London System"),
    (("d2d4", "g8f6", "c2c4", "e7e6", "g2g3"), "Catalan Opening"),
    (("d2d4", "g8f6", "c2c4", "e7e6", "b1c3", "f8b4"), "Nimzo-Indian Defense"),
    (("d2d4", "g8f6", "c2c4", "e7e6", "g1f3", "b7b6"), "Queen's Indian Defense"),
    (("d2d4", "g8f6", "c2c4", "g7g6", "b1c3", "d7d5"), "Grunfeld Defense"),
    (("d2d4", "g8f6", "c2c4", "g7g6", "b1c3", "f8g7", "e2e4"), "King's Indian Defense"),
    (("d2d4", "g8f6", "c2c4", "c7c5", "d4d5"), "Benoni Defense"),
    (("d2d4", "f7f5"), "Dutch Defense"),
    (("d2d4", "g8f6"), "Indian Defense"),
    (("d2d4", "d7d5"), "Closed Game"),
    (("d2d4",), "Queen's Pawn Opening"),
    (("c2c4", "e7e5"), "English: Reversed Sicilian"),
    (("c2c4", "c7c5"), "English: Symmetrical"),
    (("c2c4",), "English Opening"),
    (("g1f3", "d7d5", "c2c4"), "Reti Opening"),
    (("g1f3",), "Reti / Zukertort Opening"),
    (("g2g3",), "King's Fianchetto / Benko"),
    (("f2f4",), "Bird's Opening"),
]
OPENING_LINES.sort(key=lambda item: -len(item[0]))


def detect_opening_name(move_history, initial_fen=STANDARD_START_FEN):
    """Return the most specific known opening name matching move_history."""
    if initial_fen and initial_fen != STANDARD_START_FEN:
        return "Custom FEN Position"
    if not move_history:
        return "Starting Position"
    seq = tuple(m[:4].lower() for m in move_history)
    for prefix, name in OPENING_LINES:
        if len(seq) >= len(prefix) and seq[:len(prefix)] == prefix:
            return name
    return "Unclassified Opening"


def classify_cp_loss(cp_loss, is_best_move=False):
    """Classify centipawn loss into (symbol, label) for Move History."""
    loss = max(0, int(cp_loss))
    if is_best_move or loss <= 10:
        return ("!", "Best")
    if loss <= 60:
        return ("", "Good")
    if loss <= 140:
        return ("?!", "Inaccuracy")
    if loss <= 299:
        return ("?", "Mistake")
    return ("??", "Blunder")


def calculate_accuracy(cp_losses):
    """Return a 0-100 accuracy score from a sequence of centipawn losses."""
    if not cp_losses:
        return 100.0
    total = 0.0
    for loss in cp_losses:
        bounded = max(0.0, min(1000.0, float(loss)))
        acc = 103.1668 * math.exp(-0.004 * bounded) - 3.1669
        total += max(0.0, min(100.0, acc))
    return round(total / len(cp_losses), 1)

CAPTURE_ORDER = {"q": 0, "r": 1, "b": 2, "n": 3, "p": 4}
SOLID_GLYPHS = {
    "K": "♚",
    "Q": "♛",
    "R": "♜",
    "B": "♝",
    "N": "♞",
    "P": "♟",
    "k": "♚",
    "q": "♛",
    "r": "♜",
    "b": "♝",
    "n": "♞",
    "p": "♟",
}


def _sq_to_rc(sq):
    return 8 - int(sq[1]), ord(sq[0]) - ord("a")


def get_captured_piece(board_before, move):
    """Return captured piece char for move on board_before, handling en passant & Chess960."""
    if not board_before or len(move) < 4:
        return None
    sr, sc = _sq_to_rc(move[:2])
    er, ec = _sq_to_rc(move[2:4])
    attacker = board_before[sr][sc]
    target = board_before[er][ec]

    # Chess960 castling uses king-onto-own-rook coordinates
    if (attacker == "K" and target == "R") or (attacker == "k" and target == "r"):
        return None

    if target not in (".", " "):
        return target
    if attacker in ("P", "p") and sc != ec:
        return "p" if attacker == "P" else "P"
    return None


def format_san_move(board_before, legal_moves, move, next_status="NORMAL"):
    """Format a coordinate move like g1f3/e1g1/e7e8q into SAN."""
    if not board_before or len(move) < 4:
        return move

    sr, sc = _sq_to_rc(move[:2])
    er, ec = _sq_to_rc(move[2:4])
    piece = board_before[sr][sc]
    target = board_before[er][ec]
    captured = get_captured_piece(board_before, move)

    suffix = ""
    if next_status == "CHECKMATE":
        suffix = "#"
    elif next_status == "CHECK":
        suffix = "+"

    if (piece == "K" and target == "R") or (piece == "k" and target == "r"):
        return ("O-O" if ec > sc else "O-O-O") + suffix

    if piece in ("K", "k") and sc == 4 and ec == 6:
        return "O-O" + suffix
    if piece in ("K", "k") and sc == 4 and ec == 2:
        return "O-O-O" + suffix

    if piece in ("P", "p"):
        base = f"{move[0]}x{move[2:4]}" if captured is not None else move[2:4]
        if len(move) == 5:
            base += f"={move[4].upper()}"
        return base + suffix

    piece_letter = piece.upper()
    others = []
    for candidate in legal_moves:
        if candidate == move or len(candidate) < 4:
            continue
        if candidate[2:4] != move[2:4]:
            continue
        cr, cc = _sq_to_rc(candidate[:2])
        if board_before[cr][cc] == piece:
            others.append(candidate)

    disambig = ""
    if others:
        same_file = any(m[0] == move[0] for m in others)
        same_rank = any(m[1] == move[1] for m in others)
        if not same_file:
            disambig = move[0]
        elif not same_rank:
            disambig = move[1]
        else:
            disambig = move[:2]

    cap_str = "x" if captured is not None else ""
    return f"{piece_letter}{disambig}{cap_str}{move[2:4]}{suffix}"


def format_captured_tray(captured_pieces):
    """Format captured pieces ordered from Queen down to Pawn."""
    if not captured_pieces:
        return "—"
    ordered = sorted(
        captured_pieces,
        key=lambda p: CAPTURE_ORDER.get(p.lower(), 9),
    )
    return " ".join(SOLID_GLYPHS.get(p, p) for p in ordered)


def pgn_result(game_status, white_turn):
    if game_status == "CHECKMATE":
        return "0-1" if white_turn else "1-0"
    if game_status in ("RESIGNED_WHITE", "TIMEOUT_WHITE"):
        return "0-1"
    if game_status in ("RESIGNED_BLACK", "TIMEOUT_BLACK"):
        return "1-0"
    if game_status in (
        "STALEMATE",
        "DRAW_INSUFFICIENT_MATERIAL",
        "DRAW_FIFTY_MOVE",
        "DRAW_THREEFOLD_REPETITION",
        "DRAW_AGREED",
    ):
        return "1/2-1/2"
    return "*"


def build_pgn(
    san_moves,
    game_status,
    white_turn,
    white_name="White",
    black_name="Black",
    initial_fen=None,
):
    result = pgn_result(game_status, white_turn)
    headers = [
        '[Event "Gambit Chess Game"]',
        '[Site "Gambit Desktop"]',
        f'[White "{white_name}"]',
        f'[Black "{black_name}"]',
        f'[Result "{result}"]',
    ]
    if initial_fen and initial_fen != STANDARD_START_FEN:
        headers.append('[SetUp "1"]')
        headers.append(f'[FEN "{initial_fen}"]')

    tokens = []
    for i in range(0, len(san_moves), 2):
        move_num = (i // 2) + 1
        if i + 1 < len(san_moves):
            tokens.append(f"{move_num}. {san_moves[i]} {san_moves[i + 1]}")
        else:
            tokens.append(f"{move_num}. {san_moves[i]}")
    tokens.append(result)

    return "\n".join(headers) + "\n\n" + " ".join(tokens)


def _strip_pgn_comments_and_variations(movetext):
    """Remove {...} comments, ; line comments, and nested (...) variations."""
    out = []
    paren_depth = 0
    in_brace = False
    in_line_comment = False
    for ch in movetext:
        if in_line_comment:
            if ch in ("\r", "\n"):
                in_line_comment = False
                out.append(" ")
            continue
        if in_brace:
            if ch == "}":
                in_brace = False
                out.append(" ")
            continue
        if ch == "{":
            in_brace = True
            out.append(" ")
            continue
        if ch == ";" and paren_depth == 0:
            in_line_comment = True
            continue
        if ch == "(":
            paren_depth += 1
            out.append(" ")
            continue
        if ch == ")":
            if paren_depth > 0:
                paren_depth -= 1
            out.append(" ")
            continue
        if paren_depth == 0:
            out.append(ch)
    return "".join(out)


def parse_pgn_text(pgn_text):
    """Parse PGN headers, optional SetUp FEN, and mainline SAN move tokens."""
    text = (pgn_text or "").strip()
    if not text:
        raise ValueError("PGN text is empty.")

    headers = {}
    body_lines = []
    in_headers = True
    for line in text.splitlines():
        stripped = line.strip()
        if in_headers and stripped.startswith("[") and stripped.endswith("]"):
            m = re.match(r'^\[(\w+)\s+"(.*)"\]$', stripped)
            if m:
                headers[m.group(1)] = m.group(2)
            continue
        if stripped or body_lines:
            in_headers = False
            body_lines.append(line)

    if not body_lines:
        body_text = re.sub(r'^\s*(?:\[\w+\s+"[^"]*"\]\s*)+', "", text)
    else:
        body_text = "\n".join(body_lines)

    cleaned = _strip_pgn_comments_and_variations(body_text)
    raw_tokens = cleaned.split()
    san_tokens = []
    results_set = {"1-0", "0-1", "1/2-1/2", "*"}

    for tok in raw_tokens:
        if tok in results_set:
            break
        if tok.startswith("$"):
            continue
        if re.fullmatch(r"\d+\.+", tok):
            continue
        tok = re.sub(r"^\d+\.+", "", tok).strip()
        if not tok or tok in results_set:
            continue
        san_tokens.append(tok)

    if not san_tokens:
        raise ValueError("No chess moves found in PGN text.")

    initial_fen = headers.get("FEN") or None
    return {
        "headers": headers,
        "initial_fen": initial_fen,
        "san_tokens": san_tokens,
    }


def san_to_uci_move(board_before, legal_moves, token):
    """Match a SAN (or UCI) token against legal_moves using FIDE SAN formatting."""
    if not token or not legal_moves:
        return None
    raw = token.strip()
    norm = raw.rstrip("+#!?")
    norm_upper_castle = norm.replace("0-0-0", "O-O-O").replace("0-0", "O-O")

    for lm in legal_moves:
        if raw.lower() == lm.lower() or norm.lower() == lm.lower():
            return lm
        cand_san = format_san_move(board_before, legal_moves, lm).rstrip("+#")
        if cand_san == norm_upper_castle:
            return lm
        if cand_san.replace("=", "") == norm_upper_castle.replace("=", ""):
            return lm
    return None


def compute_game_outcome(result, game_mode, human_color):
    """Classify finished game outcome relative to the human in PvAI, or PVP."""
    if game_mode != "PvAI":
        return "PVP"
    if result == "1/2-1/2":
        return "DRAW"
    if result == "1-0":
        return "WIN" if human_color == "WHITE" else "LOSS"
    if result == "0-1":
        return "WIN" if human_color == "BLACK" else "LOSS"
    return "OTHER"


def compute_elo_update(player_elo, opponent_elo, score, k_factor=32):
    """Calculate standard Elo rating update returning (new_elo, delta)."""
    p_elo = max(100, int(player_elo))
    o_elo = max(100, int(opponent_elo))
    expected = 1.0 / (1.0 + 10.0 ** ((o_elo - p_elo) / 400.0))
    delta = int(round(float(k_factor) * (float(score) - expected)))
    new_elo = max(100, p_elo + delta)
    return new_elo, new_elo - p_elo


def load_saved_games(path=DEFAULT_GAMES_PATH):
    """Load saved game records list (newest first)."""
    if not path or not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
    except Exception:
        pass
    return []


def save_completed_game_record(record, path=DEFAULT_GAMES_PATH, max_games=200):
    """Append a completed game record (newest first) to saved games JSON."""
    if not path or not isinstance(record, dict):
        return False
    entry = dict(record)
    entry.setdefault("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M"))
    games = load_saved_games(path)
    games.insert(0, entry)
    games = games[:max_games]
    try:
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(games, f, indent=2)
        return True
    except Exception:
        return False


def compute_player_stats(games):
    """Summarize total games and PvAI W/D/L win rate from saved game records."""
    total = len(games)
    pvai_games = [g for g in games if g.get("mode") == "PvAI"]
    wins = sum(1 for g in pvai_games if g.get("outcome") == "WIN")
    losses = sum(1 for g in pvai_games if g.get("outcome") == "LOSS")
    draws = sum(1 for g in pvai_games if g.get("outcome") == "DRAW")
    pvai_total = len(pvai_games)
    win_rate = round((wins / pvai_total) * 100.0, 1) if pvai_total else 0.0
    return {
        "total": total,
        "pvai_total": pvai_total,
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": win_rate,
    }


def generate_chess960_fen(seed=None):
    """Generate a FIDE Chess960 (Fischer Random) starting FEN with valid symmetry."""
    rng = random.Random(seed)
    slots = [None] * 8
    # 1. Opposite-color bishops
    slots[rng.choice([0, 2, 4, 6])] = "B"
    slots[rng.choice([1, 3, 5, 7])] = "B"
    # 2. Queen and two knights on remaining empty squares
    empty = [i for i, v in enumerate(slots) if v is None]
    q_idx = rng.choice(empty)
    slots[q_idx] = "Q"
    empty.remove(q_idx)
    n_slots = rng.sample(empty, 2)
    for idx in n_slots:
        slots[idx] = "N"
        empty.remove(idx)
    # 3. King strictly between the two rooks
    empty.sort()
    slots[empty[0]] = "R"
    slots[empty[1]] = "K"
    slots[empty[2]] = "R"

    white_rank = "".join(slots)
    black_rank = white_rank.lower()
    return f"{black_rank}/pppppppp/8/8/8/8/PPPPPPPP/{white_rank} w KQkq - 0 1"


_SOUND_SPECS = {
    "move": [(185.0, 42.0, 0.0, 0.065), (420.0, 85.0, 0.0, 0.035)],
    "capture": [(260.0, 50.0, 0.0, 0.080), (620.0, 95.0, 0.008, 0.055)],
    "castle": [(180.0, 48.0, 0.0, 0.055), (230.0, 52.0, 0.060, 0.065)],
    "check": [(220.0, 45.0, 0.0, 0.060), (880.0, 18.0, 0.010, 0.145)],
    "gameover": [(523.25, 10.0, 0.0, 0.220), (659.25, 9.0, 0.075, 0.240), (783.99, 8.0, 0.150, 0.280)],
}


def _synthesize_wav_samples(layers, sample_rate=22050):
    total_dur = max(delay + dur for _, _, delay, dur in layers) + 0.01
    n_samples = int(total_dur * sample_rate)
    buf = [0.0] * n_samples
    for freq, decay, delay, dur in layers:
        start_idx = int(delay * sample_rate)
        end_idx = min(n_samples, int((delay + dur) * sample_rate))
        for i in range(start_idx, end_idx):
            t = (i - start_idx) / sample_rate
            env = math.exp(-decay * t)
            # Warm wooden transient: fundamental + damped 2nd harmonic
            val = (
                0.70 * math.sin(2.0 * math.pi * freq * t)
                + 0.30 * math.sin(2.0 * math.pi * freq * 2.04 * t) * math.exp(-15.0 * t)
            ) * env
            buf[i] += val
    pcm = bytearray()
    for sample in buf:
        clamped = max(-0.95, min(0.95, sample * 0.65))
        pcm.extend(struct.pack("<h", int(clamped * 32767)))
    return bytes(pcm)


def ensure_sound_pack(sounds_dir=DEFAULT_SOUNDS_DIR):
    """Generate cached realistic wood chess .wav audio files using stdlib."""
    os.makedirs(sounds_dir, exist_ok=True)
    paths = {}
    for kind, layers in _SOUND_SPECS.items():
        wav_path = os.path.join(sounds_dir, f"{kind}.wav")
        if not os.path.exists(wav_path):
            pcm = _synthesize_wav_samples(layers)
            with wave.open(wav_path, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(22050)
                wf.writeframes(pcm)
        paths[kind] = wav_path
    return paths


def play_sound(kind, enabled=True):
    if not enabled:
        return

    resolved_kind = kind if kind in _SOUND_SPECS else "move"

    if winsound is not None:
        # Real Windows winsound exposes integer flags; mocked winsound in tests uses Beep
        is_real_winsound = isinstance(getattr(winsound, "SND_FILENAME", None), int) and isinstance(
            getattr(winsound, "SND_ASYNC", None), int
        )
        if is_real_winsound:
            try:
                wav_path = ensure_sound_pack()[resolved_kind]
                winsound.PlaySound(
                    wav_path,
                    winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
                )
                return
            except Exception:
                pass

        tones = {
            "move": (520, 35),
            "capture": (680, 50),
            "castle": (580, 45),
            "check": (880, 70),
            "gameover": (420, 110),
        }
        freq, dur = tones.get(kind, (500, 35))

        def _beep():
            try:
                winsound.Beep(freq, dur)
            except Exception:
                pass

        threading.Thread(target=_beep, daemon=True).start()
        return

    try:
        wav_path = ensure_sound_pack()[resolved_kind]
    except Exception:
        wav_path = None

    player = None
    if sys.platform == "darwin" and wav_path and shutil.which("afplay"):
        player = ["afplay", wav_path]
    elif wav_path and shutil.which("aplay"):
        player = ["aplay", "-q", wav_path]
    elif wav_path and shutil.which("paplay"):
        player = ["paplay", wav_path]

    if player:
        def _play_external():
            try:
                subprocess.Popen(
                    player,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception:
                pass

        threading.Thread(target=_play_external, daemon=True).start()


def parse_custom_time_control(minutes, increment):
    """Validate and format custom minutes + increment into (label, (secs, inc))."""
    mins = int(minutes)
    inc = int(increment)
    if mins < 1 or mins > 180 or inc < 0 or inc > 60:
        raise ValueError("Minutes must be 1..180 and increment must be 0..60 seconds.")
    return f"Custom ({mins}+{inc})", (mins * 60, inc)


def resolve_time_control_spec(name):
    """Return (base_seconds, increment) or None for preset or Custom (M+I) names."""
    if name in DEFAULT_TIME_CONTROLS:
        return DEFAULT_TIME_CONTROLS[name]
    match = re.fullmatch(r"Custom \((\d+)\+(\d+)\)", str(name or "").strip())
    if match:
        _, spec = parse_custom_time_control(match.group(1), match.group(2))
        return spec
    return None


def load_user_settings(path=DEFAULT_SETTINGS_PATH):
    """Load persisted Gambit preferences safely with defaults."""
    settings = dict(DEFAULT_USER_SETTINGS)
    if not path or not os.path.exists(path):
        return settings
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            for key, default_val in DEFAULT_USER_SETTINGS.items():
                if key in raw and type(raw[key]) is type(default_val):
                    settings[key] = raw[key]
    except Exception:
        pass
    return settings


def save_user_settings(settings, path=DEFAULT_SETTINGS_PATH):
    """Persist Gambit preferences to JSON cleanly."""
    if not path:
        return False
    merged = dict(DEFAULT_USER_SETTINGS)
    for key in DEFAULT_USER_SETTINGS:
        if key in settings:
            merged[key] = settings[key]
    try:
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(merged, f, indent=2)
        return True
    except Exception:
        return False


def generate_app_icon(ico_path=DEFAULT_APP_ICON_PATH):
    """Generate a crisp 32x32 32-bit BGRA Windows .ico chess emblem using stdlib."""
    size = 32
    crown_bitmap = [
        "................................",
        "................................",
        "................................",
        "................................",
        "..............XXXX..............",
        "..............XXXX..............",
        ".........XX...XXXX...XX.........",
        "........XXXX..XXXX..XXXX........",
        "........XXXX..XXXX..XXXX........",
        "....XX..XXXX..XXXX..XXXX..XX....",
        "...XXXX..XXXX.XXXX.XXXX..XXXX...",
        "...XXXX..XXXXXXXXXXXXXX..XXXX...",
        "....XXXXXXXXXXXXXXXXXXXXXXXX....",
        "....XXXXXXXXXXXXXXXXXXXXXXXX....",
        ".....XXXXXXXXXXXXXXXXXXXXXX.....",
        ".....XXXXXXXXXXXXXXXXXXXXXX.....",
        "......XXXXXXXXXXXXXXXXXXXX......",
        "......XXXXXXXXXXXXXXXXXXXX......",
        ".......XXXXXXXXXXXXXXXXXX.......",
        ".......XXXXXXXXXXXXXXXXXX.......",
        ".......GGGGGGGGGGGGGGGGGG.......",
        "......XXXXXXXXXXXXXXXXXXXX......",
        "......XXXXXXXXXXXXXXXXXXXX......",
        ".....GGGGGGGGGGGGGGGGGGGGGG.....",
        "....XXXXXXXXXXXXXXXXXXXXXXXX....",
        "....XXXXXXXXXXXXXXXXXXXXXXXX....",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
        "................................",
    ]

    pixels = bytearray()
    # BMP DIB stores rows bottom-up
    for row in range(size - 1, -1, -1):
        for col in range(size):
            border = row < 2 or row >= size - 2 or col < 2 or col >= size - 2
            cell = crown_bitmap[row][col]
            if cell == "X":
                r, g, b, a = (24, 26, 32, 255)
            elif cell == "G":
                r, g, b, a = (245, 158, 11, 255)
            elif border:
                r, g, b, a = (37, 99, 235, 255)
            else:
                light_sq = ((row // 7) + (col // 7)) % 2 == 0
                r, g, b, a = (238, 238, 210, 255) if light_sq else (118, 150, 86, 255)
            pixels.extend((b, g, r, a))

    and_mask = b"\x00" * (size * (size // 8))
    bih = struct.pack(
        "<IiiHHIIiiII",
        40,
        size,
        size * 2,
        1,
        32,
        0,
        len(pixels) + len(and_mask),
        0,
        0,
        0,
        0,
    )
    image_data = bih + bytes(pixels) + and_mask
    icon_dir = struct.pack("<HHH", 0, 1, 1)
    dir_entry = struct.pack(
        "<BBBBHHII",
        size,
        size,
        0,
        0,
        1,
        32,
        len(image_data),
        6 + 16,
    )

    parent = os.path.dirname(os.path.abspath(ico_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(ico_path, "wb") as f:
        f.write(icon_dir + dir_entry + image_data)
    return ico_path
