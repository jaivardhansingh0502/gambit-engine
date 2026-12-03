"""Themes, constants, and pure helper functions for Gambit Chess UI."""

from chess_utils import DEFAULT_TIME_CONTROLS

GAME_OVER_STATUSES = (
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
)

MODE_PVP = "PvP"
MODE_PVAI = "PvAI"
MODE_PUZZLE = "Puzzle"
MODE_AIVAI = "AIvAI"
MODE_LAN = "LAN"

HUMAN_COLOR_WHITE = "WHITE"
HUMAN_COLOR_BLACK = "BLACK"

GAME_MODE_LABELS = {
    MODE_PVP: "Player vs Player (PvP)",
    MODE_PVAI: "Player vs AI (PvAI)",
    MODE_PUZZLE: "Training & Puzzles",
    MODE_AIVAI: "AI vs AI (Spectator)",
    MODE_LAN: "LAN Multiplayer",
}

TIME_CONTROLS = dict(DEFAULT_TIME_CONTROLS)

SETTINGS_AUTO = "__AUTO__"

BOT_PERSONALITIES = {
    "Rookie Leo (650)": {
        "elo": 650, "depth": 1, "time_limit": 0.25, "style": "casual", "blunder_rate": 0.35,
        "tagline": "Friendly beginner bot that occasionally slips",
    },
    "Tactician Mira (1050)": {
        "elo": 1050, "depth": 2, "time_limit": 0.45, "style": "tactical", "blunder_rate": 0.14,
        "tagline": "Fast tactical bot that spots quick captures",
    },
    "Tal Bot (1450)": {
        "elo": 1450, "depth": 4, "time_limit": 1.1, "style": "aggressive", "blunder_rate": 0.04,
        "tagline": "Aggressive forward & sacrifice attacker",
    },
    "Iron Tigran (1550)": {
        "elo": 1550, "depth": 4, "time_limit": 1.2, "style": "defensive", "blunder_rate": 0.02,
        "tagline": "Solid defensive positional grinder",
    },
    "Endgame Aria (1750)": {
        "elo": 1750, "depth": 5, "time_limit": 1.8, "style": "endgame", "blunder_rate": 0.0,
        "tagline": "Loves clean endgames & accurate mop-up",
    },
    "Grandmaster Rex (2050)": {
        "elo": 2050, "depth": 6, "time_limit": 2.5, "style": "master", "blunder_rate": 0.0,
        "tagline": "Full C++ search power with opening book",
    },
}

AI_DIFFICULTY_DEPTHS = {
    "Easy (Depth 2)": 2,
    "Medium (Depth 4)": 4,
    "Hard (Depth 6)": 6,
    **{k: v["depth"] for k, v in BOT_PERSONALITIES.items()},
}

AI_DIFFICULTY_TIME_LIMITS = {
    "Easy (Depth 2)": 0.4,
    "Medium (Depth 4)": 1.5,
    "Hard (Depth 6)": 2.5,
    **{k: v["time_limit"] for k, v in BOT_PERSONALITIES.items()},
}

_CLASSIC_ELOS = {
    "Easy (Depth 2)": 800,
    "Medium (Depth 4)": 1350,
    "Hard (Depth 6)": 1850,
}


def get_bot_profile(difficulty_name):
    """Return depth, time limit, Elo, style, and blunder_rate for any AI difficulty or named bot."""
    if difficulty_name in BOT_PERSONALITIES:
        return dict(BOT_PERSONALITIES[difficulty_name])
    return {
        "elo": _CLASSIC_ELOS.get(difficulty_name, 1350),
        "depth": AI_DIFFICULTY_DEPTHS.get(difficulty_name, 4),
        "time_limit": AI_DIFFICULTY_TIME_LIMITS.get(difficulty_name, 1.5),
        "style": "balanced",
        "blunder_rate": 0.0,
        "tagline": difficulty_name,
    }

PIECE_STYLES = (
    "Vector Staunton",
    "Modern Minimal",
    "Classic Unicode",
)

SIDEBAR_THEMES = {
    "Obsidian Emerald": {
        "bg": "#0D1012",
        "sidebar": "#15191D",
        "card": "#1D2329",
        "border": "#2B333C",
        "text": "#F3F4F6",
        "muted": "#9CA3AF",
        "accent_blue": "#0D9488",
        "accent_primary_hover": "#0F766E",
        "accent_soft": "#5EEAD4",
        "accent_badge_bg": "#113832",
        "accent_badge_fg": "#2DD4BF",
        "accent_green": "#059669",
        "accent_red": "#DC2626",
        "btn_bg": "#262D35",
        "btn_active": "#323B46",
        "list_bg": "#101417",
        "graph_top": "#1B2228",
        "graph_bottom": "#0F1316",
        "headline_white": "#4ADE80",
        "headline_black": "#F87171",
        "headline_equal": "#E5E7EB",
        "ai_eval_fg": "#E2E8F0",
        "mat_black_fg": "#CBD5E1",
        "disabled_fg": "#6B7280",
    },
    "Midnight Indigo": {
        "bg": "#0F1219",
        "sidebar": "#171B26",
        "card": "#202636",
        "border": "#303952",
        "text": "#F3F4F6",
        "muted": "#9CA3AF",
        "accent_blue": "#2563EB",
        "accent_primary_hover": "#1D4ED8",
        "accent_soft": "#93C5FD",
        "accent_badge_bg": "#1E3A5F",
        "accent_badge_fg": "#60A5FA",
        "accent_green": "#059669",
        "accent_red": "#DC2626",
        "btn_bg": "#2A3144",
        "btn_active": "#38415A",
        "list_bg": "#121620",
        "graph_top": "#1E293B",
        "graph_bottom": "#0F172A",
        "headline_white": "#4ADE80",
        "headline_black": "#F87171",
        "headline_equal": "#E5E7EB",
        "ai_eval_fg": "#E2E8F0",
        "mat_black_fg": "#CBD5E1",
        "disabled_fg": "#6B7280",
    },
    "Warm Espresso": {
        "bg": "#120E0C",
        "sidebar": "#1C1613",
        "card": "#261F1B",
        "border": "#3B302A",
        "text": "#F5F5F4",
        "muted": "#A8A29E",
        "accent_blue": "#D97706",
        "accent_primary_hover": "#B45309",
        "accent_soft": "#FCD34D",
        "accent_badge_bg": "#45270A",
        "accent_badge_fg": "#FBBF24",
        "accent_green": "#15803D",
        "accent_red": "#DC2626",
        "btn_bg": "#322823",
        "btn_active": "#443730",
        "list_bg": "#15100E",
        "graph_top": "#2A211C",
        "graph_bottom": "#14100D",
        "headline_white": "#4ADE80",
        "headline_black": "#F87171",
        "headline_equal": "#F5F5F4",
        "ai_eval_fg": "#F5E6D3",
        "mat_black_fg": "#D6C5B3",
        "disabled_fg": "#78716C",
    },
    "Arctic Light": {
        "bg": "#11161D",
        "sidebar": "#F1F5F9",
        "card": "#FFFFFF",
        "border": "#CBD5E1",
        "text": "#0F172A",
        "muted": "#475569",
        "accent_blue": "#0D9488",
        "accent_primary_hover": "#0F766E",
        "accent_soft": "#0F766E",
        "accent_badge_bg": "#CCFBF1",
        "accent_badge_fg": "#0F766E",
        "accent_green": "#059669",
        "accent_red": "#DC2626",
        "btn_bg": "#E2E8F0",
        "btn_active": "#CBD5E1",
        "list_bg": "#F8FAFC",
        "graph_top": "#E2E8F0",
        "graph_bottom": "#CBD5E1",
        "headline_white": "#15803D",
        "headline_black": "#B91C1C",
        "headline_equal": "#1E293B",
        "ai_eval_fg": "#1E293B",
        "mat_black_fg": "#334155",
        "disabled_fg": "#94A3B8",
    },
}

THEME = dict(SIDEBAR_THEMES["Obsidian Emerald"])

BOARD_THEMES = {
    "Classic Green": {
        "light": "#EEEED2",
        "dark": "#769656",
        "selected": "#F6F669",
        "last_light": "#F5F682",
        "last_dark": "#BACA44",
        "check": "#E05252",
        "dot_light": "#7B9361",
        "dot_dark": "#4A6B35",
        "ring": "#3D5A2A",
    },
    "Walnut Wood": {
        "light": "#F0D9B5",
        "dark": "#B58863",
        "selected": "#F6E58D",
        "last_light": "#E6D27A",
        "last_dark": "#C2A14D",
        "check": "#E05252",
        "dot_light": "#A58A68",
        "dot_dark": "#7B573B",
        "ring": "#6D4C32",
    },
    "Slate Blue": {
        "light": "#DEE3E6",
        "dark": "#8CA2AD",
        "selected": "#93C5FD",
        "last_light": "#BAE6FD",
        "last_dark": "#6B9EC2",
        "check": "#E05252",
        "dot_light": "#7690A0",
        "dot_dark": "#526B7A",
        "ring": "#3E5664",
    },
    "Tournament Charcoal": {
        "light": "#DCDCDC",
        "dark": "#6E7887",
        "selected": "#FDE047",
        "last_light": "#E5E79D",
        "last_dark": "#9CA85E",
        "check": "#E05252",
        "dot_light": "#848C98",
        "dot_dark": "#4B5563",
        "ring": "#374151",
    },
}


def can_human_interact(game_mode, white_turn, human_color=HUMAN_COLOR_WHITE):
    if game_mode == MODE_AIVAI:
        return False
    if game_mode == MODE_PVP:
        return True
    return white_turn if human_color == HUMAN_COLOR_WHITE else (not white_turn)


def should_ai_move_for_turn(game_mode, status, turn, human_color=HUMAN_COLOR_WHITE):
    if status in GAME_OVER_STATUSES:
        return False
    if game_mode == MODE_AIVAI:
        return True
    if game_mode != MODE_PVAI:
        return False
    return turn != human_color


def board_to_display_coords(row, col, flipped=False):
    return (7 - row, 7 - col) if flipped else (row, col)


def display_to_board_coords(disp_row, disp_col, flipped=False):
    return (7 - disp_row, 7 - disp_col) if flipped else (disp_row, disp_col)


def format_clock_time(seconds):
    if seconds is None:
        return "∞"
    seconds = max(0.0, float(seconds))
    if seconds < 10.0:
        return f"0:{seconds:04.1f}"
    total_secs = int(seconds)
    mins, secs = divmod(total_secs, 60)
    return f"{mins:02d}:{secs:02d}"


def is_own_piece(piece, white_turn):
    if piece in (".", " "):
        return False
    return piece.isupper() if white_turn else piece.islower()


def notation_to_coords(square):
    col = ord(square[0]) - ord("a")
    row = 8 - int(square[1])
    return row, col


def compute_advantage_ratio(score, max_pawns=10.0):
    clamped = max(-max_pawns, min(max_pawns, float(score)))
    return 0.5 + (clamped / max_pawns) * 0.45


def square_to_notation(row, col):
    file_char = chr(ord("a") + col)
    rank_char = str(8 - row)
    return file_char + rank_char


def find_king_square(board, white_turn):
    target = "K" if white_turn else "k"
    for row in range(len(board)):
        for col in range(len(board[row])):
            if board[row][col] == target:
                return square_to_notation(row, col)
    return None


def get_promotion_map(moves):
    return {
        move[4].lower(): move
        for move in moves
        if len(move) >= 5 and move[4].lower() in "qrbn"
    }


def format_status_text(
    game_status,
    white_turn,
    engine_busy,
    game_mode=MODE_PVAI,
    human_color=HUMAN_COLOR_WHITE,
    aivai_paused=False
):
    if game_mode == MODE_AIVAI and game_status not in GAME_OVER_STATUSES:
        side = "White" if white_turn else "Black"
        if aivai_paused:
            return f"AI vs AI (Paused) — {side} to move (Play or Analyze)", "#34D399"
        return f"{side} AI thinking..." if engine_busy else f"AI vs AI — {side} to move", "#60A5FA"

    if game_mode == MODE_LAN and game_status not in GAME_OVER_STATUSES:
        is_local = (
            (white_turn and human_color == HUMAN_COLOR_WHITE)
            or ((not white_turn) and human_color == HUMAN_COLOR_BLACK)
        )
        side = "White" if white_turn else "Black"
        if game_status == "CHECK":
            return (f"{side} to move (Your turn) — CHECK" if is_local else f"{side} to move (Opponent) — CHECK"), "#F87171"
        return (f"LAN — {side} (Your turn)" if is_local else f"LAN — Waiting for {side}..."), ("#4ADE80" if is_local else "#60A5FA")

    ai_turn = (
        game_mode == MODE_PVAI
        and ((white_turn and human_color == HUMAN_COLOR_BLACK)
             or ((not white_turn) and human_color == HUMAN_COLOR_WHITE))
    )
    if ai_turn and engine_busy and game_status not in GAME_OVER_STATUSES:
        side = "White" if white_turn else "Black"
        return f"{side} — AI thinking...", "#60A5FA"

    if game_status == "CHECK":
        text = "White to move — CHECK" if white_turn else "Black to move — CHECK"
        return text, "#F87171"

    if game_status == "CHECKMATE":
        text = "CHECKMATE — Black wins" if white_turn else "CHECKMATE — White wins"
        return text, "#F87171"

    if game_status == "STALEMATE":
        return "STALEMATE — Draw", "#FBBF24"
    if game_status == "DRAW_INSUFFICIENT_MATERIAL":
        return "DRAW — Insufficient Material", "#FBBF24"
    if game_status == "DRAW_FIFTY_MOVE":
        return "DRAW — 50-Move Rule", "#FBBF24"
    if game_status == "DRAW_THREEFOLD_REPETITION":
        return "DRAW — Threefold Repetition", "#FBBF24"
    if game_status == "DRAW_AGREED":
        return "DRAW — Agreed", "#FBBF24"
    if game_status == "RESIGNED_WHITE":
        return "White resigned — Black wins", "#F87171"
    if game_status == "RESIGNED_BLACK":
        return "Black resigned — White wins", "#F87171"
    if game_status == "TIMEOUT_WHITE":
        return "Time out — Black wins", "#F87171"
    if game_status == "TIMEOUT_BLACK":
        return "Time out — White wins", "#F87171"

    text = "White to move" if white_turn else "Black to move"
    return text, "#F3F4F6"


def get_board_geometry(width, height, top_margin=44):
    available_height = max(80, height - top_margin - 12)
    board_size = max(80, min(width - 16, available_height))
    square_size = board_size / 8
    offset_x = (width - board_size) / 2
    offset_y = top_margin + (available_height - board_size) / 2
    return board_size, square_size, offset_x, offset_y
