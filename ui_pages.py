"""Multi-page workspace views for Gambit Chess Desktop: Home, Training, Online, and Profile."""

import tkinter as tk
from tkinter import messagebox

from chess_utils import compute_player_stats, load_saved_games
from themes import (
    AI_DIFFICULTY_DEPTHS,
    BOARD_THEMES,
    MODE_AIVAI,
    MODE_PVAI,
    MODE_PVP,
    PIECE_STYLES,
    SIDEBAR_THEMES,
    TIME_CONTROLS,
    get_bot_profile,
)


NAV_ITEMS = (
    ("play", "♟\nPlay", "Play Board & Moves"),
    ("home", "🏠\nHome", "Modes & Quick Start"),
    ("train", "🎓\nTrain", "Tactics, Rush & Drills"),
    ("online", "🌍\nOnline", "QR, Wi-Fi & Worldwide 1v1"),
    ("profile", "👤\nProfile", "Elo, Library & Themes"),
)


class UIPagesMixin:
    """Provides the navigation rail and dedicated multi-page workspaces for GambitUI."""

    def _build_nav_rail(self, parent):
        t = self.theme
        self.nav_rail = tk.Frame(
            parent,
            width=74,
            bg=t["sidebar"],
            highlightthickness=1,
            highlightbackground=t["border"],
        )
        self.nav_rail.pack(side="left", fill="y", padx=(10, 0), pady=12)
        self.nav_rail.pack_propagate(False)

        self.nav_logo = tk.Label(
            self.nav_rail,
            text="♟",
            font=("Segoe UI", 18, "bold"),
            fg=t["accent_soft"],
            bg=t["sidebar"],
            pady=10,
        )
        self.nav_logo.pack(fill="x")

        self.nav_buttons = {}
        for page_id, label, _tip in NAV_ITEMS:
            btn = tk.Button(
                self.nav_rail,
                text=label,
                font=("Segoe UI", 9, "bold"),
                bg=t["sidebar"],
                fg=t["muted"],
                activebackground=t["btn_active"],
                activeforeground="#FFFFFF",
                relief="flat",
                bd=0,
                pady=10,
                cursor="hand2",
                command=lambda p=page_id: self.switch_page(p),
            )
            btn.pack(fill="x", padx=6, pady=3)
            self.nav_buttons[page_id] = btn

        self.active_page = "play"
        self._refresh_nav_rail()

    def _refresh_nav_rail(self):
        if not hasattr(self, "nav_buttons"):
            return
        t = self.theme
        self.nav_rail.configure(bg=t["sidebar"], highlightbackground=t["border"])
        self.nav_logo.configure(bg=t["sidebar"], fg=t["accent_soft"])
        active = getattr(self, "active_page", "play")
        for page_id, btn in self.nav_buttons.items():
            if page_id == active:
                btn.configure(
                    bg=t["accent_blue"],
                    fg="#FFFFFF",
                    activebackground=t["accent_primary_hover"],
                )
            else:
                btn.configure(
                    bg=t["sidebar"],
                    fg=t["muted"],
                    activebackground=t["btn_active"],
                )

    def _theme_pages(self):
        self._refresh_nav_rail()
        if hasattr(self, "sub_page_frame"):
            self.sub_page_frame.configure(bg=self.theme["bg"])
        if getattr(self, "active_page", "play") != "play":
            self._render_sub_page(self.active_page)

    def switch_page(self, page_id):
        if self.closing or page_id not in dict.fromkeys(k for k, _, _ in NAV_ITEMS):
            return
        self.active_page = page_id
        self._refresh_nav_rail()

        if page_id == "play":
            if hasattr(self, "sub_page_frame"):
                self.sub_page_frame.pack_forget()
            self.play_page_frame.pack(side="left", fill="both", expand=True)
            self.root.after(20, self.draw_board)
            return

        self.play_page_frame.pack_forget()
        self._render_sub_page(page_id)
        self.sub_page_frame.pack(side="left", fill="both", expand=True, padx=(10, 14), pady=12)

    def _make_card(self, parent, title, subtitle="", accent=None):
        t = self.theme
        card = tk.Frame(
            parent,
            bg=t["card"],
            highlightthickness=1,
            highlightbackground=accent or t["border"],
            padx=16,
            pady=14,
        )
        tk.Label(
            card,
            text=title,
            font=("Segoe UI", 12, "bold"),
            fg=t["text"],
            bg=t["card"],
            anchor="w",
        ).pack(fill="x")
        if subtitle:
            tk.Label(
                card,
                text=subtitle,
                font=("Segoe UI", 9),
                fg=t["muted"],
                bg=t["card"],
                anchor="w",
                justify="left",
                wraplength=390,
            ).pack(fill="x", pady=(3, 10))
        return card

    def _render_sub_page(self, page_id):
        t = self.theme
        container = self.sub_page_frame
        container.configure(bg=t["bg"])
        for child in list(container.winfo_children()):
            child.destroy()

        shell = tk.Frame(container, bg=t["bg"], padx=18, pady=10)
        shell.pack(fill="both", expand=True)

        if page_id == "home":
            self._render_home_page(shell)
        elif page_id == "train":
            self._render_train_page(shell)
        elif page_id == "online":
            self._render_online_page(shell)
        elif page_id == "profile":
            self._render_profile_page(shell)

    def _render_home_page(self, shell):
        t = self.theme
        hero = tk.Frame(
            shell,
            bg=t["sidebar"],
            highlightthickness=1,
            highlightbackground=t["border"],
            padx=20,
            pady=16,
        )
        hero.pack(fill="x", pady=(0, 14))
        tk.Label(
            hero,
            text="♟ Welcome to Gambit Chess",
            font=("Segoe UI", 18, "bold"),
            fg=t["text"],
            bg=t["sidebar"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            hero,
            text=(
                f"Gambit Elo: {getattr(self, 'elo_rating', 1200)} (Peak {getattr(self, 'elo_peak', 1200)})   ·   "
                f"Active Mode: {self.mode_label.cget('text').replace('Mode: ', '')}   ·   "
                f"Bot: {self.difficulty_var.get()}"
            ),
            font=("Segoe UI", 10, "bold"),
            fg=t["accent_soft"],
            bg=t["sidebar"],
            anchor="w",
        ).pack(fill="x", pady=(4, 10))

        hero_btns = tk.Frame(hero, bg=t["sidebar"])
        hero_btns.pack(fill="x")
        tk.Button(
            hero_btns,
            text="♟ Resume Current Board",
            font=("Segoe UI", 10, "bold"),
            bg=t["accent_blue"],
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            padx=16,
            pady=8,
            cursor="hand2",
            command=lambda: self.switch_page("play"),
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            hero_btns,
            text="🔥 Quick Puzzle Rush",
            font=("Segoe UI", 10, "bold"),
            bg="#DC2626",
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            padx=16,
            pady=8,
            cursor="hand2",
            command=lambda: (self.switch_page("play"), self.start_puzzle(0, category="Puzzle Rush")),
        ).pack(side="left", padx=(0, 8))
        tk.Button(
            hero_btns,
            text=f"🧊 3D Board: {'ON' if getattr(self, 'board_3d_mode', False) else 'OFF'}",
            font=("Segoe UI", 10, "bold"),
            bg=t["btn_bg"],
            fg=t["accent_soft"] if getattr(self, "board_3d_mode", False) else t["text"],
            relief="flat",
            bd=0,
            padx=14,
            pady=8,
            cursor="hand2",
            command=lambda: (self.toggle_3d_board(), self.switch_page("play")),
        ).pack(side="left")

        grid = tk.Frame(shell, bg=t["bg"])
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1, uniform="homecol")
        grid.columnconfigure(1, weight=1, uniform="homecol")

        # Card 1: Play vs AI
        c_ai = self._make_card(
            grid,
            "🤖 Play vs AI Bot",
            "Challenge 6 unique personalities (650 – 2050 Elo) or classic search depths. Updates your persistent Gambit Elo.",
        )
        c_ai.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 12))

        bot_pick_var = tk.StringVar(value=self.difficulty_var.get())
        tk.OptionMenu(c_ai, bot_pick_var, *AI_DIFFICULTY_DEPTHS.keys()).pack(fill="x", pady=(0, 8))

        def start_bot_match():
            chosen = bot_pick_var.get()
            self.difficulty_var.set(chosen)
            self._save_preferences()
            self.switch_page("play")
            self.new_game(mode=MODE_PVAI)

        tk.Button(
            c_ai,
            text="▶ Start Bot Match",
            font=("Segoe UI", 10, "bold"),
            bg=t["accent_blue"],
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            pady=8,
            cursor="hand2",
            command=start_bot_match,
        ).pack(fill="x")

        # Card 2: Play a Friend Online / QR / Wi-Fi
        c_net = self._make_card(
            grid,
            "🌍 Play with a Friend (QR / Wi-Fi / Internet)",
            "Instant QR invite for phones or laptops on Wi-Fi/Hotspot, or 1-click public https:// link across any city.",
        )
        c_net.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 12))
        tk.Button(
            c_net,
            text="🌍 Open Multiplayer & QR Hub",
            font=("Segoe UI", 10, "bold"),
            bg="#0D9488",
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            pady=8,
            cursor="hand2",
            command=lambda: self.switch_page("online"),
        ).pack(fill="x")

        # Card 3: Local Pass & Play / Chess960
        c_pvp = self._make_card(
            grid,
            "👥 Pass & Play / Chess960",
            "Play two-player over the board on one screen or launch a randomized Fischer Chess960 position.",
        )
        c_pvp.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        pvp_row = tk.Frame(c_pvp, bg=t["card"])
        pvp_row.pack(fill="x")
        tk.Button(
            pvp_row,
            text="👥 Pass & Play",
            font=("Segoe UI", 9, "bold"),
            bg=t["accent_green"],
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            pady=8,
            cursor="hand2",
            command=lambda: (self.switch_page("play"), self.new_game(mode=MODE_PVP)),
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            pvp_row,
            text="🎲 Chess960",
            font=("Segoe UI", 9, "bold"),
            bg=t["btn_bg"],
            fg=t["text"],
            relief="flat",
            bd=0,
            pady=8,
            cursor="hand2",
            command=lambda: (self.switch_page("play"), self.start_chess960_game()),
        ).pack(side="left", fill="x", expand=True)

        # Card 4: AI vs AI / Training
        c_watch = self._make_card(
            grid,
            "⚡ AI vs AI & Training Suite",
            "Watch two engines battle with Pause/What-If exploration, or sharpen tactics in Puzzle Rush & Survival.",
        )
        c_watch.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        watch_row = tk.Frame(c_watch, bg=t["card"])
        watch_row.pack(fill="x")
        tk.Button(
            watch_row,
            text="🤖 Watch AI vs AI",
            font=("Segoe UI", 9, "bold"),
            bg="#7C3AED",
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            pady=8,
            cursor="hand2",
            command=lambda: (self.switch_page("play"), self.new_game(mode=MODE_AIVAI)),
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            watch_row,
            text="🎓 Open Training",
            font=("Segoe UI", 9, "bold"),
            bg="#D97706",
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            pady=8,
            cursor="hand2",
            command=lambda: self.switch_page("train"),
        ).pack(side="left", fill="x", expand=True)

    def _render_train_page(self, shell):
        t = self.theme
        hdr = tk.Frame(
            shell,
            bg=t["sidebar"],
            highlightthickness=1,
            highlightbackground=t["border"],
            padx=20,
            pady=14,
        )
        hdr.pack(fill="x", pady=(0, 14))
        tk.Label(
            hdr,
            text="🎓 Chess Training Suite",
            font=("Segoe UI", 17, "bold"),
            fg=t["text"],
            bg=t["sidebar"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            hdr,
            text=(
                f"Solved: {self.puzzle_solved}   ·   "
                f"Best Streak: {self.puzzle_best_streak}   ·   "
                f"🔥 Rush Best: {getattr(self, 'puzzle_rush_best', 0)}   ·   "
                f"❤️ Survival Best: {getattr(self, 'puzzle_survival_best', 0)}"
            ),
            font=("Segoe UI", 10, "bold"),
            fg=t["accent_soft"],
            bg=t["sidebar"],
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        grid = tk.Frame(shell, bg=t["bg"])
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1, uniform="trcol")
        grid.columnconfigure(1, weight=1, uniform="trcol")

        packs = [
            ("🔥 Puzzle Rush (3-Min Speed)", "Race against the 180s clock with 3 lives, climbing from Easy to Hard.", "#DC2626", lambda: (self.switch_page("play"), self.start_puzzle(0, category="Puzzle Rush"))),
            ("❤️ Puzzle Survival (3 Lives)", "No timer — climb infinitely until 3 strikes are used.", "#7C3AED", lambda: (self.switch_page("play"), self.start_puzzle(0, category="Survival"))),
            ("🧩 Tactics Puzzles (24)", "Classic forks, pins, deflections, and mating combinations.", "#D97706", lambda: (self.switch_page("play"), self.start_puzzle(0, category="Tactics"))),
            ("👑 Endgame Drills (6)", "Practice Lucena, ladder mates, and pawn promotion techniques.", t["accent_blue"], lambda: (self.switch_page("play"), self.start_puzzle(0, category="Endgames"))),
            ("📖 Opening Repertoire (6)", "Sharpen mainline White & Black opening responses.", t["accent_green"], lambda: (self.switch_page("play"), self.start_puzzle(0, category="Openings"))),
            ("🎯 Coordinate Speed Drill (60s)", "Spot board squares cleanly from memory in 60 seconds.", t["btn_bg"], lambda: self.open_coord_drill_dialog()),
        ]
        for idx, (title, sub, bgc, act) in enumerate(packs):
            r, c = divmod(idx, 2)
            card = self._make_card(grid, title, sub)
            card.grid(row=r, column=c, sticky="nsew", padx=(0 if c == 0 else 8, 8 if c == 0 else 0), pady=(0, 12))
            fg = "#FFFFFF" if bgc != t["btn_bg"] else t["text"]
            tk.Button(
                card,
                text="▶ Launch Drill",
                font=("Segoe UI", 9, "bold"),
                bg=bgc,
                fg=fg,
                relief="flat",
                bd=0,
                pady=8,
                cursor="hand2",
                command=act,
            ).pack(fill="x")

    def _render_online_page(self, shell):
        t = self.theme
        hdr = tk.Frame(
            shell,
            bg=t["sidebar"],
            highlightthickness=1,
            highlightbackground=t["border"],
            padx=20,
            pady=14,
        )
        hdr.pack(fill="x", pady=(0, 14))
        tk.Label(
            hdr,
            text="🌍 Multiplayer & Mobile Companion",
            font=("Segoe UI", 17, "bold"),
            fg=t["text"],
            bg=t["sidebar"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            hdr,
            text=f"Player Nickname: {getattr(self, 'player_name', 'Player')}   ·   Play over QR Code, Hotspot, USB4 Cable, or Public Internet Tunnel.",
            font=("Segoe UI", 10),
            fg=t["accent_soft"],
            bg=t["sidebar"],
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        grid = tk.Frame(shell, bg=t["bg"])
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1, uniform="oncol")
        grid.columnconfigure(1, weight=1, uniform="oncol")

        c1 = self._make_card(
            grid,
            "🔗 Cross-Play Room + QR + Go Online",
            "Host a room code between Laptop, Android APK, and iPhone Safari — generate a scannable QR code or 1-click https:// tunnel.",
        )
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 12))
        tk.Button(
            c1,
            text="🚀 Open Room & QR Hub",
            font=("Segoe UI", 10, "bold"),
            bg="#0D9488",
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            pady=9,
            cursor="hand2",
            command=self.open_lan_dialog,
        ).pack(fill="x")

        c2 = self._make_card(
            grid,
            "📱 Mobile Web / iPhone PWA Server",
            "Launch the built-in web server and scan the QR code on iPhone or Android to play offline or install to your Home Screen.",
        )
        c2.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 12))
        tk.Button(
            c2,
            text="📲 Launch Mobile Companion + QR",
            font=("Segoe UI", 10, "bold"),
            bg=t["accent_blue"],
            fg="#FFFFFF",
            relief="flat",
            bd=0,
            pady=9,
            cursor="hand2",
            command=self.open_mobile_dialog,
        ).pack(fill="x")

        c3 = self._make_card(
            grid,
            "⚡ Direct Laptop ↔ Laptop (LAN / Cable)",
            "Connect two laptops directly over Wi-Fi, Hotspot, or USB4/Thunderbolt IP with auto-discovery.",
        )
        c3.grid(row=1, column=0, columnspan=2, sticky="nsew")
        tk.Button(
            c3,
            text="📶 Scan LAN / Hotspot / USB4 Peers",
            font=("Segoe UI", 10, "bold"),
            bg=t["btn_bg"],
            fg=t["text"],
            relief="flat",
            bd=0,
            pady=8,
            cursor="hand2",
            command=self.open_lan_dialog,
        ).pack(fill="x")

    def _render_profile_page(self, shell):
        t = self.theme
        games = load_saved_games(self.games_path) if self.games_path else []
        stats = compute_player_stats(games)

        hero = tk.Frame(
            shell,
            bg=t["sidebar"],
            highlightthickness=1,
            highlightbackground=t["border"],
            padx=20,
            pady=14,
        )
        hero.pack(fill="x", pady=(0, 14))
        tk.Label(
            hero,
            text=f"👤 {getattr(self, 'player_name', 'Player')} — Profile & Preferences",
            font=("Segoe UI", 17, "bold"),
            fg=t["text"],
            bg=t["sidebar"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            hero,
            text=(
                f"Gambit Elo: {getattr(self, 'elo_rating', 1200)} (Peak {getattr(self, 'elo_peak', 1200)})   |   "
                f"PvAI W-D-L: {stats['wins']}-{stats['draws']}-{stats['losses']} ({stats['win_rate']:.1f}%)   |   "
                f"Saved Games: {stats['total']}"
            ),
            font=("Segoe UI", 10, "bold"),
            fg=t["accent_soft"],
            bg=t["sidebar"],
            anchor="w",
        ).pack(fill="x", pady=(4, 0))

        grid = tk.Frame(shell, bg=t["bg"])
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1, uniform="prcol")
        grid.columnconfigure(1, weight=1, uniform="prcol")

        # Card 1: Themes & Visuals
        c_theme = self._make_card(
            grid,
            "🎨 Board, App Theme & Piece Style",
            "Customize colors, sculpted SVG/Vector pieces, eval bar, and blindfold mode.",
        )
        c_theme.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=(0, 12))

        bt_var = tk.StringVar(value=self.board_theme_name)
        st_var = tk.StringVar(value=self.sidebar_theme_name)
        ps_var = tk.StringVar(value=self.piece_style)

        tk.Label(c_theme, text="Board Theme:", font=("Segoe UI", 8, "bold"), fg=t["muted"], bg=t["card"], anchor="w").pack(fill="x")
        tk.OptionMenu(c_theme, bt_var, *BOARD_THEMES.keys(), command=lambda v: self.set_board_theme(v)).pack(fill="x", pady=(0, 6))
        tk.Label(c_theme, text="App Theme:", font=("Segoe UI", 8, "bold"), fg=t["muted"], bg=t["card"], anchor="w").pack(fill="x")
        tk.OptionMenu(c_theme, st_var, *SIDEBAR_THEMES.keys(), command=lambda v: self.apply_sidebar_theme(v)).pack(fill="x", pady=(0, 6))
        tk.Label(c_theme, text="Piece Style:", font=("Segoe UI", 8, "bold"), fg=t["muted"], bg=t["card"], anchor="w").pack(fill="x")
        tk.OptionMenu(c_theme, ps_var, *PIECE_STYLES, command=lambda v: self.set_piece_style(v)).pack(fill="x", pady=(0, 8))

        toggles = tk.Frame(c_theme, bg=t["card"])
        toggles.pack(fill="x")
        tk.Button(
            toggles,
            text=f"Eval Bar: {'ON' if self.show_eval_bar else 'OFF'}",
            font=("Segoe UI", 9, "bold"),
            bg=t["btn_bg"],
            fg=t["text"],
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=lambda: (self.show_eval_bar_var.set(not self.show_eval_bar), self.toggle_board_eval_bar(), self._render_sub_page("profile")),
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            toggles,
            text=f"Blindfold: {'ON' if self.blindfold_mode else 'OFF'}",
            font=("Segoe UI", 9, "bold"),
            bg=t["btn_bg"],
            fg=t["text"],
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=lambda: (self.blindfold_var.set(not self.blindfold_mode), self.toggle_blindfold_mode(), self._render_sub_page("profile")),
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            toggles,
            text=f"🧊 3D View: {'ON' if getattr(self, 'board_3d_mode', False) else 'OFF'}",
            font=("Segoe UI", 9, "bold"),
            bg=t["accent_blue"] if getattr(self, "board_3d_mode", False) else t["btn_bg"],
            fg="#FFFFFF" if getattr(self, "board_3d_mode", False) else t["text"],
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=lambda: (self.toggle_3d_board(), self._render_sub_page("profile")),
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Button(
            toggles,
            text=f"⇅ PvP Flip: {'ON' if getattr(self, 'auto_flip_pvp', True) else 'OFF'}",
            font=("Segoe UI", 9, "bold"),
            bg=t["accent_green"] if getattr(self, "auto_flip_pvp", True) else t["btn_bg"],
            fg="#FFFFFF" if getattr(self, "auto_flip_pvp", True) else t["text"],
            relief="flat",
            bd=0,
            pady=6,
            cursor="hand2",
            command=lambda: (self.toggle_auto_flip_pvp(), self._render_sub_page("profile")),
        ).pack(side="left", fill="x", expand=True)

        # Card 2: Game Library, PGN, FEN & External Engine
        c_tools = self._make_card(
            grid,
            "📚 Library, PGN / FEN & External UCI Engine",
            "Review saved games, import/export PGNs or FENs, plug in Stockfish, or check for app updates.",
        )
        c_tools.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=(0, 12))
        for txt, bgc, cmd in (
            ("📚 Open Saved Games & Stats", t["accent_blue"], self.open_game_library),
            ("📥 Import PGN...", t["btn_bg"], self.prompt_load_pgn),
            ("📤 Export Current PGN...", t["btn_bg"], self.export_pgn),
            ("📋 Load Position (FEN)...", t["btn_bg"], self.prompt_load_fen),
            ("🤖 External UCI Engine...", t["btn_bg"], self.open_uci_engine_dialog),
            ("ℹ About & Check Updates...", t["btn_bg"], self.show_about_and_updates),
        ):
            fg = "#FFFFFF" if bgc != t["btn_bg"] else t["text"]
            tk.Button(
                c_tools,
                text=txt,
                font=("Segoe UI", 9, "bold"),
                bg=bgc,
                fg=fg,
                relief="flat",
                bd=0,
                pady=6,
                cursor="hand2",
                command=cmd,
            ).pack(fill="x", pady=2)
