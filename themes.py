"""Themes, constants, and pure helper functions for Gambit Chess UI."""

import math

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
    "3D Sculpted",
    "Modern Minimal",
    "Classic Unicode",
)

SIDEBAR_THEMES = {
    "Obsidian Emerald": {
        "bg": "#080C10",
        "sidebar": "#10161D",
        "card": "#17202A",
        "border": "#253242",
        "text": "#F1F5F9",
        "muted": "#94A3B8",
        "accent_blue": "#10B981",
        "accent_primary_hover": "#059669",
        "accent_soft": "#34D399",
        "accent_badge_bg": "#0E332B",
        "accent_badge_fg": "#34D399",
        "accent_green": "#059669",
        "accent_red": "#EF4444",
        "btn_bg": "#1F2A36",
        "btn_active": "#2B3A4B",
        "list_bg": "#0C1117",
        "graph_top": "#162428",
        "graph_bottom": "#0B1115",
        "headline_white": "#4ADE80",
        "headline_black": "#FB7185",
        "headline_equal": "#E2E8F0",
        "ai_eval_fg": "#E2E8F0",
        "mat_black_fg": "#CBD5E1",
        "disabled_fg": "#64748B",
    },
    "Midnight Indigo": {
        "bg": "#0A0E1A",
        "sidebar": "#11182A",
        "card": "#1A233B",
        "border": "#2B3A5C",
        "text": "#F1F5F9",
        "muted": "#94A3B8",
        "accent_blue": "#3B82F6",
        "accent_primary_hover": "#2563EB",
        "accent_soft": "#93C5FD",
        "accent_badge_bg": "#172E52",
        "accent_badge_fg": "#60A5FA",
        "accent_green": "#10B981",
        "accent_red": "#EF4444",
        "btn_bg": "#232E4B",
        "btn_active": "#314068",
        "list_bg": "#0D1322",
        "graph_top": "#1B2947",
        "graph_bottom": "#0C1428",
        "headline_white": "#4ADE80",
        "headline_black": "#FB7185",
        "headline_equal": "#E2E8F0",
        "ai_eval_fg": "#E2E8F0",
        "mat_black_fg": "#CBD5E1",
        "disabled_fg": "#64748B",
    },
    "Royal Amethyst": {
        "bg": "#0D0916",
        "sidebar": "#151024",
        "card": "#201836",
        "border": "#362859",
        "text": "#F5F3FF",
        "muted": "#A78BFA",
        "accent_blue": "#8B5CF6",
        "accent_primary_hover": "#7C3AED",
        "accent_soft": "#DDD6FE",
        "accent_badge_bg": "#2E1A59",
        "accent_badge_fg": "#C4B5FD",
        "accent_green": "#10B981",
        "accent_red": "#F43F5E",
        "btn_bg": "#2A2045",
        "btn_active": "#392C5E",
        "list_bg": "#100B1C",
        "graph_top": "#281D46",
        "graph_bottom": "#110B1F",
        "headline_white": "#4ADE80",
        "headline_black": "#FB7185",
        "headline_equal": "#EDE9FE",
        "ai_eval_fg": "#EDE9FE",
        "mat_black_fg": "#DDD6FE",
        "disabled_fg": "#6D5E96",
    },
    "Warm Espresso": {
        "bg": "#110C09",
        "sidebar": "#1A130F",
        "card": "#251C16",
        "border": "#3F3026",
        "text": "#FAF5F0",
        "muted": "#B8A89A",
        "accent_blue": "#F59E0B",
        "accent_primary_hover": "#D97706",
        "accent_soft": "#FDE68A",
        "accent_badge_bg": "#472A09",
        "accent_badge_fg": "#FBBF24",
        "accent_green": "#16A34A",
        "accent_red": "#EF4444",
        "btn_bg": "#32261E",
        "btn_active": "#453429",
        "list_bg": "#140E0B",
        "graph_top": "#2B2018",
        "graph_bottom": "#130D09",
        "headline_white": "#4ADE80",
        "headline_black": "#FB7185",
        "headline_equal": "#F5F5F4",
        "ai_eval_fg": "#F5E6D3",
        "mat_black_fg": "#D6C5B3",
        "disabled_fg": "#78716C",
    },
    "Sunset Crimson": {
        "bg": "#120A0E",
        "sidebar": "#1C1016",
        "card": "#271720",
        "border": "#422735",
        "text": "#FFF1F2",
        "muted": "#FDA4AF",
        "accent_blue": "#E11D48",
        "accent_primary_hover": "#BE123C",
        "accent_soft": "#FDA4AF",
        "accent_badge_bg": "#4C1024",
        "accent_badge_fg": "#FB7185",
        "accent_green": "#10B981",
        "accent_red": "#EF4444",
        "btn_bg": "#331F2A",
        "btn_active": "#472B3A",
        "list_bg": "#150C11",
        "graph_top": "#301924",
        "graph_bottom": "#140A0F",
        "headline_white": "#4ADE80",
        "headline_black": "#FB7185",
        "headline_equal": "#FFE4E6",
        "ai_eval_fg": "#FFE4E6",
        "mat_black_fg": "#FECDD3",
        "disabled_fg": "#885468",
    },
    "Arctic Light": {
        "bg": "#0F172A",
        "sidebar": "#F8FAFC",
        "card": "#FFFFFF",
        "border": "#DCE4EE",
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
        "list_bg": "#F1F5F9",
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
        "light": "#EEEED5",
        "dark": "#739552",
        "selected": "#F6F669",
        "last_light": "#F5F682",
        "last_dark": "#BACA44",
        "check": "#E04F5F",
        "dot_light": "#7B9361",
        "dot_dark": "#4A6B35",
        "ring": "#3D5A2A",
        "frame": "#202A22",
        "plinth": "#141D16",
    },
    "Walnut Wood": {
        "light": "#F2DCB8",
        "dark": "#B2825A",
        "selected": "#FDE68A",
        "last_light": "#EAD57B",
        "last_dark": "#C69F4B",
        "check": "#E04F5F",
        "dot_light": "#A58A68",
        "dot_dark": "#7B573B",
        "ring": "#5E3F27",
        "frame": "#3A2619",
        "plinth": "#26180F",
    },
    "Emerald Marble": {
        "light": "#ECFDF5",
        "dark": "#3E7B63",
        "selected": "#FACC15",
        "last_light": "#D9F99D",
        "last_dark": "#65A36A",
        "check": "#E11D48",
        "dot_light": "#6EA38B",
        "dot_dark": "#285945",
        "ring": "#1A3E2F",
        "frame": "#183028",
        "plinth": "#0E1E19",
    },
    "Cherry Mahogany": {
        "light": "#F7E3C6",
        "dark": "#8C3B2B",
        "selected": "#FDE047",
        "last_light": "#F0D18A",
        "last_dark": "#B55D3C",
        "check": "#FB7185",
        "dot_light": "#AD7560",
        "dot_dark": "#62251A",
        "ring": "#4A1A11",
        "frame": "#421B14",
        "plinth": "#2A100B",
    },
    "Slate Blue": {
        "light": "#E2E8F0",
        "dark": "#7C97A8",
        "selected": "#93C5FD",
        "last_light": "#BAE6FD",
        "last_dark": "#5F92B8",
        "check": "#E04F5F",
        "dot_light": "#7690A0",
        "dot_dark": "#4B6576",
        "ring": "#354B59",
        "frame": "#1E293B",
        "plinth": "#0F172A",
    },
    "Tournament Charcoal": {
        "light": "#E4E6EB",
        "dark": "#5F6B7A",
        "selected": "#FDE047",
        "last_light": "#E5E79D",
        "last_dark": "#9CA85E",
        "check": "#E04F5F",
        "dot_light": "#848C98",
        "dot_dark": "#434E5C",
        "ring": "#2B3440",
        "frame": "#1F242D",
        "plinth": "#12161C",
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


def get_3d_board_params(width, height, top_margin=46):
    """Compute perspective board layout parameters for the 3D tilted chessboard."""
    avail_h = max(100, height - top_margin - 26)
    avail_w = max(100, width - 24)
    front_w = min(avail_w, avail_h * 1.18)
    top_w = front_w * 0.72
    board_h = min(avail_h, front_w * 0.80)
    top_y = top_margin + (avail_h - board_h) / 2.0
    cx = width / 2.0
    slab_h = max(10.0, front_w * 0.048)
    return front_w, top_w, board_h, top_y, cx, slab_h


def project_3d_grid(col_f, row_f, width, height, top_margin=46):
    """Project continuous 8x8 board coordinates [0..8] onto 3D perspective canvas coordinates."""
    front_w, top_w, board_h, top_y, cx, _ = get_3d_board_params(width, height, top_margin)
    v = max(0.0, min(1.0, row_f / 8.0))
    pv = v * (0.76 + 0.24 * v)
    row_w = top_w + (front_w - top_w) * pv
    u = (col_f - 4.0) / 8.0
    x = cx + u * row_w
    y = top_y + pv * board_h
    return x, y, row_w / 8.0


def get_square_quad_3d(disp_row, disp_col, width, height, top_margin=46):
    """Return (tl, tr, br, bl, cx, cy, local_sq_size) for a displayed square in 3D view."""
    tl = project_3d_grid(disp_col, disp_row, width, height, top_margin)[:2]
    tr = project_3d_grid(disp_col + 1, disp_row, width, height, top_margin)[:2]
    br = project_3d_grid(disp_col + 1, disp_row + 1, width, height, top_margin)[:2]
    bl = project_3d_grid(disp_col, disp_row + 1, width, height, top_margin)[:2]
    cx, cy, local_scale = project_3d_grid(disp_col + 0.5, disp_row + 0.5, width, height, top_margin)
    return tl, tr, br, bl, cx, cy, local_scale


def unproject_3d_point(x, y, width, height, top_margin=46):
    """Inverse-map a canvas (x, y) click back to (disp_row, disp_col) on the 3D board."""
    front_w, top_w, board_h, top_y, cx, _ = get_3d_board_params(width, height, top_margin)
    norm_y = (y - top_y) / max(1.0, board_h)
    if norm_y < 0.0 or norm_y > 1.0:
        return None
    disc = 0.76 * 0.76 + 4.0 * 0.24 * norm_y
    v = (-0.76 + math.sqrt(max(0.0, disc))) / (2.0 * 0.24)
    disp_row = min(7, max(0, int(v * 8.0)))
    row_w = top_w + (front_w - top_w) * norm_y
    u = (x - cx) / max(1.0, row_w)
    if u < -0.5 or u > 0.5:
        return None
    disp_col = min(7, max(0, int((u + 0.5) * 8.0)))
    return disp_row, disp_col
