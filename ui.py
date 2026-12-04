
import os
import random
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox

from ai import (
    AI,
    ExternalUCIEngine,
    analyze_position_with_engine,
    choose_personality_cpp_move,
    get_cpp_best_move,
    get_engine_evaluation,
    get_fen,
    get_multi_pv_with_engine,
    get_position,
    send_move_to_engine,
    set_fen,
)
from chess_utils import (
    DEFAULT_APP_ICON_PATH,
    DEFAULT_GAMES_PATH,
    DEFAULT_SETTINGS_PATH,
    DEFAULT_TIME_CONTROLS,
    STANDARD_START_FEN,
    build_pgn,
    calculate_accuracy,
    classify_cp_loss,
    compute_elo_update,
    compute_game_outcome,
    compute_player_stats,
    detect_opening_name,
    format_captured_tray,
    format_san_move,
    generate_app_icon,
    generate_chess960_fen,
    get_captured_piece,
    get_engine_path,
    load_saved_games,
    load_user_settings,
    parse_custom_time_control,
    parse_pgn_text,
    pgn_result,
    play_sound,
    resolve_time_control_spec,
    san_to_uci_move,
    save_completed_game_record,
    save_user_settings,
)
from drills import get_training_deck
from evaluation import (
    analyze_material,
    evaluate_board,
    format_evaluation_summary,
)
from lan_net import (
    DEFAULT_LAN_PORT,
    HttpRoomSession,
    LANSession,
    SerialSession,
    get_local_ip_addresses,
    normalize_server_url,
)
from mobile_server import InternetTunnelManager
from puzzles import PUZZLES
from themes import (
    AI_DIFFICULTY_DEPTHS,
    AI_DIFFICULTY_TIME_LIMITS,
    BOARD_THEMES,
    BOT_PERSONALITIES,
    GAME_MODE_LABELS,
    GAME_OVER_STATUSES,
    HUMAN_COLOR_BLACK,
    HUMAN_COLOR_WHITE,
    MODE_AIVAI,
    MODE_LAN,
    MODE_PUZZLE,
    MODE_PVAI,
    MODE_PVP,
    PIECE_STYLES,
    SETTINGS_AUTO,
    SIDEBAR_THEMES,
    THEME,
    TIME_CONTROLS,
    board_to_display_coords,
    can_human_interact,
    compute_advantage_ratio,
    display_to_board_coords,
    find_king_square,
    format_clock_time,
    format_status_text,
    get_3d_board_params,
    get_board_geometry,
    get_bot_profile,
    get_promotion_map,
    get_square_quad_3d,
    is_own_piece,
    notation_to_coords,
    project_3d_grid,
    should_ai_move_for_turn,
    square_to_notation,
    unproject_3d_point,
)
from ui_analysis import UIAnalysisMixin
from ui_board import draw_board_piece
from ui_dialogs import UIDialogsMixin
from ui_pages import UIPagesMixin


class GambitUI(UIAnalysisMixin, UIDialogsMixin, UIPagesMixin):

    def __init__(
        self,
        root,
        game_mode=None,
        prompt_mode_on_start=True,
        human_color=HUMAN_COLOR_WHITE,
        time_control=None,
        settings_path=SETTINGS_AUTO,
        games_path=SETTINGS_AUTO
    ):
        self.root = root
        self.root.title("Gambit Chess")
        self.root.minsize(880, 620)

        if settings_path == SETTINGS_AUTO:
            self.settings_path = DEFAULT_SETTINGS_PATH if prompt_mode_on_start else None
        else:
            self.settings_path = settings_path

        if games_path == SETTINGS_AUTO:
            self.games_path = DEFAULT_GAMES_PATH if prompt_mode_on_start else None
        else:
            self.games_path = games_path

        saved_prefs = (
            load_user_settings(self.settings_path)
            if self.settings_path
            else {}
        )

        pref_sidebar_theme = saved_prefs.get("sidebar_theme")
        self.sidebar_theme_name = (
            pref_sidebar_theme
            if pref_sidebar_theme in SIDEBAR_THEMES
            else "Obsidian Emerald"
        )
        self.theme = dict(SIDEBAR_THEMES[self.sidebar_theme_name])
        self.show_eval_bar = bool(saved_prefs.get("show_eval_bar", True))
        pref_piece_style = saved_prefs.get("piece_style", "Vector Staunton")
        self.piece_style = pref_piece_style if pref_piece_style in PIECE_STYLES else "Vector Staunton"
        self.blindfold_mode = bool(saved_prefs.get("blindfold_mode", False))
        self.board_3d_mode = bool(saved_prefs.get("board_3d_mode", False))
        self.auto_flip_pvp = bool(saved_prefs.get("auto_flip_pvp", True))
        self.external_uci_path = str(saved_prefs.get("external_uci_path", "") or "")
        self.external_uci_name = str(saved_prefs.get("external_uci_name", "") or "")
        self.use_external_uci = bool(saved_prefs.get("use_external_uci", False))
        self._external_uci_client = None
        self.lan_session = None
        self._lan_connected = False
        self._lan_waiting_port = None
        default_nick = (os.environ.get("USERNAME") or os.environ.get("USER") or "Player")[:18]
        self.player_name = str(saved_prefs.get("player_name", "") or default_nick)
        self.relay_server_url = str(saved_prefs.get("relay_server_url", "") or "")
        self._lan_peer_name = "Opponent"
        self._lan_ping_ms = None
        self._lan_chat_log = []
        self._lan_unread_chat = 0
        self._lan_chat_win = None
        self._lan_ping_after_id = None
        self.training_category = "Tactics"
        self.drill_solved = int(saved_prefs.get("drill_solved", 0))
        self.variation_mode = False
        self.variation_anchor = None
        self.variation_moves = []
        self.variation_san = []
        self.variation_snapshots = []
        self.variation_view_idx = -1
        self.aivai_paused = False
        self.aivai_stop_index = None
        self.root.configure(bg=self.theme["bg"])

        try:
            if sys.platform.startswith("win"):
                if not os.path.exists(DEFAULT_APP_ICON_PATH):
                    generate_app_icon(DEFAULT_APP_ICON_PATH)
                if os.path.exists(DEFAULT_APP_ICON_PATH):
                    self.root.iconbitmap(DEFAULT_APP_ICON_PATH)
        except Exception:
            pass

        self._game_saved = False
        self._game_generation = 0
        self.autoplaying = False
        self._autoplay_after_id = None
        self.puzzle_index = 0
        self.puzzle_step = 0
        self.puzzle_streak = 0
        self.puzzle_solved = int(saved_prefs.get("puzzle_solved", 0))
        self.puzzle_best_streak = int(saved_prefs.get("puzzle_best_streak", 0))
        self.elo_rating = int(saved_prefs.get("elo_rating", 1200))
        self.elo_peak = max(self.elo_rating, int(saved_prefs.get("elo_peak", 1200)))
        self.puzzle_rush_best = int(saved_prefs.get("puzzle_rush_best", 0))
        self.puzzle_survival_best = int(saved_prefs.get("puzzle_survival_best", 0))
        self._rush_active = False
        self._rush_score = 0
        self._rush_strikes = 0
        self._rush_end_time = 0.0
        self._rush_after_id = None
        self._tunnel_mgr = InternetTunnelManager()
        self.puzzle_feedback = ""
        self.hint_moves = []

        self.engine = self._spawn_engine_process()
        self.ai = AI(self.engine)

        self.prompt_mode_on_start = prompt_mode_on_start
        pref_mode = saved_prefs.get("game_mode")
        if game_mode in GAME_MODE_LABELS:
            self.game_mode = game_mode
        elif pref_mode in GAME_MODE_LABELS:
            self.game_mode = pref_mode
        else:
            self.game_mode = MODE_PVAI

        pref_color = saved_prefs.get("human_color")
        if human_color in (HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK) and (
            game_mode is not None or not self.settings_path or pref_color not in (HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK)
        ):
            self.human_color = human_color
        elif pref_color in (HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK):
            self.human_color = pref_color
        else:
            self.human_color = HUMAN_COLOR_WHITE

        self.board_flipped = (
            self.game_mode == MODE_PVAI
            and self.human_color == HUMAN_COLOR_BLACK
        )

        chosen_tc = time_control if time_control is not None else saved_prefs.get("time_control", "Untimed")
        resolved_spec = resolve_time_control_spec(chosen_tc)
        if chosen_tc not in TIME_CONTROLS and resolved_spec is not None:
            TIME_CONTROLS[chosen_tc] = resolved_spec
        self.time_control_name = chosen_tc if chosen_tc in TIME_CONTROLS else "Untimed"
        self.white_time = None
        self.black_time = None
        self._clock_last_tick = None
        self._clock_after_id = None
        self._in_modal = False

        self.engine_eval = 0
        self.ai_eval_cp = 0
        self.current_eval_score = 0.0

        self.board = []
        self.legal_moves = []
        self.selected_square = None
        self.selected_moves = []
        self.last_move = None
        self.white_turn = True
        self.move_history = []
        self.san_history = []
        self.captured_by_white = []
        self.captured_by_black = []
        self.initial_fen = STANDARD_START_FEN
        self.position_history = []
        self.view_index = -1
        self.animating = False
        self._anim_after_id = None
        self._pending_live_animate = False
        self._drag_state = None
        self._right_drag_start = None
        self.user_arrows = []
        self.highlighted_squares = set()
        self.premove = None
        self._premove_selected = None
        pref_theme = saved_prefs.get("board_theme")
        self.board_theme_name = pref_theme if pref_theme in BOARD_THEMES else "Classic Green"
        self.eval_history = []
        self.opening_name = "Starting Position"
        self.review_annotations = []
        self.review_summary = None
        self.review_busy = False
        self.review_best_move = None
        self.hint_move = None
        if "sound_enabled" in saved_prefs:
            self.sound_enabled = bool(saved_prefs["sound_enabled"])
        else:
            self.sound_enabled = bool(prompt_mode_on_start)
        pref_diff = saved_prefs.get("difficulty")
        self._initial_difficulty = (
            pref_diff if pref_diff in AI_DIFFICULTY_DEPTHS else "Medium (Depth 4)"
        )
        self.game_status = "NORMAL"
        self.engine_busy = True
        self.closing = False
        self.engine_lock = threading.Lock()

        self.main_frame = tk.Frame(root, bg=self.theme["bg"])
        self.main_frame.pack(fill="both", expand=True)

        self._build_nav_rail(self.main_frame)
        self.sub_page_frame = tk.Frame(self.main_frame, bg=self.theme["bg"])
        self.play_page_frame = tk.Frame(self.main_frame, bg=self.theme["bg"])
        self.play_page_frame.pack(side="left", fill="both", expand=True)

        self.board_area_frame = tk.Frame(self.play_page_frame, bg=self.theme["bg"])
        self.board_area_frame.pack(side="left", fill="both", expand=True, padx=(10, 8), pady=12)

        self.board_eval_bar = tk.Canvas(
            self.board_area_frame,
            width=18,
            bg=self.theme["list_bg"],
            highlightthickness=1,
            highlightbackground=self.theme["border"]
        )
        if self.show_eval_bar:
            self.board_eval_bar.pack(side="left", fill="y", padx=(0, 8), pady=(44, 12))
        self.board_eval_bar.bind("<Configure>", lambda _e: self._draw_board_eval_bar(self.current_eval_score))

        self.canvas = tk.Canvas(
            self.board_area_frame,
            bg=self.theme["bg"],
            highlightthickness=0
        )
        self.canvas.pack(side="left", fill="both", expand=True)

        self.history_frame = tk.Frame(
            self.play_page_frame,
            width=364,
            bg=self.theme["sidebar"],
            highlightthickness=1,
            highlightbackground=self.theme["border"]
        )
        self.history_frame.pack(side="right", fill="y", padx=(0, 12), pady=12)
        self.history_frame.pack_propagate(False)

        # ---- Clean Top Header (Minimal: Brand + Mode Pill + Sound + Modes shortcut) ----
        self.header_frame = tk.Frame(self.history_frame, bg=self.theme["sidebar"])
        self.header_frame.pack(fill="x", padx=14, pady=(10, 4))

        self.title_row = tk.Frame(self.header_frame, bg=self.theme["sidebar"])
        self.title_row.pack(fill="x")

        self.title_label = tk.Label(
            self.title_row,
            text="♟ GAMBIT",
            font=("Segoe UI", 13, "bold"),
            fg=self.theme["text"],
            bg=self.theme["sidebar"],
            anchor="w"
        )
        self.title_label.pack(side="left")

        self.sound_button = tk.Button(
            self.title_row,
            text="🔊" if self.sound_enabled else "🔇",
            font=("Segoe UI", 9),
            bg=self.theme["btn_bg"],
            fg=self.theme["text"],
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=6,
            pady=2,
            cursor="hand2",
            command=self.toggle_sound
        )
        self.sound_button.pack(side="right")

        self.board_3d_button = tk.Button(
            self.title_row,
            text="🧊 3D",
            font=("Segoe UI", 8, "bold"),
            bg=self.theme["accent_blue"] if self.board_3d_mode else self.theme["btn_bg"],
            fg="#FFFFFF" if self.board_3d_mode else self.theme["text"],
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=7,
            pady=2,
            cursor="hand2",
            command=self.toggle_3d_board,
        )
        self.board_3d_button.pack(side="right", padx=(0, 5))

        self.quick_modes_btn = tk.Button(
            self.title_row,
            text="🏠 Modes",
            font=("Segoe UI", 8, "bold"),
            bg=self.theme["btn_bg"],
            fg=self.theme["text"],
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=8,
            pady=2,
            cursor="hand2",
            command=lambda: self.switch_page("home"),
        )
        self.quick_modes_btn.pack(side="right", padx=(0, 5))

        self.mode_row = tk.Frame(self.header_frame, bg=self.theme["sidebar"])
        self.mode_row.pack(fill="x", pady=(2, 2))

        self.mode_label = tk.Label(
            self.mode_row,
            text=f"Mode: {GAME_MODE_LABELS[self.game_mode]}",
            font=("Segoe UI", 9, "bold"),
            fg=self.theme["accent_soft"],
            bg=self.theme["sidebar"],
            anchor="w"
        )
        self.mode_label.pack(side="left", fill="x", expand=True)

        # ---- Clocks Card ----
        self.clock_frame = tk.Frame(
            self.history_frame,
            bg=THEME["card"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            padx=8,
            pady=5
        )
        self.clock_frame.pack(fill="x", padx=14, pady=(0, 6))

        self.top_clock_box = tk.Frame(self.clock_frame, bg=self.theme["list_bg"], padx=10, pady=3)
        self.top_clock_box.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.top_clock_hdr = tk.Frame(self.top_clock_box, bg=self.theme["list_bg"])
        self.top_clock_hdr.pack(fill="x")

        self.top_clock_name = tk.Label(
            self.top_clock_hdr,
            text="Black",
            font=("Segoe UI", 9, "bold"),
            fg=self.theme["muted"],
            bg=self.theme["list_bg"],
            anchor="w"
        )
        self.top_clock_name.pack(side="left")

        self.top_advantage_label = tk.Label(
            self.top_clock_hdr,
            text="",
            font=("Segoe UI", 8, "bold"),
            fg=self.theme["accent_badge_fg"],
            bg=self.theme["list_bg"],
            anchor="e"
        )
        self.top_advantage_label.pack(side="right")

        self.top_clock_time = tk.Label(
            self.top_clock_box,
            text="∞",
            font=("Consolas", 12, "bold"),
            fg=self.theme["text"],
            bg=self.theme["list_bg"],
            anchor="w"
        )
        self.top_clock_time.pack(fill="x")

        self.top_captured_label = tk.Label(
            self.top_clock_box,
            text="—",
            font=("Segoe UI Symbol", 9),
            fg="#CBD5E1",
            bg=self.theme["list_bg"],
            anchor="w"
        )
        self.top_captured_label.pack(fill="x")

        self.bottom_clock_box = tk.Frame(self.clock_frame, bg=self.theme["list_bg"], padx=10, pady=3)
        self.bottom_clock_box.pack(side="left", fill="x", expand=True, padx=(4, 0))

        self.bottom_clock_hdr = tk.Frame(self.bottom_clock_box, bg=self.theme["list_bg"])
        self.bottom_clock_hdr.pack(fill="x")

        self.bottom_clock_name = tk.Label(
            self.bottom_clock_hdr,
            text="White",
            font=("Segoe UI", 9, "bold"),
            fg=self.theme["muted"],
            bg=self.theme["list_bg"],
            anchor="w"
        )
        self.bottom_clock_name.pack(side="left")

        self.bottom_advantage_label = tk.Label(
            self.bottom_clock_hdr,
            text="",
            font=("Segoe UI", 8, "bold"),
            fg=self.theme["accent_badge_fg"],
            bg=self.theme["list_bg"],
            anchor="e"
        )
        self.bottom_advantage_label.pack(side="right")

        self.bottom_clock_time = tk.Label(
            self.bottom_clock_box,
            text="∞",
            font=("Consolas", 12, "bold"),
            fg=self.theme["text"],
            bg=self.theme["list_bg"],
            anchor="w"
        )
        self.bottom_clock_time.pack(fill="x")

        self.bottom_captured_label = tk.Label(
            self.bottom_clock_box,
            text="—",
            font=("Segoe UI Symbol", 9),
            fg="#CBD5E1",
            bg=self.theme["list_bg"],
            anchor="w"
        )
        self.bottom_captured_label.pack(fill="x")

        # ---- Slim Live Evaluation Strip (Always accessible cleanly) ----
        self.eval_summary_frame = tk.Frame(
            self.history_frame,
            bg=THEME["card"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            padx=10,
            pady=6
        )
        self.eval_summary_frame.pack(fill="x", padx=14, pady=(0, 6))

        self.eval_header_row = tk.Frame(self.eval_summary_frame, bg=THEME["card"])
        self.eval_header_row.pack(fill="x")

        self.eval_headline_label = tk.Label(
            self.eval_header_row,
            text="Position is equal: 0.0",
            font=("Segoe UI", 10, "bold"),
            fg=THEME["text"],
            bg=THEME["card"],
            anchor="w"
        )
        self.eval_headline_label.pack(side="left", fill="x", expand=True)

        self.eval_live_badge = tk.Label(
            self.eval_header_row,
            text="AI+ LIVE",
            font=("Segoe UI", 7, "bold"),
            fg=THEME["accent_badge_fg"],
            bg=THEME["accent_badge_bg"],
            padx=6,
            pady=1
        )
        self.eval_live_badge.pack(side="right")

        self.eval_graph = tk.Canvas(
            self.eval_summary_frame,
            height=20,
            bg=THEME["list_bg"],
            highlightthickness=0,
            cursor="hand2"
        )
        self.eval_graph.pack(fill="x", pady=(4, 0))
        self.eval_graph.bind("<Configure>", lambda _e: self._draw_eval_graph())
        self.eval_graph.bind("<Button-1>", self.on_eval_graph_click)

        # ---- 3-Tab Sidebar Switcher: Moves | Analysis | Setup ----
        self.sidebar_tab_bar = tk.Frame(self.history_frame, bg=THEME["sidebar"])
        self.sidebar_tab_bar.pack(fill="x", padx=14, pady=(0, 6))

        self.tab_btn_moves = tk.Button(
            self.sidebar_tab_bar,
            text="📜 Moves",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            bd=0,
            pady=5,
            cursor="hand2",
            command=lambda: self.switch_sidebar_tab("moves"),
        )
        self.tab_btn_moves.pack(side="left", fill="x", expand=True, padx=(0, 3))

        self.tab_btn_analysis = tk.Button(
            self.sidebar_tab_bar,
            text="📊 Analysis",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            bd=0,
            pady=5,
            cursor="hand2",
            command=lambda: self.switch_sidebar_tab("analysis"),
        )
        self.tab_btn_analysis.pack(side="left", fill="x", expand=True, padx=3)

        self.tab_btn_setup = tk.Button(
            self.sidebar_tab_bar,
            text="⚙ Match",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            bd=0,
            pady=5,
            cursor="hand2",
            command=lambda: self.switch_sidebar_tab("setup"),
        )
        self.tab_btn_setup.pack(side="left", fill="x", expand=True, padx=(3, 0))

        self.sidebar_tab_body = tk.Frame(self.history_frame, bg=THEME["sidebar"])
        self.sidebar_tab_body.pack(fill="both", expand=True)

        # === TAB 1: MOVES (Default, spacious & clean) ===
        self.tab_moves_frame = tk.Frame(self.sidebar_tab_body, bg=THEME["sidebar"])
        self.tab_moves_frame.pack(fill="both", expand=True)

        self.opening_row = tk.Frame(self.tab_moves_frame, bg=self.theme["sidebar"])
        self.opening_row.pack(fill="x", padx=14, pady=(0, 4))

        self.opening_label = tk.Label(
            self.opening_row,
            text="Opening: Starting Position",
            font=("Segoe UI", 8, "bold"),
            fg=self.theme["accent_soft"],
            bg=self.theme["sidebar"],
            anchor="w"
        )
        self.opening_label.pack(side="left", fill="x", expand=True)

        self.play_from_here_button = tk.Button(
            self.opening_row,
            text="▶ Play Here",
            font=("Segoe UI", 7, "bold"),
            bg=self.theme["accent_badge_bg"],
            fg=self.theme["accent_badge_fg"],
            activebackground=self.theme["accent_blue"],
            activeforeground="#FFFFFF",
            disabledforeground=self.theme["disabled_fg"],
            relief="flat",
            bd=0,
            padx=6,
            pady=1,
            cursor="hand2",
            command=self.play_from_here,
            state="disabled"
        )
        self.play_from_here_button.pack(side="right", padx=(4, 0))

        # Bottom controls inside Moves tab (packed bottom-first so always anchored)
        self.action_frame = tk.Frame(self.tab_moves_frame, bg=THEME["sidebar"])
        self.action_frame.pack(side="bottom", fill="x", padx=14, pady=(0, 10))

        self.resign_button = tk.Button(
            self.action_frame,
            text="🏳 Resign",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["accent_red"],
            fg="#FFFFFF",
            activebackground="#B91C1C",
            activeforeground="#FFFFFF",
            disabledforeground="#FCA5A5",
            relief="flat",
            bd=0,
            pady=7,
            cursor="hand2",
            command=self.resign_game,
            state="disabled"
        )
        self.resign_button.pack(side="left", fill="x", expand=True, padx=(0, 3))

        self.draw_button = tk.Button(
            self.action_frame,
            text="½ Draw",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            disabledforeground="#6B7280",
            relief="flat",
            bd=0,
            pady=7,
            cursor="hand2",
            command=self.offer_draw,
            state="disabled"
        )
        self.draw_button.pack(side="left", fill="x", expand=True, padx=3)

        self.new_game_button = tk.Button(
            self.action_frame,
            text="⟳ New",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["accent_blue"],
            fg="#FFFFFF",
            activebackground=THEME["accent_primary_hover"],
            activeforeground="#FFFFFF",
            disabledforeground="#99F6E4",
            relief="flat",
            bd=0,
            pady=7,
            cursor="hand2",
            command=self.new_game
        )
        self.new_game_button.pack(side="left", fill="x", expand=True, padx=(3, 0))

        self.review_frame = tk.Frame(self.tab_moves_frame, bg=THEME["sidebar"])
        self.review_frame.pack(side="bottom", fill="x", padx=14, pady=(0, 6))

        self.back_button = tk.Button(
            self.review_frame,
            text="◀ Back",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            disabledforeground="#6B7280",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self.step_back,
            state="disabled"
        )
        self.back_button.pack(side="left", fill="x", expand=True, padx=(0, 3))

        self.forward_button = tk.Button(
            self.review_frame,
            text="Next ▶",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            disabledforeground="#6B7280",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self.step_forward,
            state="disabled"
        )
        self.forward_button.pack(side="left", fill="x", expand=True, padx=3)

        self.live_button = tk.Button(
            self.review_frame,
            text="⏭ Live",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            disabledforeground="#6B7280",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self.jump_to_live,
            state="disabled"
        )
        self.live_button.pack(side="left", fill="x", expand=True, padx=3)

        self.flip_button = tk.Button(
            self.review_frame,
            text="⇅ Flip",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self.flip_board
        )
        self.flip_button.pack(side="left", fill="x", expand=True, padx=3)

        self.hint_button = tk.Button(
            self.review_frame,
            text="💡 Hint",
            font=("Segoe UI", 9, "bold"),
            bg=THEME["btn_bg"],
            fg="#FDE047",
            activebackground=THEME["btn_active"],
            activeforeground="#FEF08A",
            disabledforeground="#6B7280",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self.request_hint,
            state="disabled"
        )
        self.hint_button.pack(side="left", fill="x", expand=True, padx=(3, 0))

        self.history_list_frame = tk.Frame(
            self.tab_moves_frame,
            bg=THEME["list_bg"],
            highlightthickness=1,
            highlightbackground=THEME["border"]
        )
        self.history_list_frame.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        self.history_scroll = tk.Scrollbar(self.history_list_frame)
        self.history_scroll.pack(side="right", fill="y")

        self.history_list = tk.Listbox(
            self.history_list_frame,
            height=6,
            font=("Consolas", 11),
            bg=THEME["list_bg"],
            fg=THEME["text"],
            selectbackground=THEME["accent_blue"],
            selectforeground="#FFFFFF",
            borderwidth=0,
            highlightthickness=0,
            yscrollcommand=self.history_scroll.set
        )
        self.history_list.pack(side="left", fill="both", expand=True, padx=6, pady=4)
        self.history_scroll.config(command=self.history_list.yview)

        # === TAB 2: ANALYSIS (Full Eval Breakdown + Review + What-If) ===
        self.tab_analysis_frame = tk.Frame(self.sidebar_tab_body, bg=THEME["sidebar"])

        self.eval_frame = tk.Frame(
            self.tab_analysis_frame,
            bg=THEME["card"],
            highlightthickness=1,
            highlightbackground=THEME["border"],
            padx=12,
            pady=10
        )
        self.eval_frame.pack(fill="x", padx=14, pady=(0, 10))

        self.eval_detail_title = tk.Label(
            self.eval_frame,
            text="POSITION & MATERIAL BREAKDOWN",
            font=("Segoe UI", 8, "bold"),
            fg=THEME["muted"],
            bg=THEME["card"],
            anchor="w"
        )
        self.eval_detail_title.pack(fill="x", pady=(0, 6))

        self.eval_bar = tk.Canvas(
            self.eval_frame,
            height=11,
            bg=THEME["list_bg"],
            highlightthickness=0
        )
        self.eval_bar.pack(fill="x", pady=(0, 8))
        self.eval_bar.bind("<Configure>", lambda _e: self._draw_eval_bar(self.current_eval_score))
        self.current_material_score = 0

        self.ai_eval_label = tk.Label(
            self.eval_frame,
            text="AI Positional Eval (Search AI+): 0.00",
            font=("Segoe UI", 9, "bold"),
            fg="#E2E8F0",
            bg=THEME["card"],
            anchor="w"
        )
        self.ai_eval_label.pack(fill="x", pady=(0, 2))

        self.engine_eval_label = tk.Label(
            self.eval_frame,
            text="C++ Engine Eval (material-only): 0.0",
            font=("Segoe UI", 8),
            fg=THEME["muted"],
            bg=THEME["card"],
            anchor="w"
        )
        self.engine_eval_label.pack(fill="x", pady=(0, 6))

        self.material_row = tk.Frame(self.eval_frame, bg=THEME["card"])
        self.material_row.pack(fill="x")

        self.white_material_label = tk.Label(
            self.material_row,
            text="W: Q1 R2 B2 N2 P8",
            font=("Consolas", 8),
            fg="#F9FAFB",
            bg=THEME["card"],
            anchor="w"
        )
        self.white_material_label.pack(side="left")

        self.black_material_label = tk.Label(
            self.material_row,
            text="B: q1 r2 b2 n2 p8",
            font=("Consolas", 8),
            fg="#CBD5E1",
            bg=THEME["card"],
            anchor="e"
        )
        self.black_material_label.pack(side="right")

        self.material_diff_label = tk.Label(
            self.eval_frame,
            text="Material is equal. (0.0 pts)",
            font=("Segoe UI", 8),
            fg=THEME["accent_soft"],
            bg=THEME["card"],
            anchor="w",
            justify="left",
            wraplength=310
        )
        self.material_diff_label.pack(fill="x", pady=(4, 0))

        self.history_header_frame = tk.Frame(self.tab_analysis_frame, bg=THEME["sidebar"])
        self.history_header_frame.pack(fill="x", padx=14, pady=(0, 8))

        self.history_title = tk.Label(
            self.history_header_frame,
            text="Tools:",
            font=("Segoe UI", 9, "bold"),
            fg=THEME["muted"],
            bg=THEME["sidebar"],
            anchor="w"
        )
        self.history_title.pack(side="left")

        self.review_game_button = tk.Button(
            self.history_header_frame,
            text="🔍 Review",
            font=("Segoe UI", 8, "bold"),
            bg=THEME["btn_bg"],
            fg=THEME["accent_badge_fg"],
            activebackground=THEME["btn_active"],
            activeforeground="#99F6E4",
            disabledforeground="#6B7280",
            relief="flat",
            bd=0,
            padx=8,
            pady=5,
            cursor="hand2",
            command=self.review_game,
            state="disabled"
        )
        self.review_game_button.pack(side="right", padx=(4, 0))

        self.autoplay_button = tk.Button(
            self.history_header_frame,
            text="▶ Auto",
            font=("Segoe UI", 8, "bold"),
            bg=THEME["btn_bg"],
            fg=self.theme["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            disabledforeground=self.theme["disabled_fg"],
            relief="flat",
            bd=0,
            padx=8,
            pady=5,
            cursor="hand2",
            command=self.toggle_autoplay,
            state="disabled"
        )
        self.autoplay_button.pack(side="right")

        self.whatif_button = tk.Button(
            self.history_header_frame,
            text="🌿 What-If",
            font=("Segoe UI", 8, "bold"),
            bg=THEME["btn_bg"],
            fg=self.theme["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            disabledforeground=self.theme["disabled_fg"],
            relief="flat",
            bd=0,
            padx=7,
            pady=5,
            cursor="hand2",
            command=self.toggle_variation_mode,
            state="disabled"
        )
        self.whatif_button.pack(side="right", padx=(0, 4))

        self.library_button = tk.Button(
            self.tab_analysis_frame,
            text="📚 Open Saved Games & Elo Stats",
            font=("Segoe UI", 9, "bold"),
            bg=self.theme["btn_bg"],
            fg=self.theme["text"],
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            pady=7,
            cursor="hand2",
            command=self.open_game_library
        )
        self.library_button.pack(fill="x", padx=14, pady=(0, 8))

        # === TAB 3: MATCH SETUP (Time, Side, AI Bots, Mode & Quick Utilities) ===
        self.tab_setup_frame = tk.Frame(self.sidebar_tab_body, bg=THEME["sidebar"])

        self.settings_frame = tk.Frame(self.tab_setup_frame, bg=THEME["sidebar"])
        self.settings_frame.pack(fill="x", padx=14, pady=(0, 10))

        self.options_row = tk.Frame(self.settings_frame, bg=THEME["sidebar"])
        self.options_row.pack(fill="x", pady=(0, 6))

        tk.Label(
            self.options_row,
            text="Time:",
            font=("Segoe UI", 9, "bold"),
            fg=THEME["text"],
            bg=THEME["sidebar"]
        ).pack(side="left")

        self.time_var = tk.StringVar(value=self.time_control_name)
        self.time_menu = tk.OptionMenu(
            self.options_row,
            self.time_var,
            *TIME_CONTROLS.keys(),
            "Custom...",
            command=self.on_sidebar_time_change
        )
        self.time_menu.config(
            font=("Segoe UI", 9),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            highlightthickness=0,
            bd=0,
            cursor="hand2"
        )
        self.time_menu["menu"].config(
            bg=THEME["card"],
            fg=THEME["text"],
            activebackground=THEME["accent_blue"],
            activeforeground="#FFFFFF"
        )
        self.time_menu.pack(side="left", fill="x", expand=True, padx=(4, 8))

        tk.Label(
            self.options_row,
            text="Side:",
            font=("Segoe UI", 9, "bold"),
            fg=THEME["text"],
            bg=THEME["sidebar"]
        ).pack(side="left")

        self.side_var = tk.StringVar(
            value="White" if self.human_color == HUMAN_COLOR_WHITE else "Black"
        )
        self.side_menu = tk.OptionMenu(
            self.options_row,
            self.side_var,
            "White",
            "Black",
            "Random",
            command=self.on_sidebar_side_change
        )
        self.side_menu.config(
            font=("Segoe UI", 9),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            highlightthickness=0,
            bd=0,
            cursor="hand2"
        )
        self.side_menu["menu"].config(
            bg=THEME["card"],
            fg=THEME["text"],
            activebackground=THEME["accent_blue"],
            activeforeground="#FFFFFF"
        )
        self.side_menu.pack(side="left", padx=(4, 0))

        self.difficulty_frame = tk.Frame(self.settings_frame, bg=THEME["sidebar"])
        self.difficulty_frame.pack(fill="x")

        tk.Label(
            self.difficulty_frame,
            text="AI Bot:",
            font=("Segoe UI", 9, "bold"),
            fg=THEME["text"],
            bg=THEME["sidebar"]
        ).pack(side="left")

        self.difficulty_var = tk.StringVar(value=self._initial_difficulty)
        self.difficulty_menu = tk.OptionMenu(
            self.difficulty_frame,
            self.difficulty_var,
            *AI_DIFFICULTY_DEPTHS.keys(),
            command=self.on_sidebar_difficulty_change
        )
        self.difficulty_menu.config(
            font=("Segoe UI", 9),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            highlightthickness=0,
            bd=0,
            cursor="hand2"
        )
        self.difficulty_menu["menu"].config(
            bg=THEME["card"],
            fg=THEME["text"],
            activebackground=THEME["accent_blue"],
            activeforeground="#FFFFFF"
        )
        self.difficulty_menu.pack(side="right", fill="x", expand=True, padx=(8, 0))

        self.mode_switch_frame = tk.Frame(self.tab_setup_frame, bg=THEME["sidebar"])
        self.mode_switch_frame.pack(fill="x", padx=14, pady=(0, 8))

        self.pvai_mode_btn = tk.Button(
            self.mode_switch_frame,
            text="Player vs AI",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            bd=0,
            padx=3,
            pady=6,
            cursor="hand2",
            command=lambda: self.select_mode_from_sidebar(MODE_PVAI)
        )
        self.pvai_mode_btn.pack(side="left", fill="x", expand=True, padx=(0, 2))

        self.pvp_mode_btn = tk.Button(
            self.mode_switch_frame,
            text="Player vs Player",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            bd=0,
            padx=3,
            pady=6,
            cursor="hand2",
            command=lambda: self.select_mode_from_sidebar(MODE_PVP)
        )
        self.pvp_mode_btn.pack(side="left", fill="x", expand=True, padx=2)

        self.aivai_mode_btn = tk.Button(
            self.mode_switch_frame,
            text="🤖 AI vs AI",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            bd=0,
            padx=3,
            pady=6,
            cursor="hand2",
            command=lambda: self.select_mode_from_sidebar(MODE_AIVAI)
        )
        self.aivai_mode_btn.pack(side="left", fill="x", expand=True, padx=2)

        self.puzzle_mode_btn = tk.Button(
            self.mode_switch_frame,
            text="🧩 Puzzles",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            bd=0,
            padx=3,
            pady=6,
            cursor="hand2",
            command=lambda: self.select_mode_from_sidebar(MODE_PUZZLE)
        )
        self.puzzle_mode_btn.pack(side="left", fill="x", expand=True, padx=(2, 0))

        self.setup_tools_row = tk.Frame(self.tab_setup_frame, bg=THEME["sidebar"])
        self.setup_tools_row.pack(fill="x", padx=14, pady=(0, 6))

        self.fen_button = tk.Button(
            self.setup_tools_row,
            text="FEN",
            font=("Segoe UI", 8, "bold"),
            bg=self.theme["btn_bg"],
            fg=self.theme["text"],
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=8,
            pady=5,
            cursor="hand2",
            command=self.prompt_load_fen
        )
        self.fen_button.pack(side="left", fill="x", expand=True, padx=(0, 3))

        self.pgn_button = tk.Menubutton(
            self.setup_tools_row,
            text="PGN ▾",
            font=("Segoe UI", 8, "bold"),
            bg=self.theme["btn_bg"],
            fg=self.theme["text"],
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=8,
            pady=5,
            cursor="hand2",
            direction="below"
        )
        self.pgn_menu = tk.Menu(
            self.pgn_button,
            tearoff=0,
            bg=self.theme["card"],
            fg=self.theme["text"],
            activebackground=self.theme["accent_blue"],
            activeforeground="#FFFFFF"
        )
        self.pgn_menu.add_command(label="📥 Import PGN...", command=self.prompt_load_pgn)
        self.pgn_menu.add_command(label="📤 Export PGN...", command=self.export_pgn)
        self.pgn_button.config(menu=self.pgn_menu)
        self.pgn_button.pack(side="left", fill="x", expand=True, padx=3)

        self.theme_var = tk.StringVar(value=self.board_theme_name)
        self.sidebar_theme_var = tk.StringVar(value=self.sidebar_theme_name)
        self.piece_style_var = tk.StringVar(value=self.piece_style)
        self.show_eval_bar_var = tk.BooleanVar(value=self.show_eval_bar)
        self.blindfold_var = tk.BooleanVar(value=self.blindfold_mode)
        self.board_3d_var = tk.BooleanVar(value=self.board_3d_mode)
        self.auto_flip_var = tk.BooleanVar(value=self.auto_flip_pvp)
        self.theme_button = tk.Menubutton(
            self.setup_tools_row,
            text="🎨 Theme ▾",
            font=("Segoe UI", 8, "bold"),
            bg=self.theme["btn_bg"],
            fg=self.theme["text"],
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            padx=8,
            pady=5,
            cursor="hand2",
            direction="below"
        )
        self.theme_menu = tk.Menu(
            self.theme_button,
            tearoff=0,
            bg=self.theme["card"],
            fg=self.theme["text"],
            activebackground=self.theme["accent_blue"],
            activeforeground="#FFFFFF"
        )
        self.theme_menu.add_command(label="── Board Theme ──", state="disabled")
        for theme_name in BOARD_THEMES:
            self.theme_menu.add_radiobutton(
                label=theme_name,
                variable=self.theme_var,
                value=theme_name,
                command=lambda t=theme_name: self.set_board_theme(t)
            )
        self.theme_menu.add_separator()
        self.theme_menu.add_command(label="── Sidebar Theme ──", state="disabled")
        for st_name in SIDEBAR_THEMES:
            self.theme_menu.add_radiobutton(
                label=st_name,
                variable=self.sidebar_theme_var,
                value=st_name,
                command=lambda t=st_name: self.apply_sidebar_theme(t)
            )
        self.theme_menu.add_separator()
        self.theme_menu.add_command(label="── Piece Style ──", state="disabled")
        for ps_name in PIECE_STYLES:
            self.theme_menu.add_radiobutton(
                label=ps_name,
                variable=self.piece_style_var,
                value=ps_name,
                command=lambda p=ps_name: self.set_piece_style(p)
            )
        self.theme_menu.add_separator()
        self.theme_menu.add_checkbutton(
            label="Board Eval Bar",
            variable=self.show_eval_bar_var,
            command=self.toggle_board_eval_bar
        )
        self.theme_menu.add_checkbutton(
            label="Blindfold Mode (Hide Pieces)",
            variable=self.blindfold_var,
            command=self.toggle_blindfold_mode
        )
        self.theme_menu.add_checkbutton(
            label="🧊 3D Perspective Board",
            variable=self.board_3d_var,
            command=self.toggle_3d_board
        )
        self.theme_menu.add_checkbutton(
            label="⇅ PvP Auto-Flip Board",
            variable=self.auto_flip_var,
            command=self.toggle_auto_flip_pvp
        )
        self.theme_menu.add_separator()
        self.theme_menu.add_command(label="🎓 Training Packs & Coord Drill...", command=self.open_drill_picker_dialog)
        self.theme_menu.add_command(label="📶 Wi-Fi / LAN / Cable 1v1...", command=self.open_lan_dialog)
        self.theme_menu.add_command(label="🤖 External UCI Engine...", command=self.open_uci_engine_dialog)
        self.theme_menu.add_command(label="ℹ About & Check Updates...", command=self.show_about_and_updates)
        self.theme_button.config(menu=self.theme_menu)
        self.theme_button.pack(side="left", fill="x", expand=True, padx=(3, 0))

        self.setup_net_row = tk.Frame(self.tab_setup_frame, bg=THEME["sidebar"])
        self.setup_net_row.pack(fill="x", padx=14, pady=(0, 6))

        self.wifi_lan_btn = tk.Button(
            self.setup_net_row,
            text="📶 Wi-Fi / QR 1v1",
            font=("Segoe UI", 8, "bold"),
            bg=THEME["btn_bg"],
            fg=THEME["text"],
            activebackground=THEME["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self.open_lan_dialog
        )
        self.wifi_lan_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.mobile_button = tk.Button(
            self.setup_net_row,
            text="📱 Mobile App + QR",
            font=("Segoe UI", 8, "bold"),
            bg=self.theme["btn_bg"],
            fg=self.theme["text"],
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self.open_mobile_dialog
        )
        self.mobile_button.pack(side="left", fill="x", expand=True, padx=(4, 4))

        self.auto_flip_btn = tk.Button(
            self.setup_net_row,
            text="⇅ Auto-Flip: ON",
            font=("Segoe UI", 8, "bold"),
            bg=self.theme["accent_green"],
            fg="#FFFFFF",
            activebackground=self.theme["btn_active"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=self.toggle_auto_flip_pvp
        )
        self.auto_flip_btn.pack(side="left", fill="x", expand=True, padx=(4, 0))
        self._refresh_auto_flip_button()

        self.active_sidebar_tab = "moves"
        self.switch_sidebar_tab("moves")

        self.canvas.bind("<Configure>", self.on_resize)
        self.canvas.bind("<ButtonPress-1>", self.on_mouse_down)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_up)
        self.canvas.bind("<ButtonPress-3>", self.on_right_down)
        self.canvas.bind("<ButtonRelease-3>", self.on_right_up)
        if sys.platform == "darwin":
            self.canvas.bind("<ButtonPress-2>", self.on_right_down)
            self.canvas.bind("<ButtonRelease-2>", self.on_right_up)
        self.history_list.bind("<ButtonRelease-1>", self.on_history_click)
        self._bind_shortcuts()

        self._reset_clocks(self.time_control_name)
        self._refresh_mode_buttons()
        self.apply_sidebar_theme(self.sidebar_theme_name, save=False)
        self._maximize_window()

        self.root.after(100, self.initial_position)

    def _maximize_window(self):
        try:
            self.root.state("zoomed")
        except Exception:
            try:
                self.root.attributes("-zoomed", True)
            except Exception:
                pass

    # ---------------- ENGINE POSITION ----------------

    def _spawn_engine_process(self):
        engine_path = get_engine_path()
        engine_dir = os.path.dirname(os.path.abspath(engine_path))
        if not os.path.exists(engine_path):
            engine_path = "gambit.exe" if sys.platform.startswith("win") else "gambit"
            engine_dir = os.path.dirname(os.path.abspath(__file__))
        if not sys.platform.startswith("win") and os.path.exists(engine_path):
            try:
                os.chmod(engine_path, os.stat(engine_path).st_mode | 0o111)
            except Exception:
                pass
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        return subprocess.Popen(
            [engine_path],
            cwd=engine_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            bufsize=1,
            creationflags=creation_flags,
        )

    def _close_engine_pipes(self, proc):
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.close()
        except Exception:
            pass
        try:
            if proc.stdout:
                proc.stdout.close()
        except Exception:
            pass

    def _ensure_engine_alive(self, replay_state=True):
        if self.engine is not None and self.engine.poll() is None:
            return
        self._close_engine_pipes(self.engine)
        self.engine = self._spawn_engine_process()
        self.ai.engine = self.engine
        if not replay_state:
            return
        if self.initial_fen and self.initial_fen != STANDARD_START_FEN:
            set_fen(self.engine, self.initial_fen)
        for past_move in list(self.move_history):
            resp = send_move_to_engine(self.engine, past_move)
            if resp != "MOVE_OK":
                raise RuntimeError(f"Failed restoring engine state on {past_move}: {resp}")

    def initial_position(self):
        threading.Thread(
            target=self.load_initial_position,
            daemon=True
        ).start()

    def _compute_live_ai_eval(self, status, turn):
        """Query the C++ AI+ search engine for real-time White-perspective centipawn evaluation."""
        if status == "CHECKMATE":
            return -100000 if turn == "WHITE" else 100000
        if status in GAME_OVER_STATUSES:
            return 0
        try:
            _, score_cp, _ = analyze_position_with_engine(
                self.engine,
                depth=4,
                time_limit_ms=160,
            )
            return int(score_cp)
        except Exception:
            if self.board:
                return int(round(evaluate_board(self.board)))
            return 0

    def load_initial_position(self):
        try:
            with self.engine_lock:
                self._ensure_engine_alive(replay_state=False)
                board, moves, status, turn = get_position(self.engine)
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)

            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._finish_initial_load(
                        board, moves, status, turn, engine_eval, ai_eval
                    )
                )

        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): messagebox.showerror(
                        "Engine Error", err
                    )
                )

    def _finish_initial_load(self, board, moves, status, turn, engine_eval, ai_eval=None):
        self.update_position(
            board, moves, status, turn, engine_eval=engine_eval, ai_eval=ai_eval
        )
        if self.prompt_mode_on_start and not self.closing:
            config = self.choose_game_mode(allow_cancel=False)
            if config is not None:
                mode, human_color, time_control = config[:3]
                use_960 = bool(config[3]) if len(config) >= 4 else False
                if use_960:
                    self.new_game(
                        mode=mode,
                        human_color=human_color,
                        time_control=time_control,
                        chess960=True,
                    )
                else:
                    self._apply_game_config(mode, human_color, time_control)
                    self._reset_clocks(time_control)
                    self._start_clock()
                    self._maybe_start_ai_opening()
        else:
            self._reset_clocks(self.time_control_name)
            self._start_clock()
            self._maybe_start_ai_opening()

    def _apply_game_config(self, mode, human_color=HUMAN_COLOR_WHITE, time_control="Untimed"):
        if mode in GAME_MODE_LABELS:
            self.game_mode = mode
        if human_color in (HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK):
            self.human_color = human_color
        if time_control in TIME_CONTROLS:
            self.time_control_name = time_control
        self.board_flipped = (
            self.game_mode in (MODE_PVAI, MODE_LAN)
            and self.human_color == HUMAN_COLOR_BLACK
        )
        side_suffix = ""
        if self.game_mode in (MODE_PVAI, MODE_LAN):
            side_suffix = " (White)" if self.human_color == HUMAN_COLOR_WHITE else " (Black)"
        self.mode_label.config(
            text=f"Mode: {GAME_MODE_LABELS[self.game_mode]}{side_suffix}"
        )
        self.time_var.set(self.time_control_name)
        if hasattr(self, "side_var") and self.side_var.get() != "Random":
            self.side_var.set(
                "White" if self.human_color == HUMAN_COLOR_WHITE else "Black"
            )
        self._refresh_mode_buttons()
        self._refresh_clocks()
        self._update_controls()
        self._save_preferences()
        self.draw_board()

    def _save_preferences(self):
        if not self.settings_path or self.closing:
            return
        save_user_settings(
            {
                "board_theme": self.board_theme_name,
                "sidebar_theme": self.sidebar_theme_name,
                "piece_style": self.piece_style,
                "show_eval_bar": bool(self.show_eval_bar),
                "blindfold_mode": bool(self.blindfold_mode),
                "board_3d_mode": bool(getattr(self, "board_3d_mode", False)),
                "auto_flip_pvp": bool(getattr(self, "auto_flip_pvp", True)),
                "sound_enabled": bool(self.sound_enabled),
                "difficulty": self.difficulty_var.get(),
                "time_control": self.time_control_name,
                "game_mode": MODE_PVAI if self.game_mode in (MODE_PUZZLE, MODE_AIVAI, MODE_LAN) else self.game_mode,
                "human_color": self.human_color,
                "puzzle_solved": int(self.puzzle_solved),
                "puzzle_best_streak": int(self.puzzle_best_streak),
                "elo_rating": int(getattr(self, "elo_rating", 1200)),
                "elo_peak": int(getattr(self, "elo_peak", 1200)),
                "puzzle_rush_best": int(getattr(self, "puzzle_rush_best", 0)),
                "puzzle_survival_best": int(getattr(self, "puzzle_survival_best", 0)),
                "drill_solved": int(getattr(self, "drill_solved", 0)),
                "external_uci_path": getattr(self, "external_uci_path", ""),
                "external_uci_name": getattr(self, "external_uci_name", ""),
                "use_external_uci": bool(getattr(self, "use_external_uci", False)),
                "player_name": getattr(self, "player_name", "Player"),
                "relay_server_url": getattr(self, "relay_server_url", ""),
            },
            path=self.settings_path,
        )

    def set_piece_style(self, style_name):
        if style_name not in PIECE_STYLES:
            return
        self.piece_style = style_name
        if hasattr(self, "piece_style_var"):
            self.piece_style_var.set(style_name)
        self._save_preferences()
        self.draw_board()

    def toggle_blindfold_mode(self):
        self.set_blindfold_mode(not self.blindfold_mode)

    def set_blindfold_mode(self, enabled, save=True):
        self.blindfold_mode = bool(enabled)
        if hasattr(self, "blindfold_var"):
            self.blindfold_var.set(self.blindfold_mode)
        if save:
            self._save_preferences()
        self.draw_board()

    def _refresh_auto_flip_button(self):
        if not hasattr(self, "auto_flip_btn"):
            return
        t = self.theme
        enabled = bool(getattr(self, "auto_flip_pvp", True))
        self.auto_flip_btn.configure(
            text=f"⇅ Auto-Flip: {'ON' if enabled else 'OFF'}",
            bg=t["accent_green"] if enabled else t["btn_bg"],
            fg="#FFFFFF" if enabled else t["text"],
            activebackground=t["btn_active"],
        )

    def toggle_auto_flip_pvp(self):
        self.set_auto_flip_pvp(not getattr(self, "auto_flip_pvp", True))

    def set_auto_flip_pvp(self, enabled, save=True):
        self.auto_flip_pvp = bool(enabled)
        if hasattr(self, "auto_flip_var"):
            self.auto_flip_var.set(self.auto_flip_pvp)
        if save:
            self._save_preferences()
        self._refresh_auto_flip_button()
        if (
            not self.closing
            and self.game_mode == MODE_PVP
            and self.auto_flip_pvp
            and not self.variation_mode
            and self.game_status not in GAME_OVER_STATUSES
            and self.is_viewing_live()
        ):
            desired_flipped = not self.white_turn
            if self.board_flipped != desired_flipped:
                self.board_flipped = desired_flipped
                self._refresh_clocks()
                self._draw_board_eval_bar(self.current_eval_score)
                self.draw_board()

    def _close_external_uci(self):
        client = getattr(self, "_external_uci_client", None)
        self._external_uci_client = None
        if client is not None:
            client.close()

    def _get_or_start_external_uci(self):
        path = getattr(self, "external_uci_path", "")
        if not path:
            raise RuntimeError("No external UCI engine configured.")
        client = getattr(self, "_external_uci_client", None)
        if client is None or client.exe_path != path:
            self._close_external_uci()
            client = ExternalUCIEngine(path)
            client.start(timeout=5.0)
            self._external_uci_client = client
        elif client.process is None or client.process.poll() is not None:
            client.start(timeout=5.0)
        return client

    def _configure_external_uci(self, exe_path, name, enabled):
        self._close_external_uci()
        self.external_uci_path = str(exe_path or "")
        self.external_uci_name = str(name or "")
        self.use_external_uci = bool(enabled and self.external_uci_path)
        self._save_preferences()
        if self.board:
            self.update_evaluation_panel(self.board)

    def _close_lan_session(self):
        ping_aid = getattr(self, "_lan_ping_after_id", None)
        self._lan_ping_after_id = None
        if ping_aid is not None:
            try:
                self.root.after_cancel(ping_aid)
            except Exception:
                pass
        chat_win = getattr(self, "_lan_chat_win", None)
        self._lan_chat_win = None
        if chat_win is not None:
            try:
                if chat_win.winfo_exists():
                    chat_win.destroy()
            except Exception:
                pass
        sess = getattr(self, "lan_session", None)
        self.lan_session = None
        self._lan_connected = False
        self._lan_waiting_port = None
        self._lan_host_meta = None
        self._lan_ping_ms = None
        self._lan_unread_chat = 0
        self._lan_chat_log = []
        if sess is not None:
            sess.close()

    def _refresh_lan_mode_label(self):
        if self.closing or self.game_mode != MODE_LAN:
            return
        side_txt = "White" if self.human_color == HUMAN_COLOR_WHITE else "Black"
        peer = getattr(self, "_lan_peer_name", "Opponent") or "Opponent"
        ping = getattr(self, "_lan_ping_ms", None)
        ping_txt = f" • {ping} ms" if isinstance(ping, int) else ""
        sess = getattr(self, "lan_session", None)
        room_tag = f" [Room {sess.room_code}]" if (isinstance(sess, HttpRoomSession) and sess.room_code) else ""
        self.mode_label.config(text=f"Wi-Fi/LAN{room_tag}: You ({side_txt}) vs {peer}{ping_txt}")

    def _schedule_lan_ping(self):
        ping_aid = getattr(self, "_lan_ping_after_id", None)
        if ping_aid is not None:
            try:
                self.root.after_cancel(ping_aid)
            except Exception:
                pass
            self._lan_ping_after_id = None
        if self.closing or self.game_mode != MODE_LAN or not self.lan_session or not self.lan_session.connected:
            return
        if not isinstance(self.lan_session, HttpRoomSession):
            self.lan_session.send("PING", ts=time.monotonic())
        self._lan_ping_after_id = self.root.after(3000, self._schedule_lan_ping)

    def _set_player_identity(self, player_name=None, relay_url=None):
        if player_name is not None:
            clean = str(player_name).strip()[:18]
            if clean:
                self.player_name = clean
        if relay_url is not None:
            self.relay_server_url = normalize_server_url(relay_url)
        self._save_preferences()

    @staticmethod
    def _resolve_host_color(host_side):
        if host_side == "Random":
            return random.choice((HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK))
        if host_side == "Black":
            return HUMAN_COLOR_BLACK
        return HUMAN_COLOR_WHITE

    def _make_lan_callbacks(self, is_host, host_color, time_control, init_fen, chess960):
        def on_conn(peer_addr):
            if not self.closing:
                self.root.after(0, lambda pa=peer_addr: self._on_lan_connected(
                    is_host, host_color, time_control, init_fen, chess960, pa
                ))

        def on_msg(msg):
            if not self.closing:
                self.root.after(0, lambda m=msg: self._on_lan_message(m))

        def on_disc(reason):
            if not self.closing:
                self.root.after(0, lambda r=reason: self._on_lan_disconnect(r))

        return on_conn, on_msg, on_disc

    def start_lan_host(
        self,
        port=DEFAULT_LAN_PORT,
        host_side="White",
        time_control="Untimed",
        chess960=False,
        player_name=None,
    ):
        if self.engine_busy:
            return
        self._set_player_identity(player_name=player_name)
        self._close_lan_session()
        chosen_color = self._resolve_host_color(host_side)
        init_fen = generate_chess960_fen() if chess960 else STANDARD_START_FEN
        self._lan_host_meta = {
            "host_color": chosen_color,
            "host_name": self.player_name,
            "time_control": time_control,
            "initial_fen": init_fen,
            "chess960": bool(chess960),
        }

        on_conn, on_msg, on_disc = self._make_lan_callbacks(
            True, chosen_color, time_control, init_fen, chess960
        )
        sess = LANSession(on_message=on_msg, on_connect=on_conn, on_disconnect=on_disc)
        try:
            bound = sess.start_host(port=port, enable_discovery=True, chess960=chess960)
        except Exception as exc:
            sess.close()
            messagebox.showerror("LAN Host Error", f"Failed to listen on port {port}:\n{exc}")
            return

        self.lan_session = sess
        self._lan_waiting_port = bound
        self._lan_hello_received = False
        host_ips = get_local_ip_addresses()
        host_hint = host_ips[0] if host_ips else "127.0.0.1"
        self.mode_label.config(text=f"Wi-Fi/LAN: Share {host_hint}:{bound} (waiting...)")

    def join_lan_game(self, host, port=DEFAULT_LAN_PORT, player_name=None):
        if self.engine_busy:
            return
        self._set_player_identity(player_name=player_name)
        self._close_lan_session()
        self._lan_host_meta = None
        self._lan_hello_received = False

        on_conn, on_msg, on_disc = self._make_lan_callbacks(
            False, HUMAN_COLOR_BLACK, self.time_control_name, STANDARD_START_FEN, False
        )
        sess = LANSession(on_message=on_msg, on_connect=on_conn, on_disconnect=on_disc)
        try:
            sess.connect(host, port=port, timeout=6.0)
        except Exception as exc:
            sess.close()
            messagebox.showerror("LAN Connect Error", f"Could not connect to {host}:{port}:\n{exc}")
            return
        self.lan_session = sess

    def start_http_room_host(
        self,
        base_url="",
        host_side="White",
        time_control="Untimed",
        chess960=False,
        player_name=None,
    ):
        if self.engine_busy:
            return
        self._set_player_identity(player_name=player_name, relay_url=base_url)
        self._close_lan_session()
        chosen_color = self._resolve_host_color(host_side)
        init_fen = generate_chess960_fen() if chess960 else STANDARD_START_FEN

        target_url = normalize_server_url(base_url)
        if not target_url or "127.0.0.1" in target_url or "localhost" in target_url:
            from mobile_server import start_mobile_server

            if not getattr(self, "_mobile_server", None):
                try:
                    srv, port, _ = start_mobile_server(port=8080)
                except OSError:
                    srv, port, _ = start_mobile_server(port=0)
                self._mobile_server = srv
                self._mobile_port = port
            target_url = f"http://127.0.0.1:{self._mobile_port}"

        self._lan_host_meta = {
            "host_color": chosen_color,
            "host_name": self.player_name,
            "time_control": time_control,
            "initial_fen": init_fen,
            "chess960": bool(chess960),
        }

        on_conn, on_msg, on_disc = self._make_lan_callbacks(
            True, chosen_color, time_control, init_fen, chess960
        )

        def on_lat(ms):
            if not self.closing:
                self._lan_ping_ms = ms
                self.root.after(0, self._refresh_lan_mode_label)

        sess = HttpRoomSession(on_message=on_msg, on_connect=on_conn, on_disconnect=on_disc, on_latency=on_lat)
        try:
            info = sess.start_host(
                target_url,
                host_color=chosen_color,
                host_name=self.player_name,
                time_control=time_control,
                initial_fen=init_fen,
                chess960=chess960,
            )
        except Exception as exc:
            sess.close()
            messagebox.showerror("Room Host Error", f"Could not create room on {target_url}:\n{exc}")
            return None

        self.lan_session = sess
        self._lan_hello_received = False
        host_ips = get_local_ip_addresses()
        share_url = target_url
        if "127.0.0.1" in target_url and getattr(self, "_mobile_port", None) and host_ips:
            share_url = f"http://{host_ips[0]}:{self._mobile_port}"
        self.mode_label.config(text=f"Room {info['code']} ready • Share {share_url}")
        return info, share_url

    def join_http_room_game(self, base_url, room_code, player_name=None):
        if self.engine_busy:
            return
        self._set_player_identity(player_name=player_name, relay_url=base_url)
        self._close_lan_session()
        self._lan_host_meta = None
        self._lan_hello_received = False

        target_url = normalize_server_url(base_url)
        if not target_url:
            if getattr(self, "_mobile_port", None):
                target_url = f"http://127.0.0.1:{self._mobile_port}"
            else:
                messagebox.showerror("Room Connect Error", "Please enter the server URL (e.g. http://192.168.1.5:8080).")
                return

        on_conn, on_msg, on_disc = self._make_lan_callbacks(
            False, HUMAN_COLOR_BLACK, self.time_control_name, STANDARD_START_FEN, False
        )

        def on_lat(ms):
            if not self.closing:
                self._lan_ping_ms = ms
                self.root.after(0, self._refresh_lan_mode_label)

        sess = HttpRoomSession(on_message=on_msg, on_connect=on_conn, on_disconnect=on_disc, on_latency=on_lat)
        self.lan_session = sess
        try:
            sess.join(target_url, room_code, guest_name=self.player_name)
        except Exception as exc:
            self._close_lan_session()
            messagebox.showerror("Room Connect Error", f"Could not join room {room_code} at {target_url}:\n{exc}")

    def start_serial_host(self, port_name, host_side="White", time_control="Untimed", chess960=False, baudrate=115200, player_name=None):
        if self.engine_busy:
            return
        self._set_player_identity(player_name=player_name)
        self._close_lan_session()
        self._lan_hello_received = False
        chosen_color = self._resolve_host_color(host_side)
        init_fen = generate_chess960_fen() if chess960 else STANDARD_START_FEN
        self._lan_host_meta = {
            "host_color": chosen_color,
            "host_name": self.player_name,
            "time_control": time_control,
            "initial_fen": init_fen,
            "chess960": bool(chess960),
        }
        on_conn, on_msg, on_disc = self._make_lan_callbacks(
            True, chosen_color, time_control, init_fen, chess960
        )
        sess = SerialSession(on_message=on_msg, on_connect=on_conn, on_disconnect=on_disc)
        self.lan_session = sess
        try:
            sess.open_port(port_name, baudrate=baudrate, is_host=True)
        except Exception as exc:
            self._close_lan_session()
            messagebox.showerror("Serial Cable Error", f"Could not open {port_name}:\n{exc}")

    def join_serial_game(self, port_name, baudrate=115200, player_name=None):
        if self.engine_busy:
            return
        self._set_player_identity(player_name=player_name)
        self._close_lan_session()
        self._lan_host_meta = None
        self._lan_hello_received = False
        on_conn, on_msg, on_disc = self._make_lan_callbacks(
            False, HUMAN_COLOR_BLACK, self.time_control_name, STANDARD_START_FEN, False
        )
        sess = SerialSession(on_message=on_msg, on_connect=on_conn, on_disconnect=on_disc)
        self.lan_session = sess
        try:
            sess.open_port(port_name, baudrate=baudrate, is_host=False)
            sess.send("HELLO_REQ", guest_name=self.player_name)
        except Exception as exc:
            self._close_lan_session()
            messagebox.showerror("Serial Cable Error", f"Could not open {port_name}:\n{exc}")

    def _on_lan_connected(self, is_host, local_color, time_control, initial_fen, chess960, peer_addr):
        self._lan_connected = True
        self._lan_waiting_port = None
        sess = getattr(self, "lan_session", None)
        if isinstance(sess, HttpRoomSession) and getattr(sess, "peer_name", None):
            self._lan_peer_name = sess.peer_name
        else:
            self._lan_peer_name = "Opponent"
        self._schedule_lan_ping()
        if is_host:
            self._lan_hello_received = True
            if sess:
                sess.send(
                    "HELLO",
                    host_color=local_color,
                    host_name=self.player_name,
                    time_control=time_control,
                    initial_fen=initial_fen,
                    chess960=bool(chess960),
                )
            self._start_lan_board(local_color, time_control, initial_fen)
        else:
            self.mode_label.config(text=f"Wi-Fi/LAN: Connected ({peer_addr}), syncing...")
            if sess and not getattr(self, "_lan_hello_received", False):
                sess.send("HELLO_REQ", guest_name=self.player_name)

    def _start_lan_board(self, local_color, time_control, initial_fen, replay_moves=None):
        self._stop_clock()
        self._stop_autoplay()
        self._exit_variation_if_active()
        self._game_generation += 1
        self.engine_busy = True
        self._update_controls()
        threading.Thread(
            target=self._init_lan_board_worker,
            args=(local_color, time_control, initial_fen, list(replay_moves or [])),
            daemon=True,
        ).start()

    def _init_lan_board_worker(self, local_color, time_control, initial_fen, replay_moves=None):
        try:
            applied_moves = []
            applied_san = []
            cap_white = []
            cap_black = []
            last_mv = None
            with self.engine_lock:
                self._ensure_engine_alive(replay_state=False)
                self.engine.stdin.write("NEW_GAME\n")
                self.engine.stdin.flush()
                if self.engine.stdout.readline().strip() != "NEW_GAME_OK":
                    raise RuntimeError("Engine reset failed for LAN game.")
                target_fen = initial_fen or STANDARD_START_FEN
                if target_fen != STANDARD_START_FEN:
                    if not set_fen(self.engine, target_fen):
                        raise RuntimeError(f"Invalid LAN FEN: {target_fen}")
                    target_fen = get_fen(self.engine)
                board, moves, status, turn = get_position(self.engine)
                for mv in (replay_moves or []):
                    b_before = [row[:] for row in board]
                    l_before = list(moves)
                    if send_move_to_engine(self.engine, mv) != "MOVE_OK":
                        break
                    cap = get_captured_piece(b_before, mv)
                    if cap:
                        (cap_white if cap.islower() else cap_black).append(cap)
                    board, moves, status, turn = get_position(self.engine)
                    applied_moves.append(mv)
                    applied_san.append(format_san_move(b_before, l_before, mv, next_status=status))
                    last_mv = mv
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)

            def _finish_lan_sync():
                self._apply_new_game_state(
                    board, moves, status, turn, engine_eval,
                    (MODE_LAN, local_color, time_control),
                    ai_eval, target_fen
                )
                if applied_moves:
                    self.move_history = applied_moves
                    self.san_history = applied_san
                    self.captured_by_white = cap_white
                    self.captured_by_black = cap_black
                    self.last_move = last_mv
                    self.position_history = [{
                        "board": [r[:] for r in board],
                        "legal_moves": list(moves),
                        "status": status,
                        "turn": turn,
                        "last_move": last_mv,
                        "captured_by_white": list(cap_white),
                        "captured_by_black": list(cap_black),
                        "engine_eval": engine_eval,
                        "ai_eval": ai_eval,
                    }]
                    self.view_index = 0
                    self.update_move_history()
                    self._refresh_captured_display()
                    self.draw_board()
                self._refresh_lan_mode_label()

            if not self.closing:
                self.root.after(0, _finish_lan_sync)
        except Exception as exc:
            if not self.closing:
                self.root.after(0, lambda err=str(exc): self._handle_move_error("LAN Sync Error", err))

    def _on_lan_message(self, msg):
        if self.closing:
            return
        mtype = msg.get("type")
        if mtype == "HELLO_REQ":
            guest_nick = str(msg.get("guest_name") or "").strip()[:18]
            if guest_nick:
                self._lan_peer_name = guest_nick
                self._refresh_clocks()
                self._refresh_lan_mode_label()
            meta = getattr(self, "_lan_host_meta", None)
            if meta and self.lan_session and self.lan_session.connected:
                self.lan_session.send("HELLO", **meta)
            return
        if mtype == "PING":
            if self.lan_session and self.lan_session.connected:
                self.lan_session.send("PONG", ts=msg.get("ts"))
            return
        if mtype == "PONG":
            ts = msg.get("ts")
            if isinstance(ts, (int, float)):
                self._lan_ping_ms = max(1, int(round((time.monotonic() - float(ts)) * 1000)))
                self._refresh_lan_mode_label()
            return
        if mtype == "CHAT":
            sender_name = str(msg.get("from_name") or self._lan_peer_name or "Opponent")[:18]
            body = str(msg.get("text") or "").strip()
            if body:
                self._append_lan_chat(sender_name, body, is_local=False)
            return
        if mtype == "HELLO":
            if getattr(self, "_lan_hello_received", False) and not msg.get("rematch"):
                return
            self._lan_hello_received = True
            peer_nick = str(msg.get("peer_name") or msg.get("host_name") or "").strip()[:18]
            if peer_nick:
                self._lan_peer_name = peer_nick
            host_color = msg.get("host_color", HUMAN_COLOR_WHITE)
            guest_color = HUMAN_COLOR_BLACK if host_color == HUMAN_COLOR_WHITE else HUMAN_COLOR_WHITE
            tc = msg.get("time_control", "Untimed")
            init_fen = msg.get("initial_fen", STANDARD_START_FEN)
            replay = msg.get("replay_moves")
            self._start_lan_board(guest_color, tc, init_fen, replay_moves=replay)
        elif mtype == "MOVE":
            uci = str(msg.get("uci", "") or "")
            if uci and self.game_mode == MODE_LAN and self.game_status not in GAME_OVER_STATUSES:
                w_clk = msg.get("w_clock")
                b_clk = msg.get("b_clock")
                if isinstance(w_clk, (int, float)) and isinstance(b_clk, (int, float)):
                    self.white_clock = float(w_clk)
                    self.black_clock = float(b_clk)
                    self._refresh_clocks()
                self._apply_remote_lan_move(uci)
        elif mtype == "TAKEBACK_REQ" and self.game_mode == MODE_LAN and self.game_status not in GAME_OVER_STATUSES:
            peer_nick = self._lan_peer_name or "Opponent"
            accepted = messagebox.askyesno("Takeback Request", f"{peer_nick} asks to undo the last move.\nAccept?")
            if self.lan_session and self.lan_session.connected:
                self.lan_session.send("TAKEBACK_ACC" if accepted else "TAKEBACK_DEC")
            if accepted:
                self._apply_lan_takeback()
        elif mtype == "TAKEBACK_ACC" and self.game_mode == MODE_LAN and self.game_status not in GAME_OVER_STATUSES:
            self._apply_lan_takeback()
        elif mtype == "TAKEBACK_DEC" and self.game_mode == MODE_LAN:
            self.opening_label.config(text="Takeback declined by opponent.")
        elif mtype == "RESIGN" and self.game_mode == MODE_LAN and self.game_status not in GAME_OVER_STATUSES:
            side = msg.get("side", "BLACK")
            self._stop_clock()
            self.game_status = "RESIGNED_WHITE" if side == HUMAN_COLOR_WHITE else "RESIGNED_BLACK"
            if self.position_history:
                self.position_history[-1]["status"] = self.game_status
            self._maybe_autosave_completed_game()
            play_sound("gameover", self.sound_enabled)
            self._update_controls()
            self.draw_board()
            if self.prompt_mode_on_start:
                self.root.after(200, self.show_post_game_summary)
        elif mtype == "DRAW_OFFER" and self.game_mode == MODE_LAN and self.game_status not in GAME_OVER_STATUSES:
            accepted = messagebox.askyesno("LAN Draw Offer", "Opponent offers a draw.\nAccept?")
            if self.lan_session:
                self.lan_session.send("DRAW_RESPONSE", accepted=bool(accepted))
            if accepted:
                self._stop_clock()
                self.game_status = "DRAW_AGREED"
                if self.position_history:
                    self.position_history[-1]["status"] = self.game_status
                self._maybe_autosave_completed_game()
                play_sound("gameover", self.sound_enabled)
                self._update_controls()
                self.draw_board()
        elif mtype == "DRAW_RESPONSE" and msg.get("accepted") and self.game_mode == MODE_LAN and self.game_status not in GAME_OVER_STATUSES:
            self._stop_clock()
            self.game_status = "DRAW_AGREED"
            if self.position_history:
                self.position_history[-1]["status"] = self.game_status
            self._maybe_autosave_completed_game()
            play_sound("gameover", self.sound_enabled)
            self._update_controls()
            self.draw_board()
        elif mtype == "REMATCH_REQ" and self.game_mode == MODE_LAN:
            accepted = messagebox.askyesno("Wi-Fi / LAN Rematch", "Opponent wants a rematch (swapped colors).\nAccept?")
            if accepted and self.lan_session and self.lan_session.connected:
                new_local = HUMAN_COLOR_BLACK if self.human_color == HUMAN_COLOR_WHITE else HUMAN_COLOR_WHITE
                meta = getattr(self, "_lan_host_meta", None) or {}
                chess960 = bool(meta.get("chess960", False))
                init_fen = generate_chess960_fen() if chess960 else STANDARD_START_FEN
                tc = self.time_control_name
                if self.lan_session.is_host:
                    self._lan_host_meta = {
                        "host_color": new_local,
                        "time_control": tc,
                        "initial_fen": init_fen,
                        "chess960": chess960,
                    }
                self.lan_session.send(
                    "REMATCH_ACC",
                    peer_color=HUMAN_COLOR_BLACK if new_local == HUMAN_COLOR_WHITE else HUMAN_COLOR_WHITE,
                    time_control=tc,
                    initial_fen=init_fen,
                )
                self._start_lan_board(new_local, tc, init_fen)
        elif mtype == "REMATCH_ACC" and self.game_mode == MODE_LAN:
            new_local = msg.get("peer_color") or (
                HUMAN_COLOR_BLACK if self.human_color == HUMAN_COLOR_WHITE else HUMAN_COLOR_WHITE
            )
            tc = msg.get("time_control", self.time_control_name)
            init_fen = msg.get("initial_fen", STANDARD_START_FEN)
            if self.lan_session and self.lan_session.is_host:
                meta = getattr(self, "_lan_host_meta", None) or {}
                self._lan_host_meta = {
                    "host_color": new_local,
                    "time_control": tc,
                    "initial_fen": init_fen,
                    "chess960": bool(meta.get("chess960", False)),
                }
            self._start_lan_board(new_local, tc, init_fen)

    def request_lan_rematch(self):
        if (
            self.game_mode == MODE_LAN
            and self.lan_session
            and self.lan_session.connected
            and self.game_status in GAME_OVER_STATUSES
        ):
            self.lan_session.send("REMATCH_REQ")
            self.mode_label.config(text="Wi-Fi/LAN: Rematch requested...")

    def request_lan_takeback(self):
        if (
            self.game_mode == MODE_LAN
            and self.lan_session
            and self.lan_session.connected
            and not self.engine_busy
            and self.game_status not in GAME_OVER_STATUSES
            and len(self.move_history) > 0
        ):
            self.lan_session.send("TAKEBACK_REQ")
            self.opening_label.config(text="Takeback request sent...")

    def _apply_lan_takeback(self):
        if not self.move_history or self.engine_busy:
            return
        self.engine_busy = True
        self._update_controls()
        gen = self._game_generation

        def _worker():
            try:
                with self.engine_lock:
                    self._ensure_engine_alive(replay_state=True)
                    self.engine.stdin.write("UNDO_MOVE\n")
                    self.engine.stdin.flush()
                    resp = self.engine.stdout.readline().strip()
                    if resp not in ("UNDO_OK", "OK"):
                        raise RuntimeError(f"Takeback failed ({resp})")
                    board, moves, status, turn = get_position(self.engine)
                    engine_eval = get_engine_evaluation(self.engine)
                    ai_eval = self._compute_live_ai_eval(status, turn)

                def _apply_ui():
                    if gen != self._game_generation or self.closing:
                        return
                    self.engine_busy = False
                    self.selected_square = None
                    self.selected_moves = []
                    if self.move_history:
                        undone_mv = self.move_history.pop()
                    else:
                        undone_mv = ""
                    if self.san_history:
                        self.san_history.pop()
                    if len(self.position_history) > 1:
                        self.position_history.pop()
                    if self.eval_history:
                        self.eval_history.pop()
                    snap = self.position_history[-1] if self.position_history else None
                    if snap:
                        self.captured_by_white = list(snap["captured_by_white"])
                        self.captured_by_black = list(snap["captured_by_black"])
                        self.last_move = snap["last_move"]
                    else:
                        self.last_move = None
                    self.view_index = len(self.position_history) - 1
                    self.board = [r[:] for r in board]
                    self.legal_moves = moves
                    self.game_status = status
                    self.white_turn = (turn == "WHITE")
                    self.update_move_history()
                    self._refresh_captured_display()
                    self.update_evaluation_panel(board, engine_eval=engine_eval, ai_eval=ai_eval)
                    self._refresh_clocks()
                    self._update_controls()
                    self.opening_label.config(text=f"Takeback accepted ({undone_mv}).")
                    self.draw_board()

                if not self.closing:
                    self.root.after(0, _apply_ui)
            except Exception as exc:
                if not self.closing:
                    self.root.after(0, lambda err=str(exc): self._handle_move_error("Takeback Error", err))

        threading.Thread(target=_worker, daemon=True).start()

    def _append_lan_chat(self, sender, text, is_local=False):
        self._lan_chat_log.append((sender, text, is_local))
        if len(self._lan_chat_log) > 80:
            self._lan_chat_log = self._lan_chat_log[-80:]
        win = getattr(self, "_lan_chat_win", None)
        if win is not None and win.winfo_exists():
            self._render_lan_chat_box()
        elif not is_local:
            self._lan_unread_chat = getattr(self, "_lan_unread_chat", 0) + 1
            self.opening_label.config(text=f"💬 {sender}: {text[:38]}")
            self._update_controls()

    def _render_lan_chat_box(self):
        box = getattr(self, "_lan_chat_listbox", None)
        if box is None or not box.winfo_exists():
            return
        box.delete(0, tk.END)
        for sender, text, _ in self._lan_chat_log:
            box.insert(tk.END, f"{sender}: {text}")
        box.yview_moveto(1.0)

    def open_lan_chat_dialog(self):
        if self.game_mode != MODE_LAN or not self.lan_session or not self.lan_session.connected:
            return
        self._lan_unread_chat = 0
        self._update_controls()
        win = getattr(self, "_lan_chat_win", None)
        if win is not None and win.winfo_exists():
            win.lift()
            self._render_lan_chat_box()
            return

        t = self.theme
        win = tk.Toplevel(self.root)
        win.title(f"Match Chat — vs {self._lan_peer_name or 'Opponent'}")
        win.configure(bg=t["sidebar"])
        win.geometry("330x320")
        win.transient(self.root)
        self._lan_chat_win = win

        tk.Label(
            win,
            text=f"💬 Chat with {self._lan_peer_name or 'Opponent'}",
            font=("Segoe UI", 10, "bold"),
            fg=t["accent_soft"],
            bg=t["sidebar"],
            padx=12,
            pady=6,
        ).pack(anchor="w")

        box = tk.Listbox(
            win,
            font=("Segoe UI", 9),
            bg=t["list_bg"],
            fg=t["text"],
            selectbackground=t["accent_blue"],
            bd=0,
            highlightthickness=1,
            highlightbackground=t["border"],
        )
        box.pack(fill="both", expand=True, padx=12, pady=(0, 6))
        self._lan_chat_listbox = box
        self._render_lan_chat_box()

        def send_text(msg_text):
            clean = str(msg_text or "").strip()
            if not clean or not self.lan_session or not self.lan_session.connected:
                return
            self.lan_session.send("CHAT", from_name=self.player_name, text=clean)
            self._append_lan_chat(self.player_name, clean, is_local=True)

        rx_row = tk.Frame(win, bg=t["sidebar"])
        rx_row.pack(fill="x", padx=12, pady=(0, 6))
        for rx in ("👋 GLHF!", "👏 Nice!", "😅 Oops!", "🤝 GG!"):
            tk.Button(
                rx_row,
                text=rx,
                font=("Segoe UI", 8),
                bg=t["btn_bg"],
                fg=t["text"],
                relief="flat",
                bd=0,
                padx=5,
                pady=2,
                cursor="hand2",
                command=lambda r=rx: send_text(r),
            ).pack(side="left", expand=True, fill="x", padx=2)

        in_row = tk.Frame(win, bg=t["sidebar"])
        in_row.pack(fill="x", padx=12, pady=(0, 10))
        entry_var = tk.StringVar()
        ent = tk.Entry(
            in_row,
            textvariable=entry_var,
            font=("Segoe UI", 9),
            bg=t["list_bg"],
            fg=t["text"],
            insertbackground=t["text"],
            relief="flat",
            bd=5,
        )
        ent.pack(side="left", fill="x", expand=True, padx=(0, 6))

        def on_send(_ev=None):
            val = entry_var.get()
            entry_var.set("")
            send_text(val)

        ent.bind("<Return>", on_send)
        tk.Button(
            in_row,
            text="Send",
            font=("Segoe UI", 9, "bold"),
            bg=t["accent_blue"],
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            padx=10,
            pady=4,
            cursor="hand2",
            command=on_send,
        ).pack(side="right")
        ent.focus_set()

    def _apply_remote_lan_move(self, uci):
        self.engine_busy = True
        self._update_controls()
        gen = self._game_generation
        board_before = [row[:] for row in self.board]
        moves_before = list(self.legal_moves)
        threading.Thread(
            target=self._process_remote_lan_worker,
            args=(uci, board_before, moves_before, gen),
            daemon=True,
        ).start()

    def _process_remote_lan_worker(self, uci, board_before, moves_before, gen):
        try:
            cap = get_captured_piece(board_before, uci)
            with self.engine_lock:
                self._ensure_engine_alive(replay_state=True)
                resp = send_move_to_engine(self.engine, uci)
                if resp != "MOVE_OK":
                    raise RuntimeError(f"Peer LAN move rejected: {uci} ({resp})")
                board, moves, status, turn = get_position(self.engine)
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)
            if gen != self._game_generation or self.closing:
                return
            san_text = format_san_move(board_before, moves_before, uci, next_status=status)
            anim_pair = (uci[:2], uci[2:4]) if len(uci) >= 4 else None
            self.root.after(
                0,
                lambda: self.update_position(
                    board, moves, status, turn,
                    last_move=uci, appended_move=uci, appended_san=san_text,
                    captured_piece=cap, keep_busy=False,
                    engine_eval=engine_eval, ai_eval=ai_eval, animate_from=anim_pair
                ),
            )
        except Exception as exc:
            if not self.closing:
                self.root.after(0, lambda err=str(exc): self._handle_move_error("LAN Move Error", err))

    def _on_lan_disconnect(self, reason):
        self._lan_connected = False
        if self.game_mode == MODE_LAN:
            self.mode_label.config(text=f"LAN: Disconnected ({reason})")
            self._update_controls()

    def _exit_variation_if_active(self):
        if not self.variation_mode and not self.variation_snapshots:
            return
        self.variation_mode = False
        self.variation_anchor = None
        self.variation_moves = []
        self.variation_san = []
        self.variation_snapshots = []
        self.variation_view_idx = -1

    def toggle_aivai_pause(self):
        if self.closing or self.game_mode != MODE_AIVAI or self.game_status in GAME_OVER_STATUSES:
            return
        if self.aivai_paused:
            self.resume_aivai()
        else:
            self.stop_aivai()

    def stop_aivai(self):
        if self.closing or self.game_mode != MODE_AIVAI or self.game_status in GAME_OVER_STATUSES:
            return
        self._game_generation += 1
        self._cancel_animation()
        self._stop_autoplay()
        self.aivai_paused = True
        self.engine_busy = False
        stop_idx = max(0, len(self.position_history) - 1) if self.position_history else 0
        self.aivai_stop_index = stop_idx
        if self.position_history and 0 <= stop_idx < len(self.position_history):
            self._apply_view_index(stop_idx)
        else:
            self._update_controls()
            self.draw_board()

    def return_to_aivai_stop(self):
        if self.closing or self.game_mode != MODE_AIVAI:
            return
        self._cancel_animation()
        self._stop_autoplay()
        self._exit_variation_if_active()
        target = self.aivai_stop_index
        if target is None and self.position_history:
            target = len(self.position_history) - 1
        if target is not None and self.position_history and 0 <= target < len(self.position_history):
            self._apply_view_index(target)
        else:
            self._update_controls()
            self.draw_board()

    def resume_aivai(self):
        if self.closing or self.game_mode != MODE_AIVAI or self.game_status in GAME_OVER_STATUSES:
            return
        if self.variation_mode or (
            self.aivai_stop_index is not None and self.view_index != self.aivai_stop_index
        ):
            self.return_to_aivai_stop()
        self.aivai_paused = False
        self.aivai_stop_index = None
        self._game_generation += 1
        gen = self._game_generation
        self.engine_busy = True
        self.selected_square = None
        self.selected_moves = []
        self._update_controls()
        self.draw_board()
        threading.Thread(
            target=self._resume_aivai_worker,
            args=(gen,),
            daemon=True,
        ).start()

    def _resume_aivai_worker(self, gen):
        try:
            start_fen = self.initial_fen or STANDARD_START_FEN
            moves_to_replay = list(self.move_history)
            with self.engine_lock:
                if gen != self._game_generation or self.closing:
                    return
                self._ensure_engine_alive(replay_state=False)
                self.engine.stdin.write("NEW_GAME\n")
                self.engine.stdin.flush()
                if self.engine.stdout.readline().strip() != "NEW_GAME_OK":
                    raise RuntimeError("Failed resetting engine to resume AI vs AI.")
                if start_fen != STANDARD_START_FEN:
                    if not set_fen(self.engine, start_fen):
                        raise RuntimeError(f"Failed setting FEN on resume: {start_fen}")
                for mv in moves_to_replay:
                    if send_move_to_engine(self.engine, mv) != "MOVE_OK":
                        raise RuntimeError(f"Failed replaying move {mv} on resume.")
                board, moves, status, turn = get_position(self.engine)
            if gen != self._game_generation or self.closing or self.aivai_paused:
                return
            self.process_ai_turn(board, moves, status, turn, gen=gen)
        except Exception as exc:
            if not self.closing and gen == self._game_generation:
                self.root.after(0, lambda err=str(exc): self._handle_move_error("AI Resume Error", err))

    def _begin_variation_at(self, anchor_idx):
        if not self.position_history or not (0 <= anchor_idx < len(self.position_history)):
            return False
        snap = dict(self.position_history[anchor_idx])
        if snap["status"] in GAME_OVER_STATUSES:
            return False
        self._stop_autoplay()
        self._cancel_animation()
        self.variation_mode = True
        self.variation_anchor = anchor_idx
        self.variation_moves = []
        self.variation_san = []
        self.variation_snapshots = [snap]
        self.variation_view_idx = 0
        self.selected_square = None
        self.selected_moves = []
        return True

    def toggle_variation_mode(self):
        if self.engine_busy or self.review_busy or not self.position_history:
            return
        if self.game_mode in (MODE_PUZZLE, MODE_LAN):
            return
        if self.variation_mode:
            anchor = self.variation_anchor
            self._exit_variation_if_active()
            if anchor is not None and 0 <= anchor < len(self.position_history):
                self._apply_view_index(anchor)
            else:
                self._update_controls()
                self.draw_board()
            return

        anchor = self.view_index if 0 <= self.view_index < len(self.position_history) else len(self.position_history) - 1
        if not self._begin_variation_at(anchor):
            return
        self.engine_busy = True
        self._update_controls()
        threading.Thread(
            target=self._sync_engine_to_variation,
            args=(anchor, []),
            daemon=True,
        ).start()

    def _sync_engine_to_variation(self, anchor_idx, var_moves):
        try:
            moves_to_replay = list(self.move_history[:anchor_idx]) + list(var_moves)
            start_fen = self.initial_fen or STANDARD_START_FEN
            with self.engine_lock:
                self._ensure_engine_alive(replay_state=False)
                self.engine.stdin.write("NEW_GAME\n")
                self.engine.stdin.flush()
                if self.engine.stdout.readline().strip() != "NEW_GAME_OK":
                    raise RuntimeError("Variation reset failed")
                if start_fen != STANDARD_START_FEN:
                    set_fen(self.engine, start_fen)
                for mv in moves_to_replay:
                    if send_move_to_engine(self.engine, mv) != "MOVE_OK":
                        raise RuntimeError(f"Variation replay failed on {mv}")
                board, moves, status, turn = get_position(self.engine)
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)
            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._apply_variation_state(board, moves, status, turn, engine_eval, ai_eval),
                )
        except Exception as exc:
            if not self.closing:
                self.root.after(0, lambda err=str(exc): self._handle_move_error("Variation Error", err))

    def _apply_variation_state(self, board, moves, status, turn, engine_eval, ai_eval):
        if self.closing:
            return
        self.engine_busy = False
        if not self.variation_mode:
            return
        self.board = [r[:] for r in board]
        self.legal_moves = list(moves)
        self.game_status = status
        self.white_turn = (turn == "WHITE")
        if self.variation_snapshots and 0 <= self.variation_view_idx < len(self.variation_snapshots):
            self.variation_snapshots[self.variation_view_idx]["legal_moves"] = list(moves)
        self.update_evaluation_panel(self.board, engine_eval=engine_eval, ai_eval=ai_eval)
        self._update_opening_banner(self.view_index)
        self._update_controls()
        self.draw_board()

    def play_variation_move(self, move):
        if not self.variation_mode or self.engine_busy:
            return
        board_before = [r[:] for r in self.board]
        moves_before = list(self.legal_moves)
        self.engine_busy = True
        self._update_controls()

        def worker():
            try:
                anchor = self.variation_anchor or 0
                base_moves = list(self.move_history[:anchor])
                cur_var = list(self.variation_moves[:self.variation_view_idx])
                start_fen = self.initial_fen or STANDARD_START_FEN
                cap = get_captured_piece(board_before, move)
                with self.engine_lock:
                    self._ensure_engine_alive(replay_state=False)
                    self.engine.stdin.write("NEW_GAME\n")
                    self.engine.stdin.flush()
                    if self.engine.stdout.readline().strip() != "NEW_GAME_OK":
                        raise RuntimeError("Variation engine reset failed")
                    if start_fen != STANDARD_START_FEN:
                        set_fen(self.engine, start_fen)
                    for past_mv in base_moves + cur_var:
                        if send_move_to_engine(self.engine, past_mv) != "MOVE_OK":
                            raise RuntimeError(f"Variation state replay failed at {past_mv}")
                    if send_move_to_engine(self.engine, move) != "MOVE_OK":
                        raise RuntimeError(f"Illegal variation move: {move}")
                    board, moves, status, turn = get_position(self.engine)
                    engine_eval = get_engine_evaluation(self.engine)
                    ai_eval = self._compute_live_ai_eval(status, turn)
                san_text = format_san_move(board_before, moves_before, move, next_status=status)
                snap = {
                    "board": [r[:] for r in board],
                    "status": status,
                    "white_turn": (turn == "WHITE"),
                    "last_move": move,
                    "engine_eval": engine_eval,
                    "ai_eval": ai_eval,
                    "legal_moves": list(moves),
                    "captured_by_white": list(self.captured_by_white) + ([cap] if cap and cap.islower() else []),
                    "captured_by_black": list(self.captured_by_black) + ([cap] if cap and cap.isupper() else []),
                }
                if not self.closing:
                    def finish():
                        self.engine_busy = False
                        if not self.variation_mode:
                            return
                        keep_n = self.variation_view_idx
                        self.variation_moves = list(self.variation_moves[:keep_n]) + [move]
                        self.variation_san = list(self.variation_san[:keep_n]) + [san_text]
                        self.variation_snapshots = list(self.variation_snapshots[: keep_n + 1]) + [snap]
                        self.variation_view_idx = len(self.variation_snapshots) - 1
                        self.board = [r[:] for r in board]
                        self.legal_moves = list(moves)
                        self.game_status = status
                        self.white_turn = (turn == "WHITE")
                        self.last_move = move
                        self.captured_by_white = list(snap["captured_by_white"])
                        self.captured_by_black = list(snap["captured_by_black"])
                        self.selected_square = None
                        self.selected_moves = []
                        play_sound("capture" if cap else "move", self.sound_enabled)
                        self.update_evaluation_panel(self.board, engine_eval=engine_eval, ai_eval=ai_eval)
                        self._update_opening_banner(self.view_index)
                        self._update_controls()
                        self.draw_board()
                    self.root.after(0, finish)
            except Exception as exc:
                if not self.closing:
                    self.root.after(0, lambda err=str(exc): self._handle_move_error("Variation Move Error", err))

        threading.Thread(target=worker, daemon=True).start()

    def on_sidebar_difficulty_change(self, _choice=None):
        self._save_preferences()

    def apply_custom_time_control(self, minutes, increment, confirm_reset=False):
        label, spec = parse_custom_time_control(minutes, increment)
        if label not in TIME_CONTROLS:
            TIME_CONTROLS[label] = spec
            if hasattr(self, "time_menu"):
                menu = self.time_menu["menu"]
                idx_custom = menu.index("end")
                menu.insert_radiobutton(
                    max(0, idx_custom),
                    label=label,
                    variable=self.time_var,
                    value=label,
                    command=lambda ch=label: self.on_sidebar_time_change(ch)
                )
        self.time_var.set(label)
        if not self.move_history and self.game_status not in GAME_OVER_STATUSES:
            self._reset_clocks(label)
            self._start_clock()
            self._save_preferences()
            return label
        if (not confirm_reset) or messagebox.askyesno(
            "Change Time Control",
            f"Start a new game with {label}?"
        ):
            self.new_game(time_control=label)
        else:
            self.time_var.set(self.time_control_name)
        return label

    def prompt_custom_time_control(self):
        self._in_modal = True
        self._stop_clock()
        custom_vals = {"value": None}
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Custom Time Control")
            dialog.resizable(False, False)
            dialog.configure(bg=THEME["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog,
                text="Custom Clock (Minutes + Increment)",
                font=("Segoe UI", 11, "bold"),
                fg=THEME["text"],
                bg=THEME["sidebar"],
                padx=20
            ).pack(pady=(14, 8))

            row = tk.Frame(dialog, bg=THEME["card"], padx=14, pady=10)
            row.pack(fill="x", padx=20, pady=(0, 10))

            tk.Label(row, text="Minutes (1–180):", font=("Segoe UI", 9, "bold"), fg=THEME["text"], bg=THEME["card"]).grid(row=0, column=0, sticky="w", pady=4)
            mins_entry = tk.Entry(row, width=8, font=("Consolas", 10), bg=THEME["list_bg"], fg=THEME["text"], insertbackground=THEME["text"], relief="flat", bd=4)
            mins_entry.insert(0, "5")
            mins_entry.grid(row=0, column=1, padx=(10, 0), pady=4)

            tk.Label(row, text="Increment sec (0–60):", font=("Segoe UI", 9, "bold"), fg=THEME["text"], bg=THEME["card"]).grid(row=1, column=0, sticky="w", pady=4)
            inc_entry = tk.Entry(row, width=8, font=("Consolas", 10), bg=THEME["list_bg"], fg=THEME["text"], insertbackground=THEME["text"], relief="flat", bd=4)
            inc_entry.insert(0, "3")
            inc_entry.grid(row=1, column=1, padx=(10, 0), pady=4)

            btn_row = tk.Frame(dialog, bg=THEME["sidebar"], padx=20)
            btn_row.pack(fill="x", pady=(0, 14))

            def on_apply():
                try:
                    mins = int(mins_entry.get().strip())
                    inc = int(inc_entry.get().strip())
                    parse_custom_time_control(mins, inc)
                    custom_vals["value"] = (mins, inc)
                    dialog.destroy()
                except Exception as exc:
                    messagebox.showerror("Invalid Time Control", str(exc), parent=dialog)

            tk.Button(
                btn_row,
                text="Apply",
                font=("Segoe UI", 10, "bold"),
                bg=THEME["accent_blue"],
                fg="#FFFFFF",
                relief="flat",
                bd=0,
                pady=6,
                cursor="hand2",
                command=on_apply
            ).pack(side="left", expand=True, fill="x", padx=(0, 4))

            tk.Button(
                btn_row,
                text="Cancel",
                font=("Segoe UI", 10),
                bg=THEME["btn_bg"],
                fg=THEME["text"],
                relief="flat",
                bd=0,
                pady=6,
                cursor="hand2",
                command=dialog.destroy
            ).pack(side="left", expand=True, fill="x", padx=(4, 0))

            dialog.bind("<Return>", lambda _e: on_apply())
            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            dialog.update_idletasks()
            x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_width()) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_height()) // 2
            dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False

        if custom_vals["value"] is not None:
            mins, inc = custom_vals["value"]
            return self.apply_custom_time_control(mins, inc, confirm_reset=True)
        self.time_var.set(self.time_control_name)
        self._start_clock()
        return None

    def on_sidebar_time_change(self, choice):
        if self.engine_busy:
            self.time_var.set(self.time_control_name)
            return
        if choice == "Custom...":
            self.prompt_custom_time_control()
            return
        if choice not in TIME_CONTROLS:
            spec = resolve_time_control_spec(choice)
            if spec is not None:
                TIME_CONTROLS[choice] = spec
            else:
                self.time_var.set(self.time_control_name)
                return
        if choice == self.time_control_name:
            return
        if not self.move_history and self.game_status not in GAME_OVER_STATUSES:
            self._reset_clocks(choice)
            self._start_clock()
            self._save_preferences()
            return
        if messagebox.askyesno(
            "Change Time Control",
            f"Start a new game with {choice}?"
        ):
            self.new_game(time_control=choice)
        else:
            self.time_var.set(self.time_control_name)

    def on_sidebar_side_change(self, choice):
        if self.engine_busy or self.game_mode != MODE_PVAI:
            self.side_var.set(
                "White" if self.human_color == HUMAN_COLOR_WHITE else "Black"
            )
            return
        if choice == "Random":
            resolved = random.choice((HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK))
        elif choice == "Black":
            resolved = HUMAN_COLOR_BLACK
        else:
            resolved = HUMAN_COLOR_WHITE

        if not self.move_history and self.game_status not in GAME_OVER_STATUSES:
            self._apply_game_config(
                self.game_mode,
                resolved,
                self.time_control_name
            )
            self.side_var.set(
                "White" if resolved == HUMAN_COLOR_WHITE else "Black"
            )
            self._maybe_start_ai_opening()
            return

        if messagebox.askyesno(
            "Change Side",
            f"Start a new game playing as {choice}?"
        ):
            self.new_game(mode=MODE_PVAI, human_color=resolved)
        else:
            self.side_var.set(
                "White" if self.human_color == HUMAN_COLOR_WHITE else "Black"
            )

    def _maybe_start_ai_opening(self):
        if (
            not self.closing
            and self.game_status not in GAME_OVER_STATUSES
            and not self.engine_busy
            and should_ai_move_for_turn(
                self.game_mode,
                self.game_status,
                "WHITE" if self.white_turn else "BLACK",
                self.human_color,
            )
        ):
            self.engine_busy = True
            self._update_controls()
            self.draw_board()
            board_copy = [r[:] for r in self.board]
            moves_copy = list(self.legal_moves)
            status_copy = self.game_status
            turn_str = "WHITE" if self.white_turn else "BLACK"
            gen = self._game_generation
            threading.Thread(
                target=self.process_ai_turn,
                args=(board_copy, moves_copy, status_copy, turn_str, gen),
                daemon=True
            ).start()

    def _reset_clocks(self, time_control=None):
        self._stop_clock()
        if time_control in TIME_CONTROLS:
            self.time_control_name = time_control
        spec = TIME_CONTROLS.get(self.time_control_name)
        if spec is None:
            self.white_time = None
            self.black_time = None
        else:
            base_seconds, _ = spec
            self.white_time = float(base_seconds)
            self.black_time = float(base_seconds)
        self._refresh_clocks()

    def _stop_clock(self):
        if self._clock_after_id is not None:
            try:
                self.root.after_cancel(self._clock_after_id)
            except Exception:
                pass
            self._clock_after_id = None
        self._clock_last_tick = None

    def _start_clock(self):
        self._stop_clock()
        if (
            self.closing
            or self._in_modal
            or TIME_CONTROLS.get(self.time_control_name) is None
            or self.game_status in GAME_OVER_STATUSES
        ):
            return
        self._clock_last_tick = time.monotonic()
        self._clock_after_id = self.root.after(100, self._tick_clock)

    def _apply_increment(self, moved_white):
        spec = TIME_CONTROLS.get(self.time_control_name)
        if spec is None or self.game_status in GAME_OVER_STATUSES:
            return
        _, increment = spec
        if increment <= 0:
            return
        if moved_white and self.white_time is not None:
            self.white_time += increment
        elif (not moved_white) and self.black_time is not None:
            self.black_time += increment
        self._refresh_clocks()

    def _tick_clock(self):
        self._clock_after_id = None
        if (
            self.closing
            or self._in_modal
            or TIME_CONTROLS.get(self.time_control_name) is None
            or self.game_status in GAME_OVER_STATUSES
            or not self.board
        ):
            self._clock_last_tick = None
            return

        now = time.monotonic()
        if self._clock_last_tick is not None:
            elapsed = max(0.0, now - self._clock_last_tick)
            if self.white_turn and self.white_time is not None:
                self.white_time = max(0.0, self.white_time - elapsed)
                if self.white_time <= 0.0:
                    self._handle_timeout(True)
                    return
            elif (not self.white_turn) and self.black_time is not None:
                self.black_time = max(0.0, self.black_time - elapsed)
                if self.black_time <= 0.0:
                    self._handle_timeout(False)
                    return

        self._clock_last_tick = now
        self._refresh_clocks()
        self._clock_after_id = self.root.after(100, self._tick_clock)

    def _handle_timeout(self, white_flagged):
        self._stop_clock()
        self.selected_square = None
        self.selected_moves = []
        self.game_status = "TIMEOUT_WHITE" if white_flagged else "TIMEOUT_BLACK"
        if self.position_history:
            self.position_history[-1]["status"] = self.game_status
        self._maybe_autosave_completed_game()
        self._refresh_clocks()
        self._update_controls()
        if self.is_viewing_live():
            self.draw_board()

    def _refresh_clocks(self):
        if self.closing:
            return
        top_is_white = self.board_flipped
        top_name = "White" if top_is_white else "Black"
        bottom_name = "Black" if top_is_white else "White"
        if self.game_mode == MODE_PVAI:
            if (self.human_color == HUMAN_COLOR_WHITE) == top_is_white:
                top_name += " (You)"
            else:
                top_name += " (AI)"
            if (self.human_color == HUMAN_COLOR_WHITE) != top_is_white:
                bottom_name += " (You)"
            else:
                bottom_name += " (AI)"
        elif self.game_mode == MODE_LAN:
            my_nick = getattr(self, "player_name", "You") or "You"
            peer_nick = getattr(self, "_lan_peer_name", "Opponent") or "Opponent"
            if (self.human_color == HUMAN_COLOR_WHITE) == top_is_white:
                top_name += f" ({my_nick})"
                bottom_name += f" ({peer_nick})"
            else:
                top_name += f" ({peer_nick})"
                bottom_name += f" ({my_nick})"

        top_val = self.white_time if top_is_white else self.black_time
        bottom_val = self.black_time if top_is_white else self.white_time

        top_active = (
            self.game_status not in GAME_OVER_STATUSES
            and TIME_CONTROLS.get(self.time_control_name) is not None
            and (self.white_turn == top_is_white)
        )
        bottom_active = (
            self.game_status not in GAME_OVER_STATUSES
            and TIME_CONTROLS.get(self.time_control_name) is not None
            and (self.white_turn != top_is_white)
        )

        t = self.theme
        active_time_fg = t["text"] if self.sidebar_theme_name == "Arctic Light" else "#FFFFFF"
        self.top_clock_name.config(
            text=top_name,
            fg=t["accent_soft"] if top_active else t["muted"]
        )
        self.top_clock_time.config(
            text=format_clock_time(top_val),
            fg="#F87171" if (top_val is not None and top_val < 15.0) else (
                active_time_fg if top_active else t["text"]
            )
        )
        self.bottom_clock_name.config(
            text=bottom_name,
            fg=t["accent_soft"] if bottom_active else t["muted"]
        )
        self.bottom_clock_time.config(
            text=format_clock_time(bottom_val),
            fg="#F87171" if (bottom_val is not None and bottom_val < 15.0) else (
                active_time_fg if bottom_active else t["text"]
            )
        )

        top_caps = self.captured_by_white if top_is_white else self.captured_by_black
        bottom_caps = self.captured_by_black if top_is_white else self.captured_by_white
        self.top_captured_label.config(text=format_captured_tray(top_caps))
        self.bottom_captured_label.config(text=format_captured_tray(bottom_caps))

        if hasattr(self, "top_advantage_label") and hasattr(self, "bottom_advantage_label"):
            mat_score = int(round(analyze_material(self.board)["score"])) if self.board else 0
            top_adv = mat_score if top_is_white else -mat_score
            bottom_adv = -top_adv
            self.top_advantage_label.config(text=f"+{top_adv}" if top_adv > 0 else "")
            self.bottom_advantage_label.config(text=f"+{bottom_adv}" if bottom_adv > 0 else "")

    def toggle_sound(self):
        self.sound_enabled = not self.sound_enabled
        self.sound_button.config(text="🔊" if self.sound_enabled else "🔇")
        self._save_preferences()

    def set_board_theme(self, theme_name):
        if theme_name not in BOARD_THEMES:
            return
        self.board_theme_name = theme_name
        if hasattr(self, "theme_var"):
            self.theme_var.set(theme_name)
        self._save_preferences()
        self.draw_board()

    def toggle_3d_board(self):
        self.set_3d_board(not getattr(self, "board_3d_mode", False))

    def set_3d_board(self, enabled, save=True):
        self.board_3d_mode = bool(enabled)
        if hasattr(self, "board_3d_var"):
            self.board_3d_var.set(self.board_3d_mode)
        if self.board_3d_mode and self.piece_style == "Vector Staunton":
            self.piece_style = "3D Sculpted"
        elif (not self.board_3d_mode) and self.piece_style == "3D Sculpted":
            self.piece_style = "Vector Staunton"
        if hasattr(self, "piece_style_var"):
            self.piece_style_var.set(self.piece_style)
        self._refresh_3d_button()
        if save:
            self._save_preferences()
        self.draw_board()

    def _refresh_3d_button(self):
        if not hasattr(self, "board_3d_button"):
            return
        t = self.theme
        if getattr(self, "board_3d_mode", False):
            self.board_3d_button.configure(bg=t["accent_blue"], fg="#FFFFFF", activebackground=t["accent_primary_hover"])
        else:
            self.board_3d_button.configure(bg=t["btn_bg"], fg=t["text"], activebackground=t["btn_active"])

    def toggle_board_eval_bar(self):
        self.set_show_board_eval_bar(not self.show_eval_bar)

    def set_show_board_eval_bar(self, enabled, save=True):
        self.show_eval_bar = bool(enabled)
        if hasattr(self, "show_eval_bar_var"):
            self.show_eval_bar_var.set(self.show_eval_bar)
        if hasattr(self, "board_eval_bar"):
            self.board_eval_bar.pack_forget()
            if self.show_eval_bar:
                self.board_eval_bar.pack(
                    side="left", fill="y", padx=(0, 8), pady=(44, 12), before=self.canvas
                )
                self._draw_board_eval_bar(self.current_eval_score)
        if save:
            self._save_preferences()
        self.draw_board()

    def _refresh_sidebar_tabs(self):
        if not hasattr(self, "tab_btn_moves"):
            return
        t = self.theme
        active = getattr(self, "active_sidebar_tab", "moves")
        mapping = (
            ("moves", self.tab_btn_moves),
            ("analysis", self.tab_btn_analysis),
            ("setup", self.tab_btn_setup),
        )
        for name, btn in mapping:
            if name == active:
                btn.configure(bg=t["accent_blue"], fg="#FFFFFF", activebackground=t["accent_primary_hover"])
            else:
                btn.configure(bg=t["btn_bg"], fg=t["muted"], activebackground=t["btn_active"])

    def switch_sidebar_tab(self, tab_name):
        if tab_name not in ("moves", "analysis", "setup"):
            return
        self.active_sidebar_tab = tab_name
        for f in (self.tab_moves_frame, self.tab_analysis_frame, self.tab_setup_frame):
            f.pack_forget()
        target = {
            "moves": self.tab_moves_frame,
            "analysis": self.tab_analysis_frame,
            "setup": self.tab_setup_frame,
        }[tab_name]
        target.pack(fill="both", expand=True)
        self._refresh_sidebar_tabs()
        if tab_name == "analysis" and not self.closing:
            self.root.after(15, lambda: self._draw_eval_bar(self.current_eval_score))

    def apply_sidebar_theme(self, theme_name, save=True):
        if theme_name not in SIDEBAR_THEMES:
            return
        self.sidebar_theme_name = theme_name
        self.theme = dict(SIDEBAR_THEMES[theme_name])
        if hasattr(self, "sidebar_theme_var"):
            self.sidebar_theme_var.set(theme_name)

        t = self.theme
        self.root.configure(bg=t["bg"])
        self.main_frame.configure(bg=t["bg"])
        self.play_page_frame.configure(bg=t["bg"])
        self.sub_page_frame.configure(bg=t["bg"])
        self.board_area_frame.configure(bg=t["bg"])
        self.canvas.configure(bg=t["bg"])
        self.board_eval_bar.configure(bg=t["list_bg"], highlightbackground=t["border"])

        self.history_frame.configure(bg=t["sidebar"], highlightbackground=t["border"])
        for frame in (
            self.header_frame,
            self.title_row,
            self.mode_row,
            self.sidebar_tab_bar,
            self.sidebar_tab_body,
            self.tab_moves_frame,
            self.tab_analysis_frame,
            self.tab_setup_frame,
            self.mode_switch_frame,
            self.setup_tools_row,
            self.setup_net_row,
            self.action_frame,
            self.review_frame,
            self.settings_frame,
            self.options_row,
            self.difficulty_frame,
            self.history_header_frame,
            self.opening_row,
        ):
            frame.configure(bg=t["sidebar"])

        for w in self.options_row.winfo_children() + self.difficulty_frame.winfo_children():
            if isinstance(w, tk.Label):
                w.configure(bg=t["sidebar"], fg=t["text"])
        self.title_label.configure(bg=t["sidebar"], fg=t["text"])
        self.mode_label.configure(bg=t["sidebar"], fg=t["accent_soft"])
        self.history_title.configure(bg=t["sidebar"], fg=t["muted"])
        self.opening_label.configure(bg=t["sidebar"], fg=t["accent_soft"])

        self.clock_frame.configure(bg=t["card"], highlightbackground=t["border"])
        self.eval_summary_frame.configure(bg=t["card"], highlightbackground=t["border"])
        self.eval_frame.configure(bg=t["card"], highlightbackground=t["border"])
        self.eval_header_row.configure(bg=t["card"])
        self.eval_detail_title.configure(bg=t["card"], fg=t["muted"])
        self.eval_live_badge.configure(bg=t["accent_badge_bg"], fg=t["accent_badge_fg"])
        self.eval_headline_label.configure(bg=t["card"])
        self.eval_bar.configure(bg=t["list_bg"])
        self.eval_graph.configure(bg=t["list_bg"])
        self.ai_eval_label.configure(bg=t["card"], fg=t["ai_eval_fg"])
        self.engine_eval_label.configure(bg=t["card"], fg=t["muted"])
        self.material_row.configure(bg=t["card"])
        self.white_material_label.configure(bg=t["card"], fg=t["text"])
        self.black_material_label.configure(bg=t["card"], fg=t["mat_black_fg"])
        self.material_diff_label.configure(bg=t["card"], fg=t["accent_soft"])

        for box in (self.top_clock_box, self.bottom_clock_box):
            box.configure(bg=t["list_bg"])
        for hdr in (self.top_clock_hdr, self.bottom_clock_hdr):
            hdr.configure(bg=t["list_bg"])
        for lbl in (self.top_captured_label, self.bottom_captured_label):
            lbl.configure(bg=t["list_bg"], fg=t["mat_black_fg"])
        self.top_advantage_label.configure(bg=t["list_bg"], fg=t["accent_badge_fg"])
        self.bottom_advantage_label.configure(bg=t["list_bg"], fg=t["accent_badge_fg"])

        self.history_list_frame.configure(bg=t["list_bg"], highlightbackground=t["border"])
        self.history_list.configure(bg=t["list_bg"], fg=t["text"], selectbackground=t["accent_blue"])

        for btn in (
            self.quick_modes_btn,
            self.fen_button,
            self.pgn_button,
            self.library_button,
            self.mobile_button,
            self.sound_button,
            self.theme_button,
            self.wifi_lan_btn,
            self.back_button,
            self.forward_button,
            self.live_button,
            self.flip_button,
            self.draw_button,
            self.autoplay_button,
            self.whatif_button,
        ):
            btn.configure(bg=t["btn_bg"], fg=t["text"], activebackground=t["btn_active"])

        self.hint_button.configure(
            bg=t["btn_bg"],
            fg="#B45309" if theme_name == "Arctic Light" else "#FDE047",
            activebackground=t["btn_active"],
            disabledforeground=t["disabled_fg"],
        )
        self.review_game_button.configure(
            bg=t["btn_bg"],
            fg=t["accent_badge_fg"],
            activebackground=t["btn_active"],
            disabledforeground=t["disabled_fg"],
        )
        self.play_from_here_button.configure(
            bg=t["accent_badge_bg"],
            fg=t["accent_badge_fg"],
            activebackground=t["accent_blue"],
            disabledforeground=t["disabled_fg"],
        )
        self.new_game_button.configure(
            bg=t["accent_blue"],
            activebackground=t["accent_primary_hover"],
        )
        if self.game_mode != MODE_AIVAI:
            self.resign_button.configure(bg=t["accent_red"])

        for menu_btn in (self.time_menu, self.side_menu, self.difficulty_menu):
            menu_btn.configure(bg=t["btn_bg"], fg=t["text"], activebackground=t["btn_active"])
            menu_btn["menu"].configure(bg=t["card"], fg=t["text"], activebackground=t["accent_blue"])
        for menu_obj in (self.pgn_menu, self.theme_menu):
            menu_obj.configure(bg=t["card"], fg=t["text"], activebackground=t["accent_blue"])

        self._refresh_3d_button()
        self._refresh_auto_flip_button()
        self._refresh_sidebar_tabs()
        self._refresh_mode_buttons()
        self._refresh_clocks()
        self._theme_pages()
        if self.board:
            self.update_evaluation_panel(self.board)
        self._draw_eval_graph()
        self._draw_board_eval_bar(self.current_eval_score)
        if save:
            self._save_preferences()

    def _shortcut_allowed(self):
        if self.closing or self._in_modal:
            return False
        try:
            focus = self.root.focus_get()
            if isinstance(focus, (tk.Entry, tk.Text)):
                return False
        except Exception:
            pass
        return True

    def _bind_shortcuts(self):
        self.root.bind("<Left>", lambda _e: self._shortcut_allowed() and self.step_back())
        self.root.bind("<Right>", lambda _e: self._shortcut_allowed() and self.step_forward())
        self.root.bind("<Home>", lambda _e: self._shortcut_allowed() and (self._cancel_animation(), self._apply_view_index(0)))
        self.root.bind("<End>", lambda _e: self._shortcut_allowed() and self.jump_to_live())
        self.root.bind("<KeyPress-f>", lambda _e: self._shortcut_allowed() and self.flip_board())
        self.root.bind("<KeyPress-F>", lambda _e: self._shortcut_allowed() and self.flip_board())
        self.root.bind("<KeyPress-h>", lambda _e: self._shortcut_allowed() and self.request_hint())
        self.root.bind("<KeyPress-H>", lambda _e: self._shortcut_allowed() and self.request_hint())
        self.root.bind("<space>", lambda _e: self._shortcut_allowed() and self.game_mode == MODE_AIVAI and self.toggle_aivai_pause())
        self.root.bind("<KeyPress-m>", lambda _e: self._shortcut_allowed() and self.toggle_sound())
        self.root.bind("<KeyPress-M>", lambda _e: self._shortcut_allowed() and self.toggle_sound())
        self.root.bind("<Escape>", lambda _e: self._shortcut_allowed() and self._clear_board_annotations())

    def _clear_board_annotations(self):
        self.selected_square = None
        self.selected_moves = []
        self.premove = None
        self._premove_selected = None
        self.user_arrows.clear()
        self.highlighted_squares.clear()
        self.hint_move = None
        self.draw_board()

    def on_history_click(self, event):
        if self.engine_busy or not self.position_history or self.history_list.size() == 0:
            return
        row = self.history_list.nearest(event.y)
        bbox = self.history_list.bbox(row)
        if not bbox:
            return
        bx, by, bw, bh = bbox
        if event.y < by or event.y > by + bh:
            return

        white_idx = row * 2 + 1
        black_idx = row * 2 + 2
        if white_idx >= len(self.position_history):
            return

        width = max(1, self.history_list.winfo_width())
        if black_idx < len(self.position_history) and event.x >= width * 0.52:
            target_idx = black_idx
        else:
            target_idx = white_idx

        self._cancel_animation()
        self._exit_variation_if_active()
        self._apply_view_index(target_idx)

    def export_pgn(self, save_dialog=True, copy_clipboard=True):
        white_name = (
            "Human"
            if (self.game_mode == MODE_PVP or self.human_color == HUMAN_COLOR_WHITE)
            else "Gambit AI"
        )
        black_name = (
            "Human"
            if (self.game_mode == MODE_PVP or self.human_color == HUMAN_COLOR_BLACK)
            else "Gambit AI"
        )
        pgn_text = build_pgn(
            self.san_history,
            self.game_status,
            self.white_turn,
            white_name=white_name,
            black_name=black_name,
            initial_fen=self.initial_fen,
        )
        if copy_clipboard:
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(pgn_text)
            except Exception:
                pass

        if save_dialog and not self.closing:
            path = filedialog.asksaveasfilename(
                parent=self.root,
                title="Export Game as PGN",
                defaultextension=".pgn",
                filetypes=[("PGN Files", "*.pgn"), ("All Files", "*.*")],
                initialfile="gambit_game.pgn",
            )
            if path:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(pgn_text + "\n")
                messagebox.showinfo("PGN Exported", f"Saved PGN to {path}\n(Also copied to clipboard.)")
            else:
                messagebox.showinfo("PGN Copied", "PGN copied to clipboard.")
        return pgn_text

    def prompt_load_pgn(self):
        if self.engine_busy or self.animating or self.review_busy:
            return
        self._in_modal = True
        self._stop_clock()
        pgn_result_box = {"value": None}
        t = self.theme
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Import PGN Game")
            dialog.resizable(False, False)
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog,
                text="Paste PGN or Open .pgn File",
                font=("Segoe UI", 13, "bold"),
                fg=t["text"],
                bg=t["sidebar"],
                padx=20
            ).pack(pady=(14, 6))

            text_box = tk.Text(
                dialog,
                width=60,
                height=10,
                font=("Consolas", 9),
                bg=t["list_bg"],
                fg=t["text"],
                insertbackground=t["text"],
                relief="flat",
                bd=6
            )
            text_box.pack(padx=20, pady=(0, 10))
            text_box.focus_set()

            def browse_file():
                path = filedialog.askopenfilename(
                    parent=dialog,
                    title="Select PGN File",
                    filetypes=[("PGN Files", "*.pgn"), ("All Files", "*.*")],
                )
                if path:
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read()
                    text_box.delete("1.0", tk.END)
                    text_box.insert("1.0", content)

            btn_row = tk.Frame(dialog, bg=t["sidebar"], padx=20)
            btn_row.pack(fill="x", pady=(0, 14))

            def on_load():
                raw = text_box.get("1.0", tk.END).strip()
                if raw:
                    pgn_result_box["value"] = raw
                    dialog.destroy()

            tk.Button(
                btn_row,
                text="📂 Open File...",
                font=("Segoe UI", 9, "bold"),
                bg=t["btn_bg"],
                fg=t["text"],
                relief="flat",
                bd=0,
                pady=6,
                padx=10,
                cursor="hand2",
                command=browse_file
            ).pack(side="left", padx=(0, 6))

            tk.Button(
                btn_row,
                text="Load PGN",
                font=("Segoe UI", 10, "bold"),
                bg=t["accent_blue"],
                fg="#FFFFFF",
                relief="flat",
                bd=0,
                pady=6,
                padx=14,
                cursor="hand2",
                command=on_load
            ).pack(side="left", expand=True, fill="x", padx=(0, 4))

            tk.Button(
                btn_row,
                text="Cancel",
                font=("Segoe UI", 10),
                bg=t["btn_bg"],
                fg=t["text"],
                relief="flat",
                bd=0,
                pady=6,
                padx=12,
                cursor="hand2",
                command=dialog.destroy
            ).pack(side="left", padx=(4, 0))

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            dialog.update_idletasks()
            x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_width()) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_height()) // 2
            dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False

        if pgn_result_box["value"]:
            self.load_pgn(pgn_result_box["value"])
        else:
            self._start_clock()

    def load_pgn(self, pgn_text):
        if self.engine_busy or self.animating or self.review_busy:
            return
        self._stop_clock()
        self.engine_busy = True
        self._update_controls()
        threading.Thread(
            target=self._process_load_pgn,
            args=(pgn_text,),
            daemon=True
        ).start()

    def _process_load_pgn(self, pgn_text):
        try:
            parsed = parse_pgn_text(pgn_text)
            start_fen = parsed["initial_fen"] or STANDARD_START_FEN
            san_tokens = parsed["san_tokens"]

            snapshots = []
            move_history = []
            san_history = []
            eval_history = []
            caps_w = []
            caps_b = []

            with self.engine_lock:
                self._ensure_engine_alive(replay_state=False)
                self.engine.stdin.write("NEW_GAME\n")
                self.engine.stdin.flush()
                resp = self.engine.stdout.readline().strip()
                if resp != "NEW_GAME_OK":
                    raise RuntimeError(f"Engine reset failed: {resp}")
                if start_fen != STANDARD_START_FEN:
                    if not set_fen(self.engine, start_fen):
                        raise ValueError(f"Invalid PGN FEN header:\n{start_fen}")
                    loaded_fen = get_fen(self.engine)
                else:
                    loaded_fen = STANDARD_START_FEN

                board, legal, status, turn = get_position(self.engine)
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)
                snapshots.append({
                    "board": [r[:] for r in board],
                    "status": status,
                    "white_turn": (turn == "WHITE"),
                    "last_move": None,
                    "engine_eval": engine_eval,
                    "ai_eval": ai_eval,
                    "legal_moves": list(legal),
                    "captured_by_white": [],
                    "captured_by_black": [],
                })
                eval_history.append(max(-8.0, min(8.0, ai_eval / 100.0)))

                for tok in san_tokens:
                    uci = san_to_uci_move(board, legal, tok)
                    if uci is None:
                        raise ValueError(f"Illegal or unrecognized SAN move in PGN: '{tok}'")
                    cap = get_captured_piece(board, uci)
                    move_resp = send_move_to_engine(self.engine, uci)
                    if move_resp != "MOVE_OK":
                        raise RuntimeError(f"Engine rejected PGN move {tok} ({uci}): {move_resp}")
                    next_board, next_legal, next_status, next_turn = get_position(self.engine)
                    next_engine_eval = get_engine_evaluation(self.engine)
                    if next_status == "CHECKMATE":
                        next_ai_eval = -100000 if next_turn == "WHITE" else 100000
                    elif next_status in GAME_OVER_STATUSES:
                        next_ai_eval = 0
                    else:
                        _, next_ai_eval, _ = analyze_position_with_engine(
                            self.engine, depth=2, time_limit_ms=60
                        )
                    san_fmt = format_san_move(board, legal, uci, next_status=next_status)
                    if cap is not None:
                        if cap.islower():
                            caps_w.append(cap)
                        else:
                            caps_b.append(cap)
                    move_history.append(uci)
                    san_history.append(san_fmt)
                    snapshots.append({
                        "board": [r[:] for r in next_board],
                        "status": next_status,
                        "white_turn": (next_turn == "WHITE"),
                        "last_move": uci,
                        "engine_eval": next_engine_eval,
                        "ai_eval": int(next_ai_eval),
                        "legal_moves": list(next_legal),
                        "captured_by_white": list(caps_w),
                        "captured_by_black": list(caps_b),
                    })
                    eval_history.append(max(-8.0, min(8.0, next_ai_eval / 100.0)))
                    board, legal, status, turn = next_board, next_legal, next_status, next_turn

            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._apply_loaded_pgn(
                        loaded_fen,
                        move_history,
                        san_history,
                        snapshots,
                        eval_history,
                        board,
                        legal,
                        status,
                        turn,
                    )
                )
        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): self._handle_move_error("PGN Import Error", err)
                )

    def _apply_loaded_pgn(
        self,
        loaded_fen,
        move_history,
        san_history,
        snapshots,
        eval_history,
        final_board,
        final_legal,
        final_status,
        final_turn,
    ):
        if self.closing:
            return
        self._cancel_animation()
        self.aivai_paused = False
        self.aivai_stop_index = None
        self._game_saved = True  # Imported PGN shouldn't re-create duplicate history entries
        self.game_mode = MODE_PVP
        self.board_flipped = False
        side_label = GAME_MODE_LABELS[self.game_mode]
        self.mode_label.config(text=f"Mode: {side_label}")
        self._refresh_mode_buttons()

        self.initial_fen = loaded_fen
        self.selected_square = None
        self.selected_moves = []
        self.premove = None
        self._premove_selected = None
        self.user_arrows.clear()
        self.highlighted_squares.clear()
        self.hint_move = None
        self.review_annotations = []
        self.review_summary = None
        self.review_best_move = None

        self.move_history = list(move_history)
        self.san_history = list(san_history)
        self.position_history = list(snapshots)
        self.eval_history = list(eval_history)
        self.legal_moves = list(final_legal)
        self.board = [r[:] for r in final_board]
        self.game_status = final_status
        self.white_turn = (final_turn == "WHITE")

        self.engine_busy = False
        self._reset_clocks(self.time_control_name)
        self.update_move_history()
        self._apply_view_index(len(self.position_history) - 1)

    def play_from_here(self, human_color=None):
        """Truncate history at current view_index and continue live PvAI from that board."""
        if (
            self.engine_busy
            or self.animating
            or self.review_busy
            or not self.position_history
            or not (0 <= self.view_index < len(self.position_history))
        ):
            return
        target_ply = self.view_index
        snap = self.position_history[target_ply]
        if snap["status"] in GAME_OVER_STATUSES and target_ply == len(self.position_history) - 1:
            return

        chosen_color = (
            human_color
            if human_color in (HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK)
            else (HUMAN_COLOR_WHITE if snap["white_turn"] else HUMAN_COLOR_BLACK)
        )
        self._stop_clock()
        self.engine_busy = True
        self._update_controls()
        threading.Thread(
            target=self._process_play_from_here,
            args=(target_ply, chosen_color),
            daemon=True
        ).start()

    def _process_play_from_here(self, target_ply, chosen_color):
        try:
            kept_moves = list(self.move_history[:target_ply])
            start_fen = self.initial_fen or STANDARD_START_FEN
            with self.engine_lock:
                self._ensure_engine_alive(replay_state=False)
                self.engine.stdin.write("NEW_GAME\n")
                self.engine.stdin.flush()
                resp = self.engine.stdout.readline().strip()
                if resp != "NEW_GAME_OK":
                    raise RuntimeError(f"Engine reset failed: {resp}")
                if start_fen != STANDARD_START_FEN:
                    set_fen(self.engine, start_fen)
                for mv in kept_moves:
                    mresp = send_move_to_engine(self.engine, mv)
                    if mresp != "MOVE_OK":
                        raise RuntimeError(f"Failed replaying {mv}: {mresp}")
                board, moves, status, turn = get_position(self.engine)
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)

            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._apply_play_from_here(
                        target_ply, chosen_color, board, moves, status, turn, engine_eval, ai_eval
                    )
                )
        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): self._handle_move_error("Play From Here Error", err)
                )

    def _apply_play_from_here(
        self, target_ply, chosen_color, board, moves, status, turn, engine_eval, ai_eval
    ):
        if self.closing:
            return
        self._cancel_animation()
        self._stop_autoplay()
        self._exit_variation_if_active()
        self._close_lan_session()
        self.aivai_paused = False
        self.aivai_stop_index = None
        self._game_saved = False
        self._game_generation += 1
        self.puzzle_feedback = ""
        self.hint_moves = []
        self.move_history = list(self.move_history[:target_ply])
        self.san_history = list(self.san_history[:target_ply])
        self.position_history = list(self.position_history[: target_ply + 1])
        self.eval_history = list(self.eval_history[: target_ply + 1])

        last_snap = self.position_history[-1]
        last_snap["status"] = status
        last_snap["engine_eval"] = engine_eval
        last_snap["ai_eval"] = ai_eval

        self.board = [r[:] for r in board]
        self.legal_moves = list(moves)
        self.game_status = status
        self.white_turn = (turn == "WHITE")
        self.last_move = last_snap.get("last_move")
        self.captured_by_white = list(last_snap.get("captured_by_white", []))
        self.captured_by_black = list(last_snap.get("captured_by_black", []))
        self.review_annotations = []
        self.review_summary = None
        self.review_best_move = None
        self.hint_move = None
        self.selected_square = None
        self.selected_moves = []
        self.user_arrows.clear()
        self.highlighted_squares.clear()
        self.premove = None
        self._premove_selected = None
        self.view_index = len(self.position_history) - 1

        self.engine_busy = False
        self._apply_game_config(MODE_PVAI, chosen_color, self.time_control_name)
        self._reset_clocks(self.time_control_name)
        self.update_move_history()
        self.update_evaluation_panel(self.board, engine_eval=engine_eval, ai_eval=ai_eval)
        self._update_opening_banner(self.view_index)
        self._draw_eval_graph()
        self._highlight_history_for_view(self.view_index)
        self._update_controls()
        self._start_clock()
        self.draw_board()
        if should_ai_move_for_turn(self.game_mode, self.game_status, turn, self.human_color):
            self.engine_busy = True
            self._update_controls()
            threading.Thread(
                target=self.process_ai_turn,
                args=([r[:] for r in board], list(moves), status, turn),
                daemon=True
            ).start()

    def _maybe_autosave_completed_game(self):
        if (
            self._game_saved
            or not self.games_path
            or self.game_status not in GAME_OVER_STATUSES
            or len(self.move_history) < 2
        ):
            return
        result = pgn_result(self.game_status, self.white_turn)
        outcome = compute_game_outcome(result, self.game_mode, self.human_color)
        opening = detect_opening_name(self.move_history, self.initial_fen)
        pgn_text = self.export_pgn(save_dialog=False, copy_clipboard=False)
        record = {
            "mode": self.game_mode,
            "human_color": self.human_color,
            "result": result,
            "outcome": outcome,
            "status": self.game_status,
            "opening": opening,
            "moves_count": len(self.move_history),
            "pgn": pgn_text,
        }
        if self.game_mode == MODE_PVAI and outcome in ("WIN", "DRAW", "LOSS"):
            score = 1.0 if outcome == "WIN" else (0.5 if outcome == "DRAW" else 0.0)
            bot_name = self.difficulty_var.get()
            bot_prof = get_bot_profile(bot_name)
            new_elo, delta = compute_elo_update(self.elo_rating, bot_prof["elo"], score)
            self.elo_rating = new_elo
            if new_elo > self.elo_peak:
                self.elo_peak = new_elo
            record["elo_after"] = new_elo
            record["elo_delta"] = delta
            record["opponent_bot"] = bot_name
            self._save_preferences()
            if hasattr(self, "opening_label"):
                sign = "+" if delta >= 0 else ""
                self.opening_label.config(
                    text=f"Elo: {new_elo} ({sign}{delta}) vs {bot_name}"
                )
        if save_completed_game_record(record, path=self.games_path):
            self._game_saved = True

    def prompt_load_fen(self):
        if self.engine_busy or self.animating:
            return
        self._in_modal = True
        self._stop_clock()
        fen_result = {"value": None}
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Load FEN Position")
            dialog.resizable(False, False)
            dialog.configure(bg=THEME["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog,
                text="Paste FEN Position",
                font=("Segoe UI", 13, "bold"),
                fg=THEME["text"],
                bg=THEME["sidebar"],
                padx=20
            ).pack(pady=(14, 6))

            entry = tk.Entry(
                dialog,
                width=62,
                font=("Consolas", 10),
                bg=THEME["list_bg"],
                fg=THEME["text"],
                insertbackground=THEME["text"],
                relief="flat",
                bd=6
            )
            entry.pack(padx=20, pady=(0, 10))
            entry.insert(0, self.initial_fen)
            entry.selection_range(0, tk.END)
            entry.focus_set()

            btn_row = tk.Frame(dialog, bg=THEME["sidebar"], padx=20)
            btn_row.pack(fill="x", pady=(0, 14))

            def on_ok():
                fen_result["value"] = entry.get().strip()
                dialog.destroy()

            tk.Button(
                btn_row,
                text="Load FEN",
                font=("Segoe UI", 10, "bold"),
                bg=THEME["accent_blue"],
                fg="#FFFFFF",
                relief="flat",
                bd=0,
                pady=6,
                padx=14,
                cursor="hand2",
                command=on_ok
            ).pack(side="left", expand=True, fill="x", padx=(0, 4))

            tk.Button(
                btn_row,
                text="Cancel",
                font=("Segoe UI", 10),
                bg=THEME["btn_bg"],
                fg=THEME["text"],
                relief="flat",
                bd=0,
                pady=6,
                padx=14,
                cursor="hand2",
                command=dialog.destroy
            ).pack(side="left", expand=True, fill="x", padx=(4, 0))

            dialog.bind("<Return>", lambda _e: on_ok())
            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            dialog.update_idletasks()
            x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_width()) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_height()) // 2
            dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False

        if fen_result["value"]:
            self.load_fen(fen_result["value"])
        else:
            self._start_clock()

    def load_fen(self, fen_str):
        if self.engine_busy:
            return
        self._stop_clock()
        self.engine_busy = True
        self._update_controls()
        threading.Thread(
            target=self._process_load_fen,
            args=(fen_str,),
            daemon=True
        ).start()

    def _process_load_fen(self, fen_str):
        try:
            with self.engine_lock:
                self._ensure_engine_alive(replay_state=False)
                ok = set_fen(self.engine, fen_str)
                if not ok:
                    raise ValueError(f"Invalid FEN string:\n{fen_str}")
                board, moves, status, turn = get_position(self.engine)
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)
                loaded_fen = get_fen(self.engine)

            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._apply_loaded_fen(
                        board, moves, status, turn, engine_eval, loaded_fen, ai_eval
                    )
                )
        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): self._handle_move_error("FEN Error", err)
                )

    def _apply_loaded_fen(self, board, moves, status, turn, engine_eval, loaded_fen, ai_eval=None):
        if self.closing:
            return
        self._cancel_animation()
        self._stop_autoplay()
        self._exit_variation_if_active()
        self._close_lan_session()
        self.aivai_paused = False
        self.aivai_stop_index = None
        self._game_saved = False
        self._game_generation += 1
        self.puzzle_feedback = ""
        self.hint_moves = []
        self.initial_fen = loaded_fen
        self.selected_square = None
        self.selected_moves = []
        self.premove = None
        self._premove_selected = None
        self.user_arrows.clear()
        self.highlighted_squares.clear()
        self.last_move = None
        self.hint_move = None
        self.move_history = []
        self.san_history = []
        self.captured_by_white = []
        self.captured_by_black = []
        self.position_history = []
        self.eval_history = []
        self.review_annotations = []
        self.review_summary = None
        self.review_best_move = None
        self.view_index = -1
        self._reset_clocks(self.time_control_name)
        self.update_move_history()
        self.update_position(board, moves, status, turn, engine_eval=engine_eval, ai_eval=ai_eval)
        self._start_clock()
        if should_ai_move_for_turn(self.game_mode, status, turn, self.human_color):
            self.engine_busy = True
            self._update_controls()
            self.draw_board()
            threading.Thread(
                target=self.process_ai_turn,
                args=([r[:] for r in board], list(moves), status, turn),
                daemon=True
            ).start()

    def flip_board(self):
        if self.closing:
            return
        if self.animating:
            self._cancel_animation()
        self.board_flipped = not self.board_flipped
        self._refresh_clocks()
        self._draw_board_eval_bar(self.current_eval_score)
        self.draw_board()

    def _refresh_mode_buttons(self):
        if self.closing:
            return
        t = self.theme
        self.pvai_mode_btn.config(
            bg=t["accent_blue"] if self.game_mode == MODE_PVAI else t["btn_bg"],
            fg="#FFFFFF" if self.game_mode == MODE_PVAI else t["muted"],
        )
        self.pvp_mode_btn.config(
            bg=t["accent_green"] if self.game_mode == MODE_PVP else t["btn_bg"],
            fg="#FFFFFF" if self.game_mode == MODE_PVP else t["muted"],
        )
        if hasattr(self, "aivai_mode_btn"):
            is_ai2 = (self.game_mode == MODE_AIVAI)
            self.aivai_mode_btn.config(
                bg="#7C3AED" if is_ai2 else t["btn_bg"],
                fg="#FFFFFF" if is_ai2 else t["muted"],
            )
        if hasattr(self, "puzzle_mode_btn"):
            is_pz = (self.game_mode == MODE_PUZZLE)
            self.puzzle_mode_btn.config(
                bg="#D97706" if is_pz else t["btn_bg"],
                fg="#FFFFFF" if is_pz else t["muted"],
            )

    def select_mode_from_sidebar(self, mode):
        if self.engine_busy or mode not in GAME_MODE_LABELS:
            return
        if mode == MODE_PUZZLE:
            if self.game_mode == MODE_PUZZLE and self.move_history:
                return
            self.start_puzzle()
            return
        if mode == self.game_mode:
            return
        if not self.move_history and self.game_mode != MODE_PUZZLE:
            self.set_game_mode(mode)
            return
        if self.game_mode == MODE_PUZZLE or messagebox.askyesno(
            "Switch Game Mode",
            f"Start a new game in {GAME_MODE_LABELS[mode]}?"
        ):
            self.new_game(mode=mode)

    def set_game_mode(self, mode):
        if mode not in GAME_MODE_LABELS:
            return
        self._exit_variation_if_active()
        self.aivai_paused = False
        self.aivai_stop_index = None
        self._apply_game_config(
            mode,
            self.human_color,
            self.time_control_name
        )
        self._maybe_start_ai_opening()

    def choose_game_mode(self, allow_cancel=True):
        self._in_modal = True
        self._stop_clock()
        chosen = {"result": None}

        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("New Game Setup")
            dialog.resizable(False, False)
            dialog.configure(bg=THEME["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog,
                text="♟ Game Setup",
                font=("Segoe UI", 15, "bold"),
                fg=THEME["text"],
                bg=THEME["sidebar"],
                padx=24
            ).pack(pady=(16, 4))

            tk.Label(
                dialog,
                text=(
                    "Choose mode, your side (for PvAI), and time control."
                ),
                font=("Segoe UI", 10),
                fg=THEME["muted"],
                bg=THEME["sidebar"],
                justify="center",
                padx=24
            ).pack(pady=(0, 10))

            options_frame = tk.Frame(dialog, bg=THEME["card"], padx=14, pady=10)
            options_frame.pack(fill="x", padx=24, pady=(0, 10))

            # Side selection for PvAI
            side_row = tk.Frame(options_frame, bg=THEME["card"])
            side_row.pack(fill="x", pady=(0, 8))
            tk.Label(
                side_row,
                text="Play As (PvAI):",
                font=("Segoe UI", 10, "bold"),
                fg=THEME["text"],
                bg=THEME["card"]
            ).pack(side="left")

            side_var = tk.StringVar(
                value="White" if self.human_color == HUMAN_COLOR_WHITE else "Black"
            )
            side_menu = tk.OptionMenu(side_row, side_var, "White", "Black", "Random")
            side_menu.config(
                font=("Segoe UI", 10),
                bg=THEME["btn_bg"],
                fg=THEME["text"],
                activebackground=THEME["btn_active"],
                activeforeground="#FFFFFF",
                highlightthickness=0,
                bd=0
            )
            side_menu["menu"].config(
                bg=THEME["card"],
                fg=THEME["text"],
                activebackground=THEME["accent_blue"],
                activeforeground="#FFFFFF"
            )
            side_menu.pack(side="right")

            # Time control selection
            clock_row = tk.Frame(options_frame, bg=THEME["card"])
            clock_row.pack(fill="x", pady=(0, 8))
            tk.Label(
                clock_row,
                text="Time Control:",
                font=("Segoe UI", 10, "bold"),
                fg=THEME["text"],
                bg=THEME["card"]
            ).pack(side="left")

            clock_var = tk.StringVar(value=self.time_control_name)
            clock_menu = tk.OptionMenu(clock_row, clock_var, *TIME_CONTROLS.keys())
            clock_menu.config(
                font=("Segoe UI", 10),
                bg=THEME["btn_bg"],
                fg=THEME["text"],
                activebackground=THEME["btn_active"],
                activeforeground="#FFFFFF",
                highlightthickness=0,
                bd=0
            )
            clock_menu["menu"].config(
                bg=THEME["card"],
                fg=THEME["text"],
                activebackground=THEME["accent_blue"],
                activeforeground="#FFFFFF"
            )
            clock_menu.pack(side="right")

            chess960_var = tk.BooleanVar(value=False)
            tk.Checkbutton(
                options_frame,
                text="Chess960 (Fischer Random Start)",
                variable=chess960_var,
                font=("Segoe UI", 9, "bold"),
                fg=THEME["accent_soft"],
                bg=THEME["card"],
                activebackground=THEME["card"],
                activeforeground=THEME["accent_soft"],
                selectcolor=THEME["list_bg"],
                highlightthickness=0,
                bd=0
            ).pack(anchor="w")

            btn_frame = tk.Frame(dialog, bg=THEME["sidebar"], padx=24, pady=8)
            btn_frame.pack(fill="x")

            def select(mode):
                side_choice = side_var.get()
                if side_choice == "Random":
                    resolved_color = random.choice(
                        (HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK)
                    )
                elif side_choice == "Black":
                    resolved_color = HUMAN_COLOR_BLACK
                else:
                    resolved_color = HUMAN_COLOR_WHITE
                chosen["result"] = (
                    mode,
                    resolved_color,
                    clock_var.get(),
                    bool(chess960_var.get()),
                )
                dialog.destroy()

            tk.Button(
                btn_frame,
                text="Player vs AI (PvAI)",
                font=("Segoe UI", 11, "bold"),
                bg=THEME["accent_blue"],
                fg="#FFFFFF",
                activebackground=THEME["accent_primary_hover"],
                activeforeground="#FFFFFF",
                relief="flat",
                bd=0,
                pady=8,
                cursor="hand2",
                command=lambda: select(MODE_PVAI)
            ).pack(fill="x", pady=4)

            tk.Button(
                btn_frame,
                text="Player vs Player (PvP)",
                font=("Segoe UI", 11, "bold"),
                bg=THEME["accent_green"],
                fg="#FFFFFF",
                activebackground="#047857",
                activeforeground="#FFFFFF",
                relief="flat",
                bd=0,
                pady=8,
                cursor="hand2",
                command=lambda: select(MODE_PVP)
            ).pack(fill="x", pady=4)

            tk.Button(
                btn_frame,
                text="🤖 AI vs AI (Watch Match)",
                font=("Segoe UI", 10, "bold"),
                bg=THEME["btn_bg"],
                fg=THEME["text"],
                activebackground=THEME["btn_active"],
                activeforeground="#FFFFFF",
                relief="flat",
                bd=0,
                pady=7,
                cursor="hand2",
                command=lambda: select(MODE_AIVAI)
            ).pack(fill="x", pady=4)

            extra_row = tk.Frame(btn_frame, bg=THEME["sidebar"])
            extra_row.pack(fill="x", pady=(4, 2))
            extra_action = {"fn": None}

            def trigger_extra(fn):
                extra_action["fn"] = fn
                dialog.destroy()

            tk.Button(
                extra_row,
                text="📶 Wi-Fi / LAN 1v1...",
                font=("Segoe UI", 9, "bold"),
                bg=THEME["btn_bg"],
                fg=THEME["accent_soft"],
                activebackground=THEME["btn_active"],
                relief="flat",
                bd=0,
                pady=6,
                cursor="hand2",
                command=lambda: trigger_extra(self.open_lan_dialog)
            ).pack(side="left", fill="x", expand=True, padx=(0, 4))

            tk.Button(
                extra_row,
                text="🎓 Drills & Coord Quiz...",
                font=("Segoe UI", 9, "bold"),
                bg=THEME["btn_bg"],
                fg=THEME["accent_soft"],
                activebackground=THEME["btn_active"],
                relief="flat",
                bd=0,
                pady=6,
                cursor="hand2",
                command=lambda: trigger_extra(self.open_drill_picker_dialog)
            ).pack(side="left", fill="x", expand=True, padx=(4, 0))

            if allow_cancel:
                tk.Button(
                    btn_frame,
                    text="Cancel",
                    font=("Segoe UI", 10),
                    bg=THEME["btn_bg"],
                    fg=THEME["text"],
                    activebackground=THEME["btn_active"],
                    activeforeground="#FFFFFF",
                    relief="flat",
                    bd=0,
                    pady=6,
                    cursor="hand2",
                    command=dialog.destroy
                ).pack(fill="x", pady=(8, 8))

            def on_close():
                if not allow_cancel and chosen["result"] is None:
                    chosen["result"] = (
                        self.game_mode,
                        self.human_color,
                        self.time_control_name,
                    )
                dialog.destroy()

            dialog.protocol("WM_DELETE_WINDOW", on_close)
            dialog.update_idletasks()
            x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_width()) // 2
            y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_height()) // 2
            dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
            dialog.lift()
            dialog.focus_force()

            self.root.wait_window(dialog)
        finally:
            self._in_modal = False

        if extra_action["fn"] is not None:
            self.root.after(10, extra_action["fn"])
            return None

        return chosen["result"]

    def get_ai_depth(self):
        return AI_DIFFICULTY_DEPTHS.get(self.difficulty_var.get(), 4)

    def get_ai_time_limit(self):
        return AI_DIFFICULTY_TIME_LIMITS.get(self.difficulty_var.get(), 1.5)

    def is_viewing_live(self):
        return (
            not self.position_history
            or self.view_index == len(self.position_history) - 1
        )

    def _update_controls(self):
        if self.closing:
            return
        state = "disabled" if self.engine_busy else "normal"
        self.new_game_button.config(state=state)
        self.pvai_mode_btn.config(state=state)
        self.pvp_mode_btn.config(state=state)
        if hasattr(self, "aivai_mode_btn"):
            self.aivai_mode_btn.config(state=state)
        if hasattr(self, "puzzle_mode_btn"):
            self.puzzle_mode_btn.config(state=state)
        self.time_menu.config(state=state)
        self.fen_button.config(state=state)
        self.pgn_button.config(state=state)
        self.library_button.config(state=state)
        ai_state = (
            "normal"
            if (not self.engine_busy and self.game_mode in (MODE_PVAI, MODE_AIVAI))
            else "disabled"
        )
        self.difficulty_menu.config(state=ai_state)
        self.side_menu.config(
            state="normal"
            if (not self.engine_busy and self.game_mode == MODE_PVAI)
            else "disabled"
        )

        if self.game_mode == MODE_AIVAI:
            aivai_active = (
                bool(self.board)
                and self.game_status not in GAME_OVER_STATUSES
            )
            if not self.aivai_paused:
                self.resign_button.config(
                    text="⏸ Stop AI",
                    bg="#D97706",
                    activebackground="#B45309",
                    fg="#FFFFFF",
                    disabledforeground="#FDE68A",
                    command=self.toggle_aivai_pause,
                    state="normal" if aivai_active else "disabled",
                )
                self.draw_button.config(
                    text="↩ Original",
                    bg=self.theme["btn_bg"],
                    fg=self.theme["text"],
                    command=self.return_to_aivai_stop,
                    state="disabled",
                )
            else:
                can_orig = (
                    not self.engine_busy
                    and (
                        self.variation_mode
                        or (self.aivai_stop_index is not None and self.view_index != self.aivai_stop_index)
                    )
                )
                self.resign_button.config(
                    text="▶ Resume AI",
                    bg=self.theme["accent_green"],
                    activebackground="#047857",
                    fg="#FFFFFF",
                    disabledforeground="#A7F3D0",
                    command=self.toggle_aivai_pause,
                    state="normal" if (aivai_active and not self.engine_busy) else "disabled",
                )
                self.draw_button.config(
                    text="↩ Original",
                    bg=self.theme["accent_badge_bg"] if can_orig else self.theme["btn_bg"],
                    fg=self.theme["accent_badge_fg"] if can_orig else self.theme["text"],
                    command=self.return_to_aivai_stop,
                    state="normal" if can_orig else "disabled",
                )
        else:
            can_resign = (
                not self.engine_busy
                and not self.animating
                and not self.variation_mode
                and bool(self.board)
                and self.is_viewing_live()
                and self.game_status not in GAME_OVER_STATUSES
                and self.game_mode in (MODE_PVAI, MODE_PVP, MODE_LAN)
            )
            self.resign_button.config(
                text="🏳 Resign",
                bg=self.theme["accent_red"],
                activebackground="#B91C1C",
                fg="#FFFFFF",
                disabledforeground="#FCA5A5",
                command=self.resign_game,
                state="normal" if can_resign else "disabled"
            )
            can_draw = can_resign and (self.game_mode in (MODE_PVP, MODE_LAN))
            can_rematch = (
                not self.engine_busy
                and not self.animating
                and self.game_mode == MODE_LAN
                and self.game_status in GAME_OVER_STATUSES
                and bool(self.lan_session and self.lan_session.connected)
            )
            if can_rematch:
                self.draw_button.config(
                    text="🔄 Rematch",
                    bg=self.theme["accent_badge_bg"],
                    fg=self.theme["accent_badge_fg"],
                    activebackground=self.theme["accent_blue"],
                    command=self.request_lan_rematch,
                    state="normal",
                )
            else:
                self.draw_button.config(
                    text="½ Draw",
                    bg=self.theme["btn_bg"],
                    fg=self.theme["text"],
                    activebackground=self.theme["btn_active"],
                    command=self.offer_draw,
                    state="normal" if can_draw else "disabled"
                )

        lan_live = self.game_mode == MODE_LAN and bool(self.lan_session and self.lan_session.connected)
        if lan_live:
            unread = getattr(self, "_lan_unread_chat", 0)
            chat_lbl = f"💬 Chat ({unread})" if unread > 0 else "💬 Chat"
            self.hint_button.config(
                text=chat_lbl,
                command=self.open_lan_chat_dialog,
                state="normal" if bool(self.board) else "disabled",
            )
        else:
            can_hint = (
                not self.engine_busy
                and not self.animating
                and bool(self.board)
                and (
                    self.is_viewing_live()
                    or self.variation_mode
                    or (self.game_mode == MODE_AIVAI and self.aivai_paused)
                )
                and self.game_status not in GAME_OVER_STATUSES
                and (self.game_mode != MODE_AIVAI or self.aivai_paused)
                and self.game_mode != MODE_LAN
            )
            self.hint_button.config(
                text="💡 Hint",
                command=self.request_hint,
                state="normal" if can_hint else "disabled"
            )

        if self.variation_mode:
            can_back = not self.engine_busy and self.variation_view_idx > 0
            can_forward = (
                not self.engine_busy
                and self.variation_view_idx < len(self.variation_snapshots) - 1
            )
            can_live = not self.engine_busy
        else:
            can_back = (
                not self.engine_busy
                and len(self.position_history) > 1
                and self.view_index > 0
            )
            can_forward = (
                not self.engine_busy
                and len(self.position_history) > 1
                and self.view_index < len(self.position_history) - 1
            )
            can_live = can_forward

        self.back_button.config(
            state="normal" if can_back else "disabled"
        )
        self.forward_button.config(
            state="normal" if can_forward else "disabled"
        )
        self.live_button.config(
            state="normal" if can_live else "disabled"
        )
        can_review = (
            not self.engine_busy
            and not self.review_busy
            and not self.variation_mode
            and len(self.move_history) > 0
            and self.game_mode != MODE_PUZZLE
        )
        self.review_game_button.config(
            text="🔍 Reviewing..." if self.review_busy else "🔍 Review",
            state="normal" if can_review else "disabled"
        )
        if hasattr(self, "autoplay_button"):
            can_auto = (
                not self.engine_busy
                and not self.review_busy
                and not self.variation_mode
                and len(self.position_history) > 1
            )
            self.autoplay_button.config(
                text="⏹ Pause" if self.autoplaying else "▶ Auto",
                state="normal" if can_auto else "disabled",
            )
        if hasattr(self, "whatif_button"):
            if lan_live:
                can_takeback = (
                    not self.engine_busy
                    and not self.animating
                    and self.is_viewing_live()
                    and self.game_status not in GAME_OVER_STATUSES
                    and len(self.move_history) > 0
                )
                self.whatif_button.config(
                    text="↩ Takeback",
                    bg=self.theme["btn_bg"],
                    fg=self.theme["text"],
                    command=self.request_lan_takeback,
                    state="normal" if can_takeback else "disabled",
                )
            else:
                can_whatif = (
                    not self.engine_busy
                    and not self.review_busy
                    and not self.animating
                    and len(self.position_history) > 0
                    and self.game_mode not in (MODE_PUZZLE, MODE_LAN)
                    and (self.variation_mode or self.position_history[max(0, self.view_index)]["status"] not in GAME_OVER_STATUSES)
                )
                self.whatif_button.config(
                    text="🌿 Exit What-If" if self.variation_mode else "🌿 What-If",
                    bg=self.theme["accent_badge_bg"] if self.variation_mode else self.theme["btn_bg"],
                    fg=self.theme["accent_badge_fg"] if self.variation_mode else self.theme["text"],
                    command=self.toggle_variation_mode,
                    state="normal" if can_whatif else "disabled",
                )
        if self.game_mode == MODE_PUZZLE:
            self.play_from_here_button.config(
                text="⏭ Next",
                command=self.next_puzzle,
                state="normal" if not self.engine_busy else "disabled",
            )
        else:
            can_play_here = (
                not self.engine_busy
                and not self.review_busy
                and not self.animating
                and not self.variation_mode
                and len(self.position_history) > 1
                and 0 <= self.view_index < len(self.position_history)
                and self.position_history[self.view_index]["status"] not in GAME_OVER_STATUSES
                and self.game_mode != MODE_LAN
                and (
                    (not self.is_viewing_live())
                    or self.game_mode == MODE_PVP
                )
            )
            self.play_from_here_button.config(
                text="▶ Play Here",
                command=self.play_from_here,
                state="normal" if can_play_here else "disabled"
            )

    def update_position(
        self,
        board,
        moves,
        status,
        turn,
        last_move=None,
        appended_move=None,
        appended_san=None,
        captured_piece=None,
        keep_busy=False,
        engine_eval=None,
        ai_eval=None,
        animate_from=None,
        animate_steps=8,
        animate_frame_ms=16
    ):
        if self.closing:
            return

        self._cancel_animation()
        self._stop_autoplay()
        self.hint_move = None
        self.hint_moves = []
        self.user_arrows.clear()
        self.highlighted_squares.clear()
        self.board = [row[:] for row in board]
        self.legal_moves = moves
        self.game_status = status
        self.white_turn = turn == "WHITE"
        if last_move is not None:
            self.last_move = last_move
        if appended_move is not None:
            self.move_history.append(appended_move)
            self.san_history.append(appended_san or appended_move)
            self.review_annotations = []
            self.review_summary = None
            self.review_best_move = None
            if captured_piece is not None:
                if captured_piece.islower():
                    self.captured_by_white.append(captured_piece)
                else:
                    self.captured_by_black.append(captured_piece)

        resolved_ai_cp = (
            int(ai_eval)
            if ai_eval is not None
            else int(round(evaluate_board(board)))
        )
        self.ai_eval_cp = resolved_ai_cp
        ai_pawns_eval = max(-8.0, min(8.0, resolved_ai_cp / 100.0))
        snapshot = {
            "board": [row[:] for row in board],
            "status": status,
            "white_turn": (turn == "WHITE"),
            "last_move": self.last_move,
            "engine_eval": self.engine_eval if engine_eval is None else engine_eval,
            "ai_eval": resolved_ai_cp,
            "legal_moves": list(moves),
            "captured_by_white": list(self.captured_by_white),
            "captured_by_black": list(self.captured_by_black),
        }
        if appended_move is not None or not self.position_history:
            self.position_history.append(snapshot)
            self.eval_history.append(ai_pawns_eval)
        else:
            self.position_history[-1] = snapshot
            if self.eval_history:
                self.eval_history[-1] = ai_pawns_eval
            else:
                self.eval_history.append(ai_pawns_eval)
        self.view_index = len(self.position_history) - 1

        if appended_move is not None:
            self.update_move_history()
            moved_white = (turn != "WHITE")
            self._apply_increment(moved_white)
            if self._clock_last_tick is not None:
                self._clock_last_tick = time.monotonic()

            if status in GAME_OVER_STATUSES:
                play_sound("gameover", self.sound_enabled)
            elif status == "CHECK":
                play_sound("check", self.sound_enabled)
            elif (appended_san or "").startswith("O-O"):
                play_sound("castle", self.sound_enabled)
            elif captured_piece is not None:
                play_sound("capture", self.sound_enabled)
            else:
                play_sound("move", self.sound_enabled)

        self.engine_busy = keep_busy

        if self.game_status in GAME_OVER_STATUSES:
            self.premove = None
            self._premove_selected = None
            self._stop_clock()
            self._maybe_autosave_completed_game()
            if (
                appended_move is not None
                and self.prompt_mode_on_start
                and self.game_mode != MODE_PUZZLE
                and not self.closing
            ):
                self.root.after(260, self.show_post_game_summary)

        if (
            self.game_mode == MODE_PVP
            and getattr(self, "auto_flip_pvp", True)
            and not self.variation_mode
            and self.game_status not in GAME_OVER_STATUSES
        ):
            self.board_flipped = not self.white_turn

        self.update_evaluation_panel(board, engine_eval=engine_eval, ai_eval=resolved_ai_cp)
        self._update_opening_banner(self.view_index)
        self._draw_eval_graph()
        self._refresh_clocks()
        self._update_controls()

        queued_premove = None
        if (
            not keep_busy
            and self.premove
            and self.game_status not in GAME_OVER_STATUSES
            and can_human_interact(self.game_mode, self.white_turn, self.human_color)
        ):
            for lm in self.legal_moves:
                if lm == self.premove or (lm[:4] == self.premove[:4] and (len(lm) == 4 or lm.endswith("q"))):
                    queued_premove = lm
                    break
            self.premove = None
            self._premove_selected = None

        if queued_premove is not None:
            self.draw_board()
            self.root.after(20, lambda pm=queued_premove: self.make_move(pm, animate=False))
            return

        if (
            animate_from is not None
            and len(animate_from) == 2
            and self.canvas.winfo_width() > 20
        ):
            from_sq, to_sq = animate_from
            to_r, to_c = notation_to_coords(to_sq)
            moving_piece = self.board[to_r][to_c]
            if moving_piece not in (".", " "):
                self._animate_move_step(
                    self.view_index,
                    self.board,
                    moving_piece,
                    from_sq,
                    to_sq,
                    total_steps=animate_steps,
                    frame_ms=animate_frame_ms,
                )
                return

        self.draw_board()

    # ---------------- MOVE SELECTION & DRAG-DROP ----------------

    def _square_center(self, row, col, width, height):
        disp_row, disp_col = board_to_display_coords(row, col, self.board_flipped)
        if getattr(self, "board_3d_mode", False):
            _, _, _, _, cx, cy, sq_s = get_square_quad_3d(disp_row, disp_col, width, height)
            return cx, cy, sq_s
        _, square_size, offset_x, offset_y = get_board_geometry(width, height)
        return (
            offset_x + (disp_col + 0.5) * square_size,
            offset_y + (disp_row + 0.5) * square_size,
            square_size,
        )

    def _event_to_board_square(self, event):
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if getattr(self, "board_3d_mode", False):
            res = unproject_3d_point(event.x, event.y, width, height)
            if res is None:
                return None
            disp_row, disp_col = res
        else:
            _, square_size, offset_x, offset_y = get_board_geometry(width, height)
            if square_size <= 0:
                return None

            disp_col = int((event.x - offset_x) / square_size)
            disp_row = int((event.y - offset_y) / square_size)

            if disp_row < 0 or disp_row >= 8 or disp_col < 0 or disp_col >= 8:
                return None

        row, col = display_to_board_coords(disp_row, disp_col, self.board_flipped)
        return row, col, self.square_to_notation(row, col)

    def _can_interact_now(self):
        if self.engine_busy:
            return False
        if self.animating:
            self._cancel_animation()
        if self.variation_mode:
            return (
                self.game_status not in GAME_OVER_STATUSES
                and bool(self.board)
            )
        if self.game_mode == MODE_AIVAI and self.aivai_paused:
            return (
                self.game_status not in GAME_OVER_STATUSES
                and bool(self.board)
            )
        return (
            self.is_viewing_live()
            and self.game_status not in GAME_OVER_STATUSES
            and can_human_interact(self.game_mode, self.white_turn, self.human_color)
            and bool(self.board)
        )

    def _resolve_target_moves(self, candidate_moves, target_square):
        exact = [m for m in candidate_moves if m[2:4] == target_square]
        if exact:
            return exact
        # Convenience for Chess960 castling: allow clicking g1/c1/g8/c8 as well as rook square
        if len(candidate_moves) > 0 and target_square in ("g1", "c1", "g8", "c8"):
            from_sq = candidate_moves[0][:2]
            fr, fc = notation_to_coords(from_sq)
            if self.board and self.board[fr][fc] in ("K", "k"):
                expect_rank = "1" if self.board[fr][fc] == "K" else "8"
                if target_square[1] == expect_rank:
                    want_ks = (target_square[0] == "g")
                    for m in candidate_moves:
                        tr, tc = notation_to_coords(m[2:4])
                        rook_ch = "R" if expect_rank == "1" else "r"
                        if tr == fr and self.board[tr][tc] == rook_ch:
                            if (tc > fc) == want_ks:
                                return [m]
        return []

    def _handle_square_click(self, clicked_square, row, col):
        if self.selected_square is None:
            piece = self.board[row][col]
            if not is_own_piece(piece, self.white_turn):
                return

            moves = [
                move for move in self.legal_moves
                if move[:2] == clicked_square
            ]
            if not moves:
                return

            self.selected_square = clicked_square
            self.selected_moves = moves
            self.draw_board()
            return

        same_destination = self._resolve_target_moves(self.selected_moves, clicked_square)

        if same_destination:
            move_found = same_destination[0]
            if any(len(move) >= 5 for move in same_destination):
                move_found = self.choose_promotion(same_destination)
                if move_found is None:
                    return

            self.selected_square = None
            self.selected_moves = []
            self.make_move(move_found, animate=True)
            return

        piece = self.board[row][col]
        if is_own_piece(piece, self.white_turn):
            moves = [
                move for move in self.legal_moves
                if move[:2] == clicked_square
            ]
            if moves:
                self.selected_square = clicked_square
                self.selected_moves = moves
            else:
                self.selected_square = None
                self.selected_moves = []
        else:
            self.selected_square = None
            self.selected_moves = []

        self.draw_board()

    def on_click(self, event):
        if not self._can_interact_now():
            return
        coords = self._event_to_board_square(event)
        if coords is None:
            return
        row, col, clicked_square = coords
        self._handle_square_click(clicked_square, row, col)

    def _can_premove_now(self):
        return (
            self.game_mode == MODE_PVAI
            and self.engine_busy
            and self.is_viewing_live()
            and self.game_status not in GAME_OVER_STATUSES
            and bool(self.board)
        )

    def _handle_premove_click(self, clicked_square, row, col):
        human_is_white = (self.human_color == HUMAN_COLOR_WHITE)
        piece = self.board[row][col]
        if self._premove_selected is None:
            if is_own_piece(piece, human_is_white):
                self._premove_selected = clicked_square
                self.premove = None
                self.draw_board()
            elif self.premove is not None:
                self.premove = None
                self.draw_board()
            return

        if clicked_square == self._premove_selected:
            self._premove_selected = None
            self.draw_board()
            return

        if is_own_piece(piece, human_is_white):
            self._premove_selected = clicked_square
            self.draw_board()
            return

        from_sq = self._premove_selected
        self._premove_selected = None
        fr, fc = notation_to_coords(from_sq)
        moving_piece = self.board[fr][fc]
        suffix = ""
        if moving_piece.lower() == "p" and row in (0, 7):
            suffix = "q"
        self.premove = from_sq + clicked_square + suffix
        self.draw_board()

    def on_right_down(self, event):
        coords = self._event_to_board_square(event)
        if coords is None:
            self._right_drag_start = None
            return
        self._right_drag_start = coords[2]

    def on_right_up(self, event):
        start_sq = self._right_drag_start
        self._right_drag_start = None
        if self.premove is not None or self._premove_selected is not None:
            self.premove = None
            self._premove_selected = None
            self.draw_board()
            return
        if not start_sq:
            return
        coords = self._event_to_board_square(event)
        if coords is None:
            return
        end_sq = coords[2]
        if end_sq == start_sq:
            if start_sq in self.highlighted_squares:
                self.highlighted_squares.remove(start_sq)
            else:
                self.highlighted_squares.add(start_sq)
        else:
            arrow = (start_sq, end_sq)
            if arrow in self.user_arrows:
                self.user_arrows.remove(arrow)
            else:
                self.user_arrows.append(arrow)
        self.draw_board()

    def on_mouse_down(self, event):
        self._drag_state = None
        self.user_arrows.clear()
        self.highlighted_squares.clear()

        coords = self._event_to_board_square(event)
        if coords is None:
            self.draw_board()
            return
        row, col, clicked_square = coords

        if self._can_premove_now():
            self._handle_premove_click(clicked_square, row, col)
            return

        if not self._can_interact_now():
            self.draw_board()
            return
        piece = self.board[row][col]

        if is_own_piece(piece, self.white_turn):
            moves = [
                move for move in self.legal_moves
                if move[:2] == clicked_square
            ]
            self._drag_state = {
                "from_sq": clicked_square,
                "piece": piece,
                "moves": moves,
                "start_x": event.x,
                "start_y": event.y,
                "dragging": False,
            }
            if moves:
                self.selected_square = clicked_square
                self.selected_moves = moves
            else:
                self.selected_square = None
                self.selected_moves = []
            self.draw_board()
            return

        self._handle_square_click(clicked_square, row, col)

    def on_mouse_drag(self, event):
        state = self._drag_state
        if not state or not state["moves"] or self.engine_busy or self.animating:
            return

        if not state["dragging"]:
            if abs(event.x - state["start_x"]) + abs(event.y - state["start_y"]) < 6:
                return
            state["dragging"] = True

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if getattr(self, "board_3d_mode", False):
            from_r, from_c = notation_to_coords(state["from_sq"])
            _, _, square_size = self._square_center(from_r, from_c, width, height)
        else:
            _, square_size, _, _ = get_board_geometry(width, height)
        self.draw_board(hidden_square=state["from_sq"])
        self.draw_piece(state["piece"], event.x, event.y, square_size)

    def on_mouse_up(self, event):
        state = self._drag_state
        self._drag_state = None
        if not state or not state["dragging"]:
            return

        coords = self._event_to_board_square(event)
        if coords is None:
            self.draw_board()
            return

        _, _, target_square = coords
        same_destination = self._resolve_target_moves(state["moves"], target_square)
        if not same_destination:
            if target_square != state["from_sq"]:
                self.selected_square = None
                self.selected_moves = []
            self.draw_board()
            return

        move_found = same_destination[0]
        if any(len(move) >= 5 for move in same_destination):
            self.draw_board()
            move_found = self.choose_promotion(same_destination)
            if move_found is None:
                return

        self.selected_square = None
        self.selected_moves = []
        self.make_move(move_found, animate=False)

    # ---------------- PROMOTION ----------------

    def choose_promotion(self, moves):
        promotion_moves = get_promotion_map(moves)

        if not promotion_moves:
            return moves[0] if moves else None

        dialog = tk.Toplevel(self.root)
        dialog.title("Pawn Promotion")
        dialog.resizable(False, False)
        dialog.configure(bg=THEME["sidebar"])
        dialog.transient(self.root)
        dialog.grab_set()

        selected_move = {"value": None}

        tk.Label(
            dialog,
            text="Choose promotion piece:",
            font=("Segoe UI", 12, "bold"),
            fg=THEME["text"],
            bg=THEME["sidebar"],
            padx=18
        ).pack(pady=(14, 6))

        button_frame = tk.Frame(dialog, bg=THEME["sidebar"], padx=14, pady=12)
        button_frame.pack()

        if self.white_turn:
            labels = [
                ("q", "♕ Queen"),
                ("r", "♖ Rook"),
                ("b", "♗ Bishop"),
                ("n", "♘ Knight"),
            ]
        else:
            labels = [
                ("q", "♛ Queen"),
                ("r", "♜ Rook"),
                ("b", "♝ Bishop"),
                ("n", "♞ Knight"),
            ]

        def select_piece(key):
            selected_move["value"] = promotion_moves.get(key)
            dialog.destroy()

        for key, label in labels:
            if key in promotion_moves:
                tk.Button(
                    button_frame,
                    text=label,
                    font=("Segoe UI Symbol", 12),
                    bg=THEME["btn_bg"],
                    fg=THEME["text"],
                    activebackground=THEME["accent_blue"],
                    activeforeground="#FFFFFF",
                    relief="flat",
                    bd=0,
                    width=10,
                    pady=6,
                    cursor="hand2",
                    command=lambda k=key: select_piece(k)
                ).pack(side="left", padx=4)

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_width()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_height()) // 2
        dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
        dialog.lift()
        dialog.focus_force()

        self.root.wait_window(dialog)
        return selected_move["value"]

    # ---------------- HUMAN MOVE ----------------

    def make_move(self, move, animate=True):

        if self.engine_busy:
            return
        if self.animating:
            self._cancel_animation()

        if self.variation_mode and self.game_mode not in (MODE_PUZZLE, MODE_LAN):
            if self.game_status not in GAME_OVER_STATUSES:
                self.play_variation_move(move)
            return

        if self.game_mode == MODE_AIVAI and self.aivai_paused:
            anchor = (
                self.view_index
                if (0 <= self.view_index < len(self.position_history))
                else (self.aivai_stop_index or 0)
            )
            if self._begin_variation_at(anchor):
                self.play_variation_move(move)
            return

        if (
            not self.is_viewing_live()
            or self.game_status in GAME_OVER_STATUSES
        ):
            return

        board_before = [row[:] for row in self.board]
        moves_before = list(self.legal_moves)
        self.engine_busy = True
        self.hint_move = None
        self.hint_moves = []
        self._stop_autoplay()
        self._update_controls()
        self.draw_board()

        gen = self._game_generation
        threading.Thread(
            target=self.process_human_move,
            args=(move, board_before, moves_before, animate, gen),
            daemon=True
        ).start()

    def process_human_move(self, move, board_before=None, moves_before=None, animate=True, gen=None):

        try:
            if board_before is None:
                board_before = [row[:] for row in self.board]
            if moves_before is None:
                moves_before = list(self.legal_moves)

            captured_piece = get_captured_piece(board_before, move)

            with self.engine_lock:
                self._ensure_engine_alive(replay_state=True)
                try:
                    response = send_move_to_engine(
                        self.engine, move
                    )
                except OSError:
                    # Recover once if underlying engine pipe closed unexpectedly
                    self._close_engine_pipes(self.engine)
                    self.engine = None
                    self._ensure_engine_alive(replay_state=True)
                    response = send_move_to_engine(
                        self.engine, move
                    )

                if response != "MOVE_OK":
                    raise RuntimeError(
                        f"Human move rejected: {response}"
                    )

                board, moves, status, turn = get_position(
                    self.engine
                )
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)

            if gen is not None and gen != self._game_generation:
                return

            san_text = format_san_move(
                board_before,
                moves_before,
                move,
                next_status=status
            )

            if self.game_mode == MODE_PUZZLE:
                self.root.after(
                    0,
                    lambda: self._handle_puzzle_move_result(
                        move,
                        board,
                        moves,
                        status,
                        turn,
                        san_text,
                        captured_piece,
                        engine_eval,
                        ai_eval,
                        animate,
                    ),
                )
                return

            should_ai_move = should_ai_move_for_turn(
                self.game_mode, status, turn, self.human_color
            )
            anim_pair = (move[:2], move[2:4]) if (animate and len(move) >= 4) else None

            if self.game_mode == MODE_LAN and self.lan_session and self.lan_session.connected:
                move_payload = {"uci": move}
                if self.white_clock is not None and self.black_clock is not None:
                    move_payload["w_clock"] = round(self.white_clock, 2)
                    move_payload["b_clock"] = round(self.black_clock, 2)
                self.lan_session.send("MOVE", **move_payload)

            if not self.closing:
                self.root.after(
                    0,
                    lambda: self.update_position(
                        board,
                        moves,
                        status,
                        turn,
                        last_move=move,
                        appended_move=move,
                        appended_san=san_text,
                        captured_piece=captured_piece,
                        keep_busy=should_ai_move,
                        engine_eval=engine_eval,
                        ai_eval=ai_eval,
                        animate_from=anim_pair
                    )
                )

            if should_ai_move and not self.closing:
                self.process_ai_turn(board, moves, status, turn, gen=gen)

        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): self._handle_move_error("Move Error", err)
                )

    def _handle_move_error(self, title, err):
        if not self.closing:
            messagebox.showerror(title, err)
            self.engine_busy = False
            self._update_controls()
            self.draw_board()

    # ---------------- AI MOVE ----------------

    def process_ai_turn(self, board, moves, status, turn, gen=None):

        try:
            active_gen = self._game_generation if gen is None else gen
            while (
                not self.closing
                and active_gen == self._game_generation
                and self.game_mode in (MODE_PVAI, MODE_AIVAI)
                and (self.game_mode != MODE_AIVAI or not self.aivai_paused)
                and status not in GAME_OVER_STATUSES
            ):
                board_before = [row[:] for row in board]
                moves_before = list(moves)
                depth = self.get_ai_depth()
                time_limit = self.get_ai_time_limit()
                time_limit_ms = max(100, int(time_limit * 1000))
                t_start = time.monotonic()

                with self.engine_lock:
                    if active_gen != self._game_generation or self.closing:
                        return
                    self._ensure_engine_alive(replay_state=True)
                    ai_move = None
                    use_ext = (
                        getattr(self, "use_external_uci", False)
                        and bool(getattr(self, "external_uci_path", ""))
                        and (self.game_mode != MODE_AIVAI or turn == "BLACK")
                    )
                    if use_ext:
                        try:
                            ext = self._get_or_start_external_uci()
                            ext_mv, _, _ = ext.search(
                                fen=self.initial_fen,
                                moves=list(self.move_history),
                                depth=depth,
                                movetime_ms=time_limit_ms,
                                white_to_move=(turn == "WHITE"),
                            )
                            if ext_mv in moves_before:
                                ai_move = ext_mv
                        except Exception:
                            ai_move = None

                    if ai_move is None:
                        if self.game_mode == MODE_PVAI:
                            bot_prof = get_bot_profile(self.difficulty_var.get())
                            ai_move, _, _ = choose_personality_cpp_move(
                                self.engine,
                                board_before,
                                bot_prof,
                            )
                        else:
                            ai_move, _, _ = get_cpp_best_move(
                                self.engine,
                                depth=depth,
                                time_limit_ms=time_limit_ms
                            )

                    if ai_move is None and moves_before:
                        ai_move = self.ai.find_best_move(
                            board_before,
                            moves_before,
                            turn,
                            depth=depth,
                            time_limit=time_limit
                        )

                    if ai_move is None:
                        if not self.closing:
                            self.root.after(
                                0,
                                lambda: (setattr(self, "engine_busy", False), self._update_controls())
                            )
                        return

                    captured_piece = get_captured_piece(board_before, ai_move)
                    response = send_move_to_engine(
                        self.engine, ai_move
                    )

                    if response != "MOVE_OK":
                        raise RuntimeError(
                            f"AI move rejected: {response}"
                        )

                    board, moves, status, turn = get_position(
                        self.engine
                    )
                    engine_eval = get_engine_evaluation(self.engine)
                    ai_eval = self._compute_live_ai_eval(status, turn)

                if active_gen != self._game_generation or self.closing:
                    return

                elapsed = time.monotonic() - t_start
                if elapsed < 0.22 and not self.closing:
                    time.sleep(0.22 - elapsed)

                san_text = format_san_move(
                    board_before,
                    moves_before,
                    ai_move,
                    next_status=status
                )
                anim_pair = (ai_move[:2], ai_move[2:4]) if len(ai_move) >= 4 else None
                loop_next = (
                    self.game_mode == MODE_AIVAI
                    and not self.aivai_paused
                    and status not in GAME_OVER_STATUSES
                )

                if not self.closing and active_gen == self._game_generation:
                    self.root.after(
                        0,
                        lambda b=board, m=moves, s=status, tu=turn, am=ai_move, sn=san_text, cp=captured_piece, kb=loop_next, ev=engine_eval, av=ai_eval, ap=anim_pair: self.update_position(
                            b,
                            m,
                            s,
                            tu,
                            last_move=am,
                            appended_move=am,
                            appended_san=sn,
                            captured_piece=cp,
                            keep_busy=kb,
                            engine_eval=ev,
                            ai_eval=av,
                            animate_from=ap,
                            animate_steps=20,
                            animate_frame_ms=25
                        )
                    )

                if not loop_next:
                    return
                time.sleep(0.62)

            if not self.closing and active_gen == self._game_generation:
                self.root.after(
                    0,
                    lambda: self.update_position(board, moves, status, turn)
                )

        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): self._handle_move_error("AI Error", err)
                )

    # ---------------- RESIGN, REPLAY & NEW GAME ----------------

    def resign_game(self, confirm=True):
        if (
            self.engine_busy
            or self.animating
            or self.variation_mode
            or not self.board
            or not self.is_viewing_live()
            or self.game_status in GAME_OVER_STATUSES
            or self.game_mode not in (MODE_PVAI, MODE_PVP, MODE_LAN)
        ):
            return

        if self.game_mode == MODE_LAN:
            resigning_side = "White" if self.human_color == HUMAN_COLOR_WHITE else "Black"
        else:
            resigning_side = "White" if self.white_turn else "Black"
        if confirm:
            ok = messagebox.askyesno(
                "Resign Game",
                f"{resigning_side} will resign and forfeit the game.\n\nAre you sure?"
            )
            if not ok:
                return

        self._stop_clock()
        self.selected_square = None
        self.selected_moves = []
        self.hint_move = None
        if self.game_mode == MODE_LAN:
            self.game_status = (
                "RESIGNED_WHITE" if self.human_color == HUMAN_COLOR_WHITE else "RESIGNED_BLACK"
            )
            if self.lan_session and self.lan_session.connected:
                self.lan_session.send("RESIGN", side=self.human_color)
        else:
            self.game_status = (
                "RESIGNED_WHITE" if self.white_turn else "RESIGNED_BLACK"
            )
        if self.position_history:
            self.position_history[-1]["status"] = self.game_status
        self._maybe_autosave_completed_game()
        play_sound("gameover", self.sound_enabled)
        self._refresh_clocks()
        self._update_controls()
        self.draw_board()

    def offer_draw(self, confirm=True):
        if (
            self.engine_busy
            or self.animating
            or self.variation_mode
            or not self.board
            or not self.is_viewing_live()
            or self.game_status in GAME_OVER_STATUSES
            or self.game_mode not in (MODE_PVP, MODE_LAN)
        ):
            return

        if self.game_mode == MODE_LAN:
            if confirm and not messagebox.askyesno("Offer Draw", "Send a draw offer to your LAN opponent?"):
                return
            if self.lan_session and self.lan_session.connected:
                self.lan_session.send("DRAW_OFFER", side=self.human_color)
            return

        if confirm:
            side = "White" if self.white_turn else "Black"
            opponent = "Black" if self.white_turn else "White"
            ok = messagebox.askyesno(
                "Offer Draw",
                f"{side} offers a draw.\nDoes {opponent} accept the draw?"
            )
            if not ok:
                return

        self._stop_clock()
        self.selected_square = None
        self.selected_moves = []
        self.hint_move = None
        self.game_status = "DRAW_AGREED"
        if self.position_history:
            self.position_history[-1]["status"] = self.game_status
        self._maybe_autosave_completed_game()
        play_sound("gameover", self.sound_enabled)
        self._refresh_clocks()
        self._update_controls()
        self.draw_board()
        if self.prompt_mode_on_start and not self.closing:
            self.root.after(240, self.show_post_game_summary)

    def _active_training_deck(self):
        return get_training_deck(getattr(self, "training_category", "Tactics"))

    def _update_opening_banner(self, upto_ply=None):
        if not hasattr(self, "opening_label"):
            return
        if self.variation_mode:
            var_line = " ".join(self.variation_san) if self.variation_san else "Click any piece to explore"
            self.opening_label.config(text=f"What-If ({len(self.variation_moves)}): {var_line}")
            return
        if self.game_mode == MODE_PUZZLE:
            deck = self._active_training_deck()
            pz = deck[self.puzzle_index % len(deck)]
            status_msg = self.puzzle_feedback or f"Find best move ({pz['theme']})"
            cat_tag = getattr(self, "training_category", "Tactics")
            if cat_tag in ("Puzzle Rush", "Survival") and getattr(self, "_rush_active", False):
                strikes = int(getattr(self, "_rush_strikes", 0))
                lives = ("❤️" * max(0, 3 - strikes)) + ("🖤" * min(3, strikes))
                score = int(getattr(self, "_rush_score", 0))
                if cat_tag == "Puzzle Rush":
                    rem = max(0, int(round(self._rush_end_time - time.time())))
                    mins, secs = divmod(rem, 60)
                    hud = f"🔥 Rush {score} | ⏱ {mins}:{secs:02d} | {lives}"
                else:
                    hud = f"❤️ Survival {score} | {lives}"
                self.opening_label.config(text=f"{hud} · {status_msg}")
            else:
                self.opening_label.config(
                    text=f"{cat_tag} #{self.puzzle_index % len(deck) + 1}/{len(deck)}: {status_msg} · 🔥{self.puzzle_streak}"
                )
            return
        if self.hint_moves:
            parts = []
            for rank, (mv, cp) in enumerate(self.hint_moves[:3], start=1):
                if abs(cp) >= 90000:
                    m_in = max(1, (100000 - abs(cp) + 1) // 2)
                    score_txt = f"+M{m_in}" if cp > 0 else f"-M{m_in}"
                else:
                    score_txt = f"{cp / 100.0:+.1f}"
                parts.append(f"#{rank} {mv} ({score_txt})")
            self.opening_label.config(text="Hints: " + "  ".join(parts))
            return
        ply = self.view_index if upto_ply is None else upto_ply
        if ply < 0:
            ply = len(self.move_history)
        self.opening_name = detect_opening_name(
            self.move_history[:max(0, ply)],
            self.initial_fen
        )
        if self.review_summary is not None:
            self.opening_label.config(
                text=(
                    f"{self.opening_name} · "
                    f"W {self.review_summary['white_acc']:.1f}% | "
                    f"B {self.review_summary['black_acc']:.1f}%"
                )
            )
        else:
            self.opening_label.config(text=f"Opening: {self.opening_name}")

    # ---------------- PUZZLES, DRILLS, AUTO-PLAY & VARIATIONS ----------------

    def _stop_rush_timer(self):
        if getattr(self, "_rush_after_id", None) is not None:
            try:
                self.root.after_cancel(self._rush_after_id)
            except Exception:
                pass
            self._rush_after_id = None

    def _start_rush_session(self, category):
        self._stop_rush_timer()
        self._rush_active = True
        self._rush_score = 0
        self._rush_strikes = 0
        self._rush_end_time = time.time() + 180.0 if category == "Puzzle Rush" else 0.0
        if category == "Puzzle Rush":
            self._rush_after_id = self.root.after(1000, self._tick_rush_timer)

    def _tick_rush_timer(self):
        self._rush_after_id = None
        if (
            self.closing
            or not getattr(self, "_rush_active", False)
            or self.game_mode != MODE_PUZZLE
            or getattr(self, "training_category", "") != "Puzzle Rush"
        ):
            return
        rem = self._rush_end_time - time.time()
        if rem <= 0:
            self._finish_rush_session("Time's Up!")
            return
        self._update_opening_banner()
        self._rush_after_id = self.root.after(1000, self._tick_rush_timer)

    def _finish_rush_session(self, reason):
        self._stop_rush_timer()
        self._rush_active = False
        cat_tag = getattr(self, "training_category", "Puzzle Rush")
        score = int(getattr(self, "_rush_score", 0))
        if cat_tag == "Puzzle Rush":
            if score > self.puzzle_rush_best:
                self.puzzle_rush_best = score
            best_val = self.puzzle_rush_best
        else:
            if score > self.puzzle_survival_best:
                self.puzzle_survival_best = score
            best_val = self.puzzle_survival_best
        self._save_preferences()
        self.puzzle_feedback = f"🏁 {cat_tag} Over ({reason}) — Score: {score} (Best: {best_val})"
        self._update_opening_banner()
        play_sound("gameover", self.sound_enabled)
        if not self.closing:
            messagebox.showinfo(
                f"{cat_tag} Finished",
                f"{reason}\n\nSolved: {score}\nPersonal Best: {best_val}",
                parent=self.root,
            )

    def start_puzzle(self, index=None, category=None):
        if self.engine_busy or self.closing:
            return
        if category is not None:
            self.training_category = category
        cat_tag = getattr(self, "training_category", "Tactics")
        if cat_tag in ("Puzzle Rush", "Survival"):
            if category is not None or (index is None and not getattr(self, "_rush_active", False)):
                self._start_rush_session(cat_tag)
        else:
            self._stop_rush_timer()
            self._rush_active = False
        deck = self._active_training_deck()
        if not deck:
            return
        if index is not None:
            self.puzzle_index = int(index) % len(deck)
        elif category is not None and cat_tag in ("Puzzle Rush", "Survival"):
            self.puzzle_index = 0
        else:
            self.puzzle_index = self.puzzle_index % len(deck)
        self._stop_clock()
        self._stop_autoplay()
        self._exit_variation_if_active()
        self._game_generation += 1
        self.engine_busy = True
        self._update_controls()
        pz = dict(deck[self.puzzle_index])
        threading.Thread(
            target=self._load_puzzle_worker,
            args=(pz,),
            daemon=True,
        ).start()

    def next_puzzle(self):
        deck = self._active_training_deck()
        self.puzzle_index = (self.puzzle_index + 1) % max(1, len(deck))
        self.start_puzzle(self.puzzle_index)

    def _load_puzzle_worker(self, pz):
        try:
            with self.engine_lock:
                self._ensure_engine_alive(replay_state=False)
                if not set_fen(self.engine, pz["fen"]):
                    raise ValueError(f"Invalid puzzle FEN: {pz['fen']}")
                board, moves, status, turn = get_position(self.engine)
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)
                loaded_fen = get_fen(self.engine)
            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._apply_puzzle_loaded(
                        pz, board, moves, status, turn, engine_eval, ai_eval, loaded_fen
                    ),
                )
        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): self._handle_move_error("Puzzle Load Error", err),
                )

    def _apply_puzzle_loaded(self, pz, board, moves, status, turn, engine_eval, ai_eval, loaded_fen):
        if self.closing:
            return
        self._cancel_animation()
        self._exit_variation_if_active()
        self.aivai_paused = False
        self.aivai_stop_index = None
        self._game_saved = True
        self.game_mode = MODE_PUZZLE
        self.human_color = HUMAN_COLOR_WHITE if turn == "WHITE" else HUMAN_COLOR_BLACK
        self.board_flipped = (self.human_color == HUMAN_COLOR_BLACK)
        self.puzzle_step = 0
        self.puzzle_feedback = f"Solve: {pz['title']} ({pz['difficulty']})"

        self.initial_fen = loaded_fen
        self.selected_square = None
        self.selected_moves = []
        self.premove = None
        self._premove_selected = None
        self.user_arrows.clear()
        self.highlighted_squares.clear()
        self.last_move = None
        self.hint_move = None
        self.hint_moves = []
        self.move_history = []
        self.san_history = []
        self.captured_by_white = []
        self.captured_by_black = []
        self.position_history = []
        self.eval_history = []
        self.review_annotations = []
        self.review_summary = None
        self.review_best_move = None
        self.view_index = -1

        cat_tag = getattr(self, "training_category", "Tactics")
        self.mode_label.config(text=f"Mode: {GAME_MODE_LABELS[MODE_PUZZLE]} ({cat_tag})")
        self._refresh_mode_buttons()
        self._reset_clocks("Untimed")
        self.update_move_history()
        self.update_position(board, moves, status, turn, engine_eval=engine_eval, ai_eval=ai_eval)

    def _handle_puzzle_move_result(
        self, move, board, moves, status, turn, san_text, captured_piece, engine_eval, ai_eval, animate
    ):
        if self.closing or self.game_mode != MODE_PUZZLE:
            return
        deck = self._active_training_deck()
        pz = deck[self.puzzle_index % len(deck)]
        solution = pz["moves"]
        expected = solution[self.puzzle_step] if self.puzzle_step < len(solution) else None
        is_final_step = (self.puzzle_step >= len(solution) - 1)
        is_correct = (move == expected) or (is_final_step and status == "CHECKMATE")

        cat_tag = getattr(self, "training_category", "Tactics")
        is_rush_mode = cat_tag in ("Puzzle Rush", "Survival") and getattr(self, "_rush_active", False)
        anim_pair = (move[:2], move[2:4]) if (animate and len(move) >= 4) else None
        if not is_correct:
            self.puzzle_streak = 0
            if is_rush_mode:
                self._rush_strikes += 1
                left = max(0, 3 - self._rush_strikes)
                if self._rush_strikes >= 3:
                    self.update_position(
                        board, moves, status, turn,
                        last_move=move, appended_move=move, appended_san=san_text,
                        captured_piece=captured_piece, keep_busy=False,
                        engine_eval=engine_eval, ai_eval=ai_eval, animate_from=anim_pair,
                    )
                    self._finish_rush_session("3 Strikes Used!")
                    return
                self.puzzle_feedback = f"❌ Strike {self._rush_strikes}/3 ({left} left)"
                self.update_position(
                    board, moves, status, turn,
                    last_move=move, appended_move=move, appended_san=san_text,
                    captured_piece=captured_piece, keep_busy=True,
                    engine_eval=engine_eval, ai_eval=ai_eval, animate_from=anim_pair,
                )
                self.root.after(420, lambda: (setattr(self, "engine_busy", False), self.next_puzzle()))
                return
            self.puzzle_feedback = "❌ Wrong move — try again!"
            self.update_position(
                board, moves, status, turn,
                last_move=move, appended_move=move, appended_san=san_text,
                captured_piece=captured_piece, keep_busy=True,
                engine_eval=engine_eval, ai_eval=ai_eval, animate_from=anim_pair,
            )
            self.root.after(450, lambda idx=self.puzzle_index: (setattr(self, "engine_busy", False), self.start_puzzle(idx)))
            return

        self.puzzle_step += 1
        if self.puzzle_step >= len(solution):
            self.puzzle_streak += 1
            if cat_tag == "Tactics":
                self.puzzle_solved += 1
            else:
                self.drill_solved += 1
            if self.puzzle_streak > self.puzzle_best_streak:
                self.puzzle_best_streak = self.puzzle_streak
            if is_rush_mode:
                self._rush_score += 1
                if cat_tag == "Puzzle Rush" and self._rush_score > self.puzzle_rush_best:
                    self.puzzle_rush_best = self._rush_score
                elif cat_tag == "Survival" and self._rush_score > self.puzzle_survival_best:
                    self.puzzle_survival_best = self._rush_score
            self._save_preferences()
            self.puzzle_feedback = f"✅ Solved {pz['title']}!"
            self.update_position(
                board, moves, status, turn,
                last_move=move, appended_move=move, appended_san=san_text,
                captured_piece=captured_piece, keep_busy=bool(is_rush_mode),
                engine_eval=engine_eval, ai_eval=ai_eval, animate_from=anim_pair,
            )
            play_sound("gameover", self.sound_enabled)
            if is_rush_mode:
                self.root.after(420, lambda: (setattr(self, "engine_busy", False), self.next_puzzle()))
            return

        reply_mv = solution[self.puzzle_step]
        self.puzzle_feedback = "👍 Good move — continue!"
        self.update_position(
            board, moves, status, turn,
            last_move=move, appended_move=move, appended_san=san_text,
            captured_piece=captured_piece, keep_busy=True,
            engine_eval=engine_eval, ai_eval=ai_eval, animate_from=anim_pair,
        )
        self.root.after(
            320,
            lambda rm=reply_mv, bb=board, mb=moves: threading.Thread(
                target=self._play_puzzle_reply, args=(rm, bb, mb), daemon=True
            ).start(),
        )

    def _play_puzzle_reply(self, reply_mv, board_before, moves_before):
        try:
            cap = get_captured_piece(board_before, reply_mv)
            with self.engine_lock:
                self._ensure_engine_alive(replay_state=True)
                resp = send_move_to_engine(self.engine, reply_mv)
                if resp != "MOVE_OK":
                    raise RuntimeError(f"Puzzle reply failed: {resp}")
                board, moves, status, turn = get_position(self.engine)
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)
            san_text = format_san_move(board_before, moves_before, reply_mv, next_status=status)
            anim_pair = (reply_mv[:2], reply_mv[2:4]) if len(reply_mv) >= 4 else None
            if not self.closing:
                def _apply():
                    self.puzzle_step += 1
                    self.update_position(
                        board, moves, status, turn,
                        last_move=reply_mv, appended_move=reply_mv, appended_san=san_text,
                        captured_piece=cap, keep_busy=False,
                        engine_eval=engine_eval, ai_eval=ai_eval, animate_from=anim_pair,
                    )
                self.root.after(0, _apply)
        except Exception as e:
            if not self.closing:
                self.root.after(0, lambda err=str(e): self._handle_move_error("Puzzle Error", err))

    def _stop_autoplay(self):
        self.autoplaying = False
        if self._autoplay_after_id is not None:
            try:
                self.root.after_cancel(self._autoplay_after_id)
            except Exception:
                pass
            self._autoplay_after_id = None
        if hasattr(self, "autoplay_button"):
            self._update_controls()

    def toggle_autoplay(self):
        if self.engine_busy or self.review_busy or len(self.position_history) <= 1:
            return
        if self.autoplaying:
            self._stop_autoplay()
            return
        if self.view_index >= len(self.position_history) - 1:
            self._cancel_animation()
            self._apply_view_index(0)
        self.autoplaying = True
        self._update_controls()
        self._autoplay_after_id = self.root.after(650, self._autoplay_step)

    def _autoplay_step(self):
        self._autoplay_after_id = None
        if self.closing or not self.autoplaying:
            return
        if self.view_index >= len(self.position_history) - 1:
            self._stop_autoplay()
            return
        can_anim = self.canvas.winfo_width() > 20
        self.step_forward(animate=can_anim)
        if self.view_index < len(self.position_history) - 1:
            self._autoplay_after_id = self.root.after(750, self._autoplay_step)
        else:
            self._stop_autoplay()

    def _cancel_animation(self):
        if self._anim_after_id is not None:
            try:
                self.root.after_cancel(self._anim_after_id)
            except Exception:
                pass
            self._anim_after_id = None
        if self.animating:
            self.animating = False
            pending = getattr(self, "_pending_target_index", None)
            self._pending_target_index = None
            if pending is not None and 0 <= pending < len(self.position_history):
                self._apply_view_index(pending)

    def _apply_view_index(self, idx):
        if self.closing or not (0 <= idx < len(self.position_history)):
            return

        self.view_index = idx
        snapshot = self.position_history[idx]
        self.board = [row[:] for row in snapshot["board"]]
        self.game_status = snapshot["status"]
        self.white_turn = snapshot["white_turn"]
        self.last_move = snapshot["last_move"]
        if "legal_moves" in snapshot:
            self.legal_moves = list(snapshot["legal_moves"])
        self.captured_by_white = list(snapshot.get("captured_by_white", []))
        self.captured_by_black = list(snapshot.get("captured_by_black", []))
        self.hint_move = None
        self.selected_square = None
        self.selected_moves = []
        self.review_best_move = None
        if (
            self.review_annotations
            and idx > 0
            and idx - 1 < len(self.review_annotations)
        ):
            ann = self.review_annotations[idx - 1]
            if ann["symbol"] in ("?!", "?", "??") and ann["best_uci"]:
                self.review_best_move = ann["best_uci"]

        self.update_evaluation_panel(
            self.board,
            engine_eval=snapshot["engine_eval"],
            ai_eval=snapshot.get("ai_eval")
        )
        if (
            self.review_annotations
            and idx > 0
            and idx - 1 < len(self.review_annotations)
        ):
            ann = self.review_annotations[idx - 1]
            played_san = (
                self.san_history[idx - 1]
                if idx - 1 < len(self.san_history)
                else self.move_history[idx - 1]
            )
            detail = f"{played_san}{ann['symbol']} ({ann['label']})"
            if ann["symbol"] in ("?!", "?", "??") and ann["best_san"]:
                detail += f" — Best: {ann['best_san']}"
            self.material_diff_label.config(text=detail)
        self._update_opening_banner(idx)
        self._draw_eval_graph()
        self._refresh_clocks()
        self._highlight_history_for_view(idx)
        self._update_controls()
        self.draw_board()

    def _highlight_history_for_view(self, idx):
        self.history_list.selection_clear(0, tk.END)
        if idx > 0:
            list_row = (idx - 1) // 2
            if 0 <= list_row < self.history_list.size():
                self.history_list.selection_set(list_row)
                self.history_list.see(list_row)

    def _animate_move_step(
        self,
        target_index,
        target_board,
        moving_piece,
        from_sq,
        to_sq,
        step=0,
        total_steps=8,
        frame_ms=15
    ):
        if self.closing:
            return

        if step >= total_steps:
            self.animating = False
            self._anim_after_id = None
            self._pending_target_index = None
            self._apply_view_index(target_index)
            return

        self.animating = True
        self._pending_target_index = target_index
        self.board = [row[:] for row in target_board]
        self.last_move = self.position_history[target_index]["last_move"]
        self.selected_square = None
        self.selected_moves = []

        self.draw_board(hidden_square=to_sq, view_index_override=target_index)

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        from_r, from_c = notation_to_coords(from_sq)
        to_r, to_c = notation_to_coords(to_sq)
        x_start, y_start, s_start = self._square_center(from_r, from_c, width, height)
        x_end, y_end, s_end = self._square_center(to_r, to_c, width, height)

        t = step / total_steps
        ease = 1.0 - (1.0 - t) ** 2
        cur_x = x_start + (x_end - x_start) * ease
        cur_y = y_start + (y_end - y_start) * ease
        cur_scale = s_start + (s_end - s_start) * ease

        if moving_piece not in (".", " "):
            self.draw_piece(moving_piece, cur_x, cur_y, cur_scale)

        self._anim_after_id = self.root.after(
            frame_ms,
            lambda: self._animate_move_step(
                target_index,
                target_board,
                moving_piece,
                from_sq,
                to_sq,
                step=step + 1,
                total_steps=total_steps,
                frame_ms=frame_ms
            )
        )

    def _apply_variation_view_idx(self, v_idx):
        if not (0 <= v_idx < len(self.variation_snapshots)):
            return
        self.variation_view_idx = v_idx
        snap = self.variation_snapshots[v_idx]
        self.board = [row[:] for row in snap["board"]]
        self.game_status = snap["status"]
        self.white_turn = snap["white_turn"]
        self.last_move = snap["last_move"]
        self.legal_moves = list(snap.get("legal_moves", self.legal_moves))
        self.captured_by_white = list(snap.get("captured_by_white", []))
        self.captured_by_black = list(snap.get("captured_by_black", []))
        self.selected_square = None
        self.selected_moves = []
        self.update_evaluation_panel(
            self.board,
            engine_eval=snap.get("engine_eval"),
            ai_eval=snap.get("ai_eval"),
        )
        self._update_opening_banner(self.view_index)
        self._update_controls()
        self.draw_board()

    def step_back(self, animate=True):
        if self.engine_busy:
            return
        if self.variation_mode:
            self._cancel_animation()
            if self.variation_view_idx > 0:
                self._apply_variation_view_idx(self.variation_view_idx - 1)
            return
        if not self.position_history:
            return

        self._stop_autoplay()
        self._cancel_animation()
        if self.view_index <= 0:
            return

        cur_idx = self.view_index
        target_idx = cur_idx - 1
        move = self.position_history[cur_idx]["last_move"]

        if animate and move and len(move) >= 4:
            start_sq = move[:2]
            end_sq = move[2:4]
            end_r, end_c = notation_to_coords(end_sq)
            start_r, start_c = notation_to_coords(start_sq)
            target_board = self.position_history[target_idx]["board"]
            moving_piece = self.position_history[cur_idx]["board"][end_r][end_c]
            if moving_piece in (".", " "):
                moving_piece = target_board[start_r][start_c]
            self._animate_move_step(
                target_idx,
                target_board,
                moving_piece,
                end_sq,
                start_sq,
            )
        else:
            self._apply_view_index(target_idx)

    def step_forward(self, animate=True):
        if self.engine_busy:
            return
        if self.variation_mode:
            self._cancel_animation()
            if self.variation_view_idx < len(self.variation_snapshots) - 1:
                self._apply_variation_view_idx(self.variation_view_idx + 1)
            return
        if not self.position_history:
            return

        self._cancel_animation()
        if self.view_index >= len(self.position_history) - 1:
            return

        cur_idx = self.view_index
        target_idx = cur_idx + 1
        move = self.position_history[target_idx]["last_move"]

        if animate and move and len(move) >= 4:
            start_sq = move[:2]
            end_sq = move[2:4]
            start_r, start_c = notation_to_coords(start_sq)
            end_r, end_c = notation_to_coords(end_sq)
            target_board = self.position_history[target_idx]["board"]
            moving_piece = self.position_history[cur_idx]["board"][start_r][start_c]
            if moving_piece in (".", " "):
                moving_piece = target_board[end_r][end_c]
            self._animate_move_step(
                target_idx,
                target_board,
                moving_piece,
                start_sq,
                end_sq,
            )
        else:
            self._apply_view_index(target_idx)

    def jump_to_live(self):
        if self.engine_busy or not self.position_history:
            return
        self._stop_autoplay()
        self._cancel_animation()
        if self.game_mode == MODE_AIVAI and self.aivai_paused and self.aivai_stop_index is not None:
            self.return_to_aivai_stop()
            return
        if self.variation_mode:
            self._exit_variation_if_active()
            self._apply_view_index(len(self.position_history) - 1)
            if self.position_history and "legal_moves" in self.position_history[-1]:
                self.legal_moves = list(self.position_history[-1]["legal_moves"])
            return
        self._apply_view_index(len(self.position_history) - 1)

    def new_game(
        self,
        mode=None,
        prompt_mode=None,
        human_color=None,
        time_control=None,
        chess960=False
    ):

        if self.engine_busy:
            return

        selected_mode = MODE_PVAI if self.game_mode in (MODE_PUZZLE, MODE_LAN) else self.game_mode
        selected_color = self.human_color
        selected_clock = self.time_control_name
        selected_960 = bool(chess960)

        if (
            mode in GAME_MODE_LABELS
            or human_color in (HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK)
            or time_control in TIME_CONTROLS
        ):
            if mode in GAME_MODE_LABELS:
                selected_mode = mode
            if human_color in (HUMAN_COLOR_WHITE, HUMAN_COLOR_BLACK):
                selected_color = human_color
            if time_control in TIME_CONTROLS:
                selected_clock = time_control
        elif prompt_mode is True or (prompt_mode is None and self.prompt_mode_on_start):
            config = self.choose_game_mode(allow_cancel=True)
            if config is None:
                self._start_clock()
                return
            selected_mode, selected_color, selected_clock = config[:3]
            if len(config) >= 4:
                selected_960 = bool(config[3])

        self._stop_clock()
        self._stop_autoplay()
        self._exit_variation_if_active()
        self._close_lan_session()
        self.aivai_paused = False
        self.aivai_stop_index = None
        self._game_generation += 1
        self.engine_busy = True
        self._update_controls()

        threading.Thread(
            target=self.send_new_game,
            args=((selected_mode, selected_color, selected_clock, selected_960),),
            daemon=True
        ).start()

    def send_new_game(self, selected_config=None):

        try:
            use_960 = (
                isinstance(selected_config, tuple)
                and len(selected_config) >= 4
                and bool(selected_config[3])
            )
            target_fen = generate_chess960_fen() if use_960 else STANDARD_START_FEN

            with self.engine_lock:
                self._ensure_engine_alive(replay_state=False)
                self.engine.stdin.write(
                    "NEW_GAME\n"
                )
                self.engine.stdin.flush()

                response = self.engine.stdout.readline().strip()

                if response != "NEW_GAME_OK":
                    raise RuntimeError(
                        f"New game failed: {response}"
                    )

                if use_960:
                    if not set_fen(self.engine, target_fen):
                        raise RuntimeError(f"Chess960 FEN rejected: {target_fen}")
                    target_fen = get_fen(self.engine)

                board, moves, status, turn = get_position(
                    self.engine
                )
                engine_eval = get_engine_evaluation(self.engine)
                ai_eval = self._compute_live_ai_eval(status, turn)

            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._apply_new_game_state(
                        board, moves, status, turn, engine_eval, selected_config, ai_eval, target_fen
                    )
                )

        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): self._handle_move_error("New Game Error", err)
                )

    def _apply_new_game_state(
        self,
        board,
        moves,
        status,
        turn,
        engine_eval=None,
        selected_config=None,
        ai_eval=None,
        initial_fen=STANDARD_START_FEN
    ):
        if self.closing:
            return

        if isinstance(selected_config, tuple) and len(selected_config) >= 3:
            mode, color, clock_name = selected_config[:3]
            self._apply_game_config(mode, color, clock_name)
            self._reset_clocks(clock_name)
        else:
            if selected_config in GAME_MODE_LABELS:
                self._apply_game_config(
                    selected_config,
                    self.human_color,
                    self.time_control_name
                )
            self._reset_clocks(self.time_control_name)

        self._cancel_animation()
        self._stop_autoplay()
        self._exit_variation_if_active()
        if not (isinstance(selected_config, tuple) and selected_config[0] == MODE_LAN):
            self._close_lan_session()
        self.aivai_paused = False
        self.aivai_stop_index = None
        self._game_saved = False
        self.puzzle_feedback = ""
        self.hint_moves = []
        self.selected_square = None
        self.selected_moves = []
        self.premove = None
        self._premove_selected = None
        self.user_arrows.clear()
        self.highlighted_squares.clear()
        self.last_move = None
        self.hint_move = None
        self.move_history = []
        self.san_history = []
        self.captured_by_white = []
        self.captured_by_black = []
        self.initial_fen = initial_fen or STANDARD_START_FEN
        self.position_history = []
        self.eval_history = []
        self.review_annotations = []
        self.review_summary = None
        self.review_best_move = None
        self.view_index = -1
        self.update_move_history()
        self.update_position(board, moves, status, turn, engine_eval=engine_eval, ai_eval=ai_eval)
        self._start_clock()
        self._maybe_start_ai_opening()

    # ---------------- MOVE HISTORY ----------------

    def update_move_history(self):

        self.history_list.delete(
            0, tk.END
        )

        display_moves = (
            self.san_history
            if len(self.san_history) == len(self.move_history)
            else self.move_history
        )
        annotated = []
        for idx, mv in enumerate(display_moves):
            sym = ""
            if idx < len(self.review_annotations):
                sym = self.review_annotations[idx].get("symbol", "")
            annotated.append(f"{mv}{sym}")

        for i in range(0, len(annotated), 2):

            move_number = (i // 2) + 1
            white_move = annotated[i]

            if i + 1 < len(annotated):

                black_move = annotated[i + 1]

                text = (
                    f"{move_number:>2}. "
                    f"{white_move:<8} "
                    f"{black_move}"
                )

            else:

                text = (
                    f"{move_number:>2}. "
                    f"{white_move}"
                )

            self.history_list.insert(
                tk.END, text
            )

    # ---------------- BOARD DRAWING ----------------

    def square_to_notation(self, row, col):
        return square_to_notation(row, col)

    def on_resize(self, event):

        if self.board:
            self.draw_board()

    def _square_fill_color(self, row, col, square, palette, king_in_check_square):
        is_light = (row + col) % 2 == 0
        color = palette["light"] if is_light else palette["dark"]
        if self.last_move is not None and (square == self.last_move[:2] or square == self.last_move[2:4]):
            color = palette["last_light"] if is_light else palette["last_dark"]
        if square in self.highlighted_squares:
            color = "#34D399" if is_light else "#059669"
        if self.premove and (square == self.premove[:2] or square == self.premove[2:4]):
            color = "#FCA5A5" if is_light else "#EF4444"
        if square == self._premove_selected:
            color = "#FBBF24"
        if square == king_in_check_square:
            color = palette["check"]
        if square == self.selected_square:
            color = palette["selected"]
        return color, is_light

    def _draw_3d_perspective_board(self, width, height, palette, legal_targets, king_in_check_square, hidden_square):
        front_w, top_w, board_h, top_y, cx_b, slab_h = get_3d_board_params(width, height)
        tl_b = project_3d_grid(-0.18, -0.18, width, height)[:2]
        tr_b = project_3d_grid(8.18, -0.18, width, height)[:2]
        br_b = project_3d_grid(8.18, 8.18, width, height)[:2]
        bl_b = project_3d_grid(-0.18, 8.18, width, height)[:2]
        frame_col = palette.get("frame", "#202A22")
        plinth_col = palette.get("plinth", "#141D16")

        # Soft table cast shadow beneath the 3D wooden slab
        self.canvas.create_polygon(
            bl_b[0] - 8, bl_b[1] + slab_h + 10,
            br_b[0] + 10, br_b[1] + slab_h + 10,
            tr_b[0] + 6, tr_b[1] + 6,
            tl_b[0] - 6, tl_b[1] + 6,
            fill="#06080B", outline="",
        )
        # Extruded front plinth thickness face
        self.canvas.create_polygon(
            bl_b[0], bl_b[1],
            br_b[0], br_b[1],
            br_b[0], br_b[1] + slab_h,
            bl_b[0], bl_b[1] + slab_h,
            fill=plinth_col, outline=frame_col, width=1,
        )
        # Slanted chamfer bezel border
        self.canvas.create_polygon(
            *tl_b, *tr_b, *br_b, *bl_b,
            fill=frame_col, outline="#475569", width=1.5,
        )
        # Crisp front edge highlight
        self.canvas.create_line(
            bl_b[0] + 2, bl_b[1], br_b[0] - 2, br_b[1],
            fill="#94A3B8", width=1,
        )

        pieces_to_draw = []
        light = palette["light"]
        dark = palette["dark"]
        for disp_row in range(8):
            for disp_col in range(8):
                row, col = display_to_board_coords(disp_row, disp_col, self.board_flipped)
                tl, tr, br, bl, cx, cy, sq_s = get_square_quad_3d(disp_row, disp_col, width, height)
                square = self.square_to_notation(row, col)
                color, is_light = self._square_fill_color(row, col, square, palette, king_in_check_square)
                self.canvas.create_polygon(*tl, *tr, *br, *bl, fill=color, outline=frame_col, width=0.5)

                piece = self.board[row][col]
                has_piece = piece != "." and piece != " "
                if square in legal_targets:
                    if has_piece:
                        self.canvas.create_oval(
                            cx - sq_s * 0.39, cy - sq_s * 0.30,
                            cx + sq_s * 0.39, cy + sq_s * 0.30,
                            outline=palette["ring"],
                            width=max(3, int(sq_s * 0.08)),
                        )
                    else:
                        self.canvas.create_oval(
                            cx - sq_s * 0.16, cy - sq_s * 0.12,
                            cx + sq_s * 0.16, cy + sq_s * 0.12,
                            fill=palette["dot_dark"] if not is_light else palette["dot_light"],
                            outline="",
                        )

                if has_piece and square != hidden_square:
                    pieces_to_draw.append((piece, cx, cy, sq_s))

                if disp_col == 0:
                    self.canvas.create_text(
                        tl[0] + 6, tl[1] + 5, text=str(8 - row),
                        anchor="nw", font=("Segoe UI", max(8, int(sq_s * 0.16)), "bold"),
                        fill=dark if is_light else light,
                    )
                if disp_row == 7:
                    self.canvas.create_text(
                        br[0] - 6, br[1] - 4, text=chr(ord("a") + col),
                        anchor="se", font=("Segoe UI", max(8, int(sq_s * 0.16)), "bold"),
                        fill=dark if is_light else light,
                    )

        # Back-to-front painter's order so foreground pieces cleanly overlap rear pieces
        for piece, cx, cy, sq_s in pieces_to_draw:
            self.draw_piece(piece, cx, cy, sq_s)

        _, square_size, offset_x, offset_y = get_board_geometry(width, height)
        return square_size, offset_x, offset_y

    def draw_board(self, hidden_square=None, view_index_override=None):

        if not self.board:
            return

        self.canvas.delete("all")

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        active_view_index = (
            self.view_index if view_index_override is None else view_index_override
        )
        viewing_live = (
            not self.position_history
            or active_view_index == len(self.position_history) - 1
        )

        if self.variation_mode:
            side = "White" if self.white_turn else "Black"
            if self.game_mode == MODE_AIVAI and self.aivai_paused:
                turn_text = (
                    f"🌿 Exploring ({len(self.variation_moves)} moves from #{self.variation_anchor or 0}) "
                    f"— {side} · Click ↩ Original to return"
                )
            else:
                turn_text = f"🌿 What-If Variation (Move {self.variation_anchor or 0}) — {side} to move"
            status_color = "#34D399"
        elif not viewing_live:
            turn_text = (
                f"Reviewing Move {active_view_index} / "
                f"{len(self.position_history) - 1} — Click Next or Live"
            )
            status_color = "#FBBF24"
        else:
            turn_text, status_color = format_status_text(
                self.game_status,
                self.white_turn,
                self.engine_busy,
                game_mode=self.game_mode,
                human_color=self.human_color,
                aivai_paused=self.aivai_paused,
            )
            if self.blindfold_mode and self.game_status not in GAME_OVER_STATUSES:
                turn_text += "  [Blindfold]"
            if getattr(self, "board_3d_mode", False):
                turn_text += "  [3D]"

        self.canvas.create_text(
            width / 2,
            22,
            text=turn_text,
            font=("Segoe UI", 14, "bold"),
            fill=status_color
        )

        palette = BOARD_THEMES.get(self.board_theme_name, BOARD_THEMES["Classic Green"])
        legal_targets = {move[2:4] for move in self.selected_moves}
        king_in_check_square = (
            find_king_square(self.board, self.white_turn)
            if self.game_status in ("CHECK", "CHECKMATE")
            else None
        )

        if getattr(self, "board_3d_mode", False):
            square_size, offset_x, offset_y = self._draw_3d_perspective_board(
                width, height, palette, legal_targets, king_in_check_square, hidden_square
            )
        else:
            board_size, square_size, offset_x, offset_y = get_board_geometry(width, height)
            frame_col = palette.get("frame", "#202A22")
            self.canvas.create_rectangle(
                offset_x - 6,
                offset_y - 6,
                offset_x + board_size + 6,
                offset_y + board_size + 6,
                fill=frame_col,
                outline="#3F4656",
                width=2
            )

            light = palette["light"]
            dark = palette["dark"]
            for row in range(8):
                for col in range(8):
                    disp_row, disp_col = board_to_display_coords(
                        row, col, self.board_flipped
                    )
                    x1 = offset_x + disp_col * square_size
                    y1 = offset_y + disp_row * square_size
                    x2 = x1 + square_size
                    y2 = y1 + square_size

                    square = self.square_to_notation(row, col)
                    color, is_light = self._square_fill_color(
                        row, col, square, palette, king_in_check_square
                    )
                    self.canvas.create_rectangle(
                        x1, y1, x2, y2,
                        fill=color,
                        outline=""
                    )

                    piece = self.board[row][col]
                    has_piece = piece != "." and piece != " "

                    if square in legal_targets:
                        cx = x1 + square_size / 2
                        cy = y1 + square_size / 2
                        if has_piece:
                            ring_pad = square_size * 0.08
                            self.canvas.create_oval(
                                x1 + ring_pad,
                                y1 + ring_pad,
                                x2 - ring_pad,
                                y2 - ring_pad,
                                outline=palette["ring"],
                                width=max(3, int(square_size * 0.08))
                            )
                        else:
                            dot_r = square_size * 0.16
                            self.canvas.create_oval(
                                cx - dot_r,
                                cy - dot_r,
                                cx + dot_r,
                                cy + dot_r,
                                fill=palette["dot_dark"] if not is_light else palette["dot_light"],
                                outline=""
                            )

                    if has_piece and square != hidden_square:
                        self.draw_piece(
                            piece,
                            x1 + square_size / 2,
                            y1 + square_size / 2,
                            square_size
                        )

                    if disp_col == 0:
                        self.canvas.create_text(
                            x1 + 6,
                            y1 + 5,
                            text=str(8 - row),
                            anchor="nw",
                            font=("Segoe UI", 10, "bold"),
                            fill=dark if is_light else light
                        )

                    if disp_row == 7:
                        self.canvas.create_text(
                            x2 - 6,
                            y2 - 4,
                            text=chr(ord("a") + col),
                            anchor="se",
                            font=("Segoe UI", 10, "bold"),
                            fill=dark if is_light else light
                        )

        for from_sq, to_sq in self.user_arrows:
            self._draw_board_arrow(from_sq, to_sq, offset_x, offset_y, square_size, "#10B981")

        if (
            self.review_best_move
            and len(self.review_best_move) >= 4
            and not self.hint_move
        ):
            self._draw_board_arrow(
                self.review_best_move[:2],
                self.review_best_move[2:4],
                offset_x,
                offset_y,
                square_size,
                "#38BDF8"
            )

        hint_colors = ["#F59E0B", "#14B8A6", "#38BDF8"]
        if self.hint_moves and viewing_live:
            for idx, (mv, _cp) in enumerate(reversed(self.hint_moves[:3])):
                if mv and len(mv) >= 4:
                    rank_idx = min(2, len(self.hint_moves[:3]) - 1 - idx)
                    self._draw_board_arrow(
                        mv[:2], mv[2:4], offset_x, offset_y, square_size, hint_colors[rank_idx]
                    )
        elif (
            self.hint_move
            and len(self.hint_move) >= 4
            and viewing_live
        ):
            self._draw_board_arrow(
                self.hint_move[:2],
                self.hint_move[2:4],
                offset_x,
                offset_y,
                square_size,
                "#F59E0B"
            )

    def _draw_board_arrow(self, from_sq, to_sq, offset_x, offset_y, square_size, color):
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        from_r, from_c = notation_to_coords(from_sq)
        to_r, to_c = notation_to_coords(to_sq)
        hx1, hy1, s1 = self._square_center(from_r, from_c, width, height)
        hx2, hy2, s2 = self._square_center(to_r, to_c, width, height)
        sc = (s1 + s2) * 0.5 if getattr(self, "board_3d_mode", False) else square_size
        arrow_w = max(4, int(sc * 0.12))
        self.canvas.create_line(
            hx1,
            hy1,
            hx2,
            hy2,
            fill=color,
            width=arrow_w,
            arrow=tk.LAST,
            arrowshape=(
                max(12, int(sc * 0.24)),
                max(15, int(sc * 0.28)),
                max(5, int(sc * 0.10)),
            ),
            capstyle=tk.ROUND,
        )

    def draw_piece(self, piece, x, y, square_size):
        draw_board_piece(
            self.canvas,
            piece,
            x,
            y,
            square_size,
            piece_style=getattr(self, "piece_style", "Vector Staunton"),
            blindfold=bool(getattr(self, "blindfold_mode", False)),
        )

    # ---------------- SHUTDOWN ----------------

    def close(self):
        self.closing = True
        self._game_generation += 1
        self._rush_active = False
        self._stop_rush_timer()
        self._stop_clock()
        self._stop_autoplay()
        self._cancel_animation()
        self._close_external_uci()
        self._close_lan_session()
        if getattr(self, "_tunnel_mgr", None) is not None:
            try:
                self._tunnel_mgr.stop()
            except Exception:
                pass

        try:
            if self.engine.poll() is None:
                self.engine.terminate()
                self.engine.wait(timeout=2)
            if self.engine.stdin:
                self.engine.stdin.close()
            if self.engine.stdout:
                self.engine.stdout.close()

        except Exception:
            pass

        self.root.destroy()


if __name__ == "__main__":

    root = tk.Tk()
    app = GambitUI(root)

    root.protocol(
        "WM_DELETE_WINDOW",
        app.close
    )

    root.mainloop()
