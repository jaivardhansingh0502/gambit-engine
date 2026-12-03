"""Modal dialogs for Gambit Chess: Library, Summary, LAN, External UCI, Drills & Coord Quiz."""

import json
import threading
import tkinter as tk
import urllib.request
import webbrowser
from tkinter import filedialog, messagebox

from ai import probe_uci_engine
from chess_utils import (
    APP_VERSION,
    GITHUB_RELEASES_URL,
    STANDARD_START_FEN,
    compute_player_stats,
    detect_opening_name,
    load_saved_games,
)
from drills import generate_coord_target
from lan_net import (
    DEFAULT_LAN_PORT,
    discover_lan_hosts,
    discover_room_relays,
    get_local_ip_addresses,
    is_link_local_ip,
    is_private_wifi_ip,
    list_http_rooms,
    list_serial_ports,
    parse_lan_address,
)
from mobile_server import InternetTunnelManager, start_mobile_server
from qr_utils import encode_qr_matrix
from themes import (
    BOARD_THEMES,
    GAME_MODE_LABELS,
    GAME_OVER_STATUSES,
    HUMAN_COLOR_BLACK,
    HUMAN_COLOR_WHITE,
    MODE_AIVAI,
    MODE_PUZZLE,
    MODE_PVAI,
    MODE_PVP,
    TIME_CONTROLS,
    format_status_text,
)


def _draw_qr_canvas(canvas, text, size_px=156):
    canvas.delete("all")
    canvas.configure(width=size_px, height=size_px, bg="#FFFFFF")
    if not text:
        return
    try:
        matrix = encode_qr_matrix(str(text))
    except Exception:
        return
    n = len(matrix)
    quiet = 2
    total = n + quiet * 2
    cell = max(2.0, size_px / total)
    offset = (size_px - cell * n) / 2.0
    for r, row in enumerate(matrix):
        y0 = offset + r * cell
        y1 = y0 + cell
        for c, bit in enumerate(row):
            if bit:
                x0 = offset + c * cell
                canvas.create_rectangle(x0, y0, x0 + cell, y1, fill="#0F172A", outline="")


def _center_modal(root, dialog):
    dialog.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - dialog.winfo_width()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - dialog.winfo_height()) // 2
    dialog.geometry(f"+{max(0, x)}+{max(0, y)}")


class UIDialogsMixin:
    """Provides extracted modal workflows for GambitUI."""

    def open_game_library(self):
        if self.engine_busy or self.animating or self.review_busy:
            return
        games = load_saved_games(self.games_path) if self.games_path else []
        stats = compute_player_stats(games)
        t = self.theme
        self._in_modal = True
        self._stop_clock()
        chosen_pgn = {"value": None}
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Saved Games & Player Stats")
            dialog.resizable(False, False)
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog,
                text="Game Library & Stats",
                font=("Segoe UI", 13, "bold"),
                fg=t["text"],
                bg=t["sidebar"],
                padx=20
            ).pack(pady=(14, 6))

            stats_card = tk.Frame(
                dialog, bg=t["card"], highlightthickness=1, highlightbackground=t["border"], padx=14, pady=8
            )
            stats_card.pack(fill="x", padx=20, pady=(0, 10))
            tk.Label(
                stats_card,
                text=(
                    f"Saved: {stats['total']}  |  "
                    f"PvAI W-D-L: {stats['wins']}-{stats['draws']}-{stats['losses']} ({stats['win_rate']:.1f}%)  |  "
                    f"Elo: {getattr(self, 'elo_rating', 1200)} (Peak {getattr(self, 'elo_peak', 1200)})\n"
                    f"Rush Best: {getattr(self, 'puzzle_rush_best', 0)}  |  "
                    f"Survival Best: {getattr(self, 'puzzle_survival_best', 0)}"
                ),
                font=("Segoe UI", 9, "bold"),
                fg=t["accent_soft"],
                bg=t["card"],
                justify="center",
            ).pack(fill="x")

            list_frame = tk.Frame(dialog, bg=t["list_bg"], highlightthickness=1, highlightbackground=t["border"])
            list_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))
            scroll = tk.Scrollbar(list_frame)
            scroll.pack(side="right", fill="y")
            listbox = tk.Listbox(
                list_frame,
                width=64,
                height=10,
                font=("Consolas", 9),
                bg=t["list_bg"],
                fg=t["text"],
                selectbackground=t["accent_blue"],
                selectforeground="#FFFFFF",
                bd=0,
                highlightthickness=0,
                yscrollcommand=scroll.set
            )
            listbox.pack(side="left", fill="both", expand=True, padx=6, pady=4)
            scroll.config(command=listbox.yview)

            if not games:
                listbox.insert(tk.END, "  No completed games saved yet. Finish a game to log it here.")
            else:
                for g in games:
                    ts = g.get("timestamp", "")
                    res = g.get("result", "*")
                    out = g.get("outcome", "")
                    op = g.get("opening", "Chess")
                    mc = g.get("moves_count", 0)
                    md = g.get("mode", "PvAI")
                    listbox.insert(tk.END, f"{ts} | {md:<4} | {res:<7} ({out:<4}) | {mc:>2} plies | {op}")

            btn_row = tk.Frame(dialog, bg=t["sidebar"], padx=20)
            btn_row.pack(fill="x", pady=(0, 14))

            def on_load_selected():
                sel = listbox.curselection()
                if not sel or not games:
                    return
                idx = sel[0]
                if 0 <= idx < len(games) and games[idx].get("pgn"):
                    chosen_pgn["value"] = games[idx]["pgn"]
                    dialog.destroy()

            tk.Button(
                btn_row,
                text="Load Selected Game",
                font=("Segoe UI", 10, "bold"),
                bg=t["accent_blue"],
                fg="#FFFFFF",
                relief="flat",
                bd=0,
                pady=6,
                padx=14,
                cursor="hand2",
                state="normal" if games else "disabled",
                command=on_load_selected
            ).pack(side="left", expand=True, fill="x", padx=(0, 4))

            tk.Button(
                btn_row,
                text="Close",
                font=("Segoe UI", 10),
                bg=t["btn_bg"],
                fg=t["text"],
                relief="flat",
                bd=0,
                pady=6,
                padx=14,
                cursor="hand2",
                command=dialog.destroy
            ).pack(side="left", padx=(4, 0))

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            _center_modal(self.root, dialog)
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False

        if chosen_pgn["value"]:
            self.load_pgn(chosen_pgn["value"])
        else:
            self._start_clock()

    def show_post_game_summary(self, force=False):
        if self.closing or (not force and not self.prompt_mode_on_start):
            return
        if self.game_status not in GAME_OVER_STATUSES:
            return
        headline, _ = format_status_text(
            self.game_status,
            self.white_turn,
            False,
            game_mode=self.game_mode,
            human_color=self.human_color,
        )
        opening = detect_opening_name(self.move_history, self.initial_fen)
        total_moves = (len(self.move_history) + 1) // 2
        t = self.theme
        self._in_modal = True
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Game Summary")
            dialog.resizable(False, False)
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog,
                text=f"🏆 {headline}",
                font=("Segoe UI", 13, "bold"),
                fg=t["accent_soft"],
                bg=t["sidebar"],
                padx=24
            ).pack(pady=(16, 4))

            info = tk.Frame(dialog, bg=t["card"], highlightthickness=1, highlightbackground=t["border"], padx=16, pady=10)
            info.pack(fill="x", padx=24, pady=(4, 12))
            tk.Label(
                info,
                text=f"Opening: {opening}",
                font=("Segoe UI", 10, "bold"),
                fg=t["text"],
                bg=t["card"],
            ).pack(anchor="w")
            tk.Label(
                info,
                text=f"Total Moves: {total_moves}  ({len(self.move_history)} plies)   ·   Mode: {GAME_MODE_LABELS.get(self.game_mode, self.game_mode)}",
                font=("Segoe UI", 9),
                fg=t["muted"],
                bg=t["card"],
            ).pack(anchor="w", pady=(3, 0))

            btns = tk.Frame(dialog, bg=t["sidebar"], padx=24)
            btns.pack(fill="x", pady=(0, 14))

            def do_review():
                dialog.destroy()
                if self.move_history:
                    self.review_game()

            def do_rematch(swap=False):
                dialog.destroy()
                new_color = (
                    (HUMAN_COLOR_BLACK if self.human_color == HUMAN_COLOR_WHITE else HUMAN_COLOR_WHITE)
                    if swap
                    else self.human_color
                )
                target_mode = MODE_PVAI if self.game_mode not in (MODE_PVAI, MODE_PVP, MODE_AIVAI) else self.game_mode
                self.new_game(mode=target_mode, human_color=new_color, time_control=self.time_control_name)

            tk.Button(
                btns, text="🔍 Review Game", font=("Segoe UI", 10, "bold"),
                bg=t["accent_blue"], fg="#FFFFFF", relief="flat", bd=0, pady=6, cursor="hand2",
                command=do_review, state="normal" if self.move_history else "disabled"
            ).pack(fill="x", pady=3)
            tk.Button(
                btns, text="⟳ Rematch", font=("Segoe UI", 10, "bold"),
                bg=t["accent_green"], fg="#FFFFFF", relief="flat", bd=0, pady=6, cursor="hand2",
                command=lambda: do_rematch(False)
            ).pack(fill="x", pady=3)
            if self.game_mode == MODE_PVAI:
                tk.Button(
                    btns, text="⇅ Swap Sides & Rematch", font=("Segoe UI", 10),
                    bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, pady=6, cursor="hand2",
                    command=lambda: do_rematch(True)
                ).pack(fill="x", pady=3)
            tk.Button(
                btns, text="Close", font=("Segoe UI", 9),
                bg=t["btn_bg"], fg=t["muted"], relief="flat", bd=0, pady=5, cursor="hand2",
                command=dialog.destroy
            ).pack(fill="x", pady=(6, 0))

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            _center_modal(self.root, dialog)
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False

    def open_uci_engine_dialog(self):
        if self.engine_busy or self.review_busy:
            return
        t = self.theme
        self._in_modal = True
        self._stop_clock()
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("External UCI Engine (Stockfish / Leela / etc.)")
            dialog.resizable(False, False)
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog,
                text="🤖 External UCI Engine",
                font=("Segoe UI", 13, "bold"),
                fg=t["text"],
                bg=t["sidebar"],
                padx=20,
            ).pack(pady=(14, 4))

            tk.Label(
                dialog,
                text="Connect any UCI executable (e.g. stockfish.exe) for PvAI, Hints, or Game Review.",
                font=("Segoe UI", 9),
                fg=t["muted"],
                bg=t["sidebar"],
                padx=20,
            ).pack(pady=(0, 8))

            card = tk.Frame(dialog, bg=t["card"], highlightthickness=1, highlightbackground=t["border"], padx=14, pady=10)
            card.pack(fill="x", padx=20, pady=(0, 10))

            path_var = tk.StringVar(value=getattr(self, "external_uci_path", ""))
            use_var = tk.BooleanVar(value=bool(getattr(self, "use_external_uci", False)))
            status_lbl = tk.Label(
                card,
                text=(
                    f"Configured: {getattr(self, 'external_uci_name', 'Built-in Gambit Engine')}"
                    if getattr(self, "external_uci_path", "")
                    else "Configured: Built-in Gambit C++ Engine"
                ),
                font=("Segoe UI", 9, "bold"),
                fg=t["accent_soft"],
                bg=t["card"],
            )
            status_lbl.pack(anchor="w", pady=(0, 6))

            entry_row = tk.Frame(card, bg=t["card"])
            entry_row.pack(fill="x", pady=(0, 6))
            path_entry = tk.Entry(
                entry_row, textvariable=path_var, width=42, font=("Consolas", 9),
                bg=t["list_bg"], fg=t["text"], insertbackground=t["text"], relief="flat", bd=5
            )
            path_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

            def browse_bin():
                selected = filedialog.askopenfilename(
                    parent=dialog,
                    title="Select UCI Chess Engine Binary",
                    filetypes=[("Executables", "*.exe *"), ("All Files", "*.*")],
                )
                if selected:
                    path_var.set(selected)

            tk.Button(
                entry_row, text="Browse...", font=("Segoe UI", 9, "bold"),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, padx=10, pady=4,
                cursor="hand2", command=browse_bin
            ).pack(side="right")

            tk.Checkbutton(
                card,
                text="Use External UCI Engine for AI turns, Multi-PV Hints & Review",
                variable=use_var,
                font=("Segoe UI", 9),
                fg=t["text"],
                bg=t["card"],
                activebackground=t["card"],
                activeforeground=t["text"],
                selectcolor=t["list_bg"],
                highlightthickness=0,
                bd=0,
            ).pack(anchor="w", pady=(2, 0))

            btn_row = tk.Frame(dialog, bg=t["sidebar"], padx=20)
            btn_row.pack(fill="x", pady=(0, 14))

            def test_and_save():
                candidate = path_var.get().strip()
                if not candidate:
                    self._configure_external_uci("", "", False)
                    dialog.destroy()
                    return
                res = probe_uci_engine(candidate, timeout=4.0)
                if not res["ok"]:
                    messagebox.showerror("UCI Probe Failed", res.get("error", "Invalid UCI binary."), parent=dialog)
                    return
                eng_name = res.get("name") or "External UCI"
                self._configure_external_uci(candidate, eng_name, bool(use_var.get()))
                status_lbl.config(text=f"Verified: {eng_name}")
                messagebox.showinfo("UCI Engine Ready", f"Connected cleanly:\n{eng_name}", parent=dialog)
                dialog.destroy()

            def reset_builtin():
                self._configure_external_uci("", "", False)
                dialog.destroy()

            tk.Button(
                btn_row, text="Verify & Save", font=("Segoe UI", 10, "bold"),
                bg=t["accent_blue"], fg="#FFFFFF", relief="flat", bd=0, pady=6, cursor="hand2",
                command=test_and_save
            ).pack(side="left", expand=True, fill="x", padx=(0, 4))
            tk.Button(
                btn_row, text="Built-in Only", font=("Segoe UI", 9),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, pady=6, padx=10, cursor="hand2",
                command=reset_builtin
            ).pack(side="left", padx=4)
            tk.Button(
                btn_row, text="Cancel", font=("Segoe UI", 9),
                bg=t["btn_bg"], fg=t["muted"], relief="flat", bd=0, pady=6, padx=10, cursor="hand2",
                command=dialog.destroy
            ).pack(side="left", padx=(4, 0))

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            _center_modal(self.root, dialog)
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False
            self._start_clock()

    def open_lan_dialog(self):
        if self.engine_busy or self.review_busy:
            return
        t = self.theme
        self._in_modal = True
        self._stop_clock()
        ips = get_local_ip_addresses()
        cable_ips = [ip for ip in ips if is_link_local_ip(ip)]
        wifi_ips = [ip for ip in ips if is_private_wifi_ip(ip)]
        other_ips = [ip for ip in ips if not is_link_local_ip(ip) and not is_private_wifi_ip(ip)]
        ip_summary = []
        if wifi_ips:
            ip_summary.append(f"📶 Wi-Fi/Hotspot: {', '.join(wifi_ips[:2])}")
        if cable_ips:
            ip_summary.append(f"⚡ USB4/TB Cable: {cable_ips[0]}")
        if not ip_summary and other_ips:
            ip_summary.append(f"IP: {other_ips[0]}")
        if not ip_summary:
            ip_summary.append("127.0.0.1")

        serial_ports = list_serial_ports()
        discovered_peers = []

        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Wi-Fi / Hotspot & Direct Cable 1v1")
            dialog.resizable(False, False)
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog, text="📶 Wi-Fi / Hotspot & Cable 1v1", font=("Segoe UI", 13, "bold"),
                fg=t["text"], bg=t["sidebar"], padx=20
            ).pack(pady=(12, 2))

            tk.Label(
                dialog,
                text=(
                    "Play Laptop ↔ Laptop on Wi-Fi/Hotspot/Cable, or PC ↔ Phone / Online via Room Code.\n"
                    "Supports in-game Chat, Takeback, Clocks, Rematch & live Ping (ms)."
                ),
                font=("Segoe UI", 8), fg=t["muted"], bg=t["sidebar"], justify="center", padx=18
            ).pack(pady=(0, 8))

            # Shared identity & match setup bar
            meta_row = tk.Frame(dialog, bg=t["sidebar"], padx=20)
            meta_row.pack(fill="x", pady=(0, 8))
            tk.Label(meta_row, text="Your Name:", font=("Segoe UI", 9, "bold"), fg=t["text"], bg=t["sidebar"]).pack(side="left")
            nick_var = tk.StringVar(value=getattr(self, "player_name", "Player") or "Player")
            tk.Entry(
                meta_row, textvariable=nick_var, width=14, font=("Segoe UI", 9),
                bg=t["list_bg"], fg=t["text"], insertbackground=t["text"], relief="flat", bd=4
            ).pack(side="left", padx=(6, 12))
            tk.Label(meta_row, text="Clock:", font=("Segoe UI", 9, "bold"), fg=t["text"], bg=t["sidebar"]).pack(side="left")
            tc_choices = list(TIME_CONTROLS.keys())
            lan_tc_var = tk.StringVar(value=self.time_control_name if self.time_control_name in tc_choices else tc_choices[0])
            tc_menu = tk.OptionMenu(meta_row, lan_tc_var, *tc_choices)
            tc_menu.config(font=("Segoe UI", 8), bg=t["btn_bg"], fg=t["text"], highlightthickness=0, bd=0)
            tc_menu.pack(side="left", padx=(6, 0), fill="x", expand=True)

            # Mode tabs inside modal
            tab_row = tk.Frame(dialog, bg=t["sidebar"], padx=20)
            tab_row.pack(fill="x", pady=(0, 8))
            tab_direct_frame = tk.Frame(dialog, bg=t["sidebar"])
            tab_room_frame = tk.Frame(dialog, bg=t["sidebar"])

            tab_direct_btn = tk.Button(tab_row, text="📶 Laptop ↔ Laptop (Wi-Fi / Cable)", font=("Segoe UI", 9, "bold"), relief="flat", bd=0, pady=5, cursor="hand2")
            tab_room_btn = tk.Button(tab_row, text="🌍 PC ↔ Phone / Online Room", font=("Segoe UI", 9, "bold"), relief="flat", bd=0, pady=5, cursor="hand2")
            tab_direct_btn.pack(side="left", fill="x", expand=True, padx=(0, 3))
            tab_room_btn.pack(side="left", fill="x", expand=True, padx=(3, 0))

            def show_tab(kind):
                if kind == "room":
                    tab_direct_frame.pack_forget()
                    tab_room_frame.pack(fill="x")
                    tab_direct_btn.config(bg=t["btn_bg"], fg=t["muted"])
                    tab_room_btn.config(bg=t["accent_blue"], fg="#FFFFFF")
                else:
                    tab_room_frame.pack_forget()
                    tab_direct_frame.pack(fill="x")
                    tab_direct_btn.config(bg=t["accent_blue"], fg="#FFFFFF")
                    tab_room_btn.config(bg=t["btn_bg"], fg=t["muted"])
                dialog.update_idletasks()

            tab_direct_btn.config(command=lambda: show_tab("direct"))
            tab_room_btn.config(command=lambda: show_tab("room"))

            # ---------- TAB 1: DIRECT WI-FI / HOTSPOT / CABLE ----------
            host_card = tk.Frame(tab_direct_frame, bg=t["card"], highlightthickness=1, highlightbackground=t["border"], padx=14, pady=8)
            host_card.pack(fill="x", padx=20, pady=(0, 8))
            host_hdr = tk.Frame(host_card, bg=t["card"])
            host_hdr.pack(fill="x")
            tk.Label(
                host_hdr, text="Host Game (Wi-Fi / Hotspot / LAN / Cable)", font=("Segoe UI", 10, "bold"),
                fg=t["accent_soft"], bg=t["card"]
            ).pack(side="left")

            port_var = tk.StringVar(value=str(DEFAULT_LAN_PORT))

            def copy_host_addr():
                primary_ip = (wifi_ips[0] if wifi_ips else (cable_ips[0] if cable_ips else "127.0.0.1"))
                addr_txt = f"{primary_ip}:{port_var.get().strip() or DEFAULT_LAN_PORT}"
                self.root.clipboard_clear()
                self.root.clipboard_append(addr_txt)
                self.mode_label.config(text=f"Copied Host Address: {addr_txt}")

            tk.Button(
                host_hdr, text="📋 Copy IP:Port", font=("Segoe UI", 8, "bold"),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, padx=7, pady=2,
                cursor="hand2", command=copy_host_addr
            ).pack(side="right")

            tk.Label(
                host_card, text="   ·   ".join(ip_summary), font=("Consolas", 9),
                fg=t["muted"], bg=t["card"]
            ).pack(anchor="w", pady=(2, 6))

            h_row = tk.Frame(host_card, bg=t["card"])
            h_row.pack(fill="x")
            tk.Label(h_row, text="Port:", font=("Segoe UI", 9), fg=t["text"], bg=t["card"]).pack(side="left")
            tk.Entry(h_row, textvariable=port_var, width=7, font=("Consolas", 9), bg=t["list_bg"], fg=t["text"], relief="flat", bd=4).pack(side="left", padx=(6, 10))
            host_side_var = tk.StringVar(value="White")
            tk.OptionMenu(h_row, host_side_var, "White", "Black", "Random").pack(side="left", padx=(0, 6))
            host_960_var = tk.BooleanVar(value=False)
            tk.Checkbutton(
                h_row, text="Chess960", variable=host_960_var, font=("Segoe UI", 8, "bold"),
                fg=t["text"], bg=t["card"], selectcolor=t["list_bg"], highlightthickness=0, bd=0
            ).pack(side="left")

            def do_host():
                try:
                    p = int(port_var.get().strip())
                except ValueError:
                    messagebox.showerror("Invalid Port", "Port must be a number (1..65535).", parent=dialog)
                    return
                dialog.destroy()
                self.start_lan_host(
                    port=p,
                    host_side=host_side_var.get(),
                    time_control=lan_tc_var.get(),
                    chess960=bool(host_960_var.get()),
                    player_name=nick_var.get(),
                )

            tk.Button(
                host_card, text="Start Hosting & Broadcast Presence", font=("Segoe UI", 9, "bold"),
                bg=t["accent_blue"], fg="#FFFFFF", relief="flat", bd=0, pady=6, cursor="hand2",
                command=do_host
            ).pack(fill="x", pady=(6, 0))

            # Join / Auto-Discovery panel
            join_card = tk.Frame(tab_direct_frame, bg=t["card"], highlightthickness=1, highlightbackground=t["border"], padx=14, pady=8)
            join_card.pack(fill="x", padx=20, pady=(0, 8))
            j_hdr = tk.Frame(join_card, bg=t["card"])
            j_hdr.pack(fill="x")
            tk.Label(
                j_hdr, text="Join Hosted Game (Auto-Scan or IP)", font=("Segoe UI", 10, "bold"),
                fg=t["accent_soft"], bg=t["card"]
            ).pack(side="left")

            peer_list = tk.Listbox(
                join_card, height=3, font=("Consolas", 9),
                bg=t["list_bg"], fg=t["text"], selectbackground=t["accent_blue"],
                selectforeground="#FFFFFF", bd=0, highlightthickness=1, highlightbackground=t["border"]
            )
            peer_list.pack(fill="x", pady=(6, 6))
            peer_list.insert(tk.END, "  Scanning Wi-Fi / Hotspot / Cable...")

            default_connect = f"{(wifi_ips[0] if wifi_ips else (cable_ips[0] if cable_ips else '127.0.0.1'))}:{DEFAULT_LAN_PORT}"
            addr_var = tk.StringVar(value=default_connect)
            selected_peer_info = {"peer": None}

            def on_select_peer(_evt=None):
                sel = peer_list.curselection()
                if sel and sel[0] < len(discovered_peers):
                    item = discovered_peers[sel[0]]
                    selected_peer_info["peer"] = item
                    addr_var.set(f"{item['ip']}:{item['port']}")

            peer_list.bind("<<ListboxSelect>>", on_select_peer)

            def run_scan():
                if not dialog.winfo_exists():
                    return
                peer_list.delete(0, tk.END)
                peer_list.insert(tk.END, "  Scanning Wi-Fi / Hotspot / Cable...")

                def _worker():
                    peers = discover_lan_hosts(timeout=0.9)
                    if not dialog.winfo_exists():
                        return

                    def _apply():
                        discovered_peers.clear()
                        discovered_peers.extend(peers)
                        selected_peer_info["peer"] = peers[0] if peers else None
                        peer_list.delete(0, tk.END)
                        if not peers:
                            peer_list.insert(tk.END, "  No host auto-discovered yet — type IP:Port below or retry Scan.")
                        else:
                            for idx, peer in enumerate(peers):
                                pkind = peer.get("kind", "tcp")
                                if pkind in ("mobile", "pc_mobile_relay"):
                                    tag = "📱 Phone/Room"
                                elif peer["link_local"]:
                                    tag = "⚡ Cable"
                                else:
                                    tag = "📶 Laptop"
                                mode_tag = " [960]" if peer.get("chess960") else ""
                                peer_list.insert(tk.END, f" {tag}{mode_tag} | {peer['host_name']} ({peer['ip']}:{peer['port']})")
                            addr_var.set(f"{peers[0]['ip']}:{peers[0]['port']}")

                    dialog.after(0, _apply)

                threading.Thread(target=_worker, daemon=True).start()

            tk.Button(
                j_hdr, text="🔍 Scan Wi-Fi / Cable", font=("Segoe UI", 8, "bold"),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, padx=8, pady=2,
                cursor="hand2", command=run_scan
            ).pack(side="right")

            tk.Entry(
                join_card, textvariable=addr_var, width=34, font=("Consolas", 10),
                bg=t["list_bg"], fg=t["text"], insertbackground=t["text"], relief="flat", bd=5
            ).pack(fill="x", pady=(0, 6))

            def do_join():
                try:
                    h, p = parse_lan_address(addr_var.get())
                except ValueError as exc:
                    messagebox.showerror("Invalid Address", str(exc), parent=dialog)
                    return

                sel_p = selected_peer_info.get("peer")
                if (
                    sel_p
                    and sel_p.get("ip") == h
                    and int(sel_p.get("port", 0)) == p
                    and sel_p.get("kind") in ("mobile", "pc_mobile_relay")
                ):
                    http_url = f"http://{h}:{p}"
                    relay_url_var.set(http_url)
                    try:
                        rms = list_http_rooms(http_url, timeout=2.5)
                    except Exception:
                        rms = sel_p.get("rooms") or []
                    if rms:
                        code = rms[0].get("code", "")
                        if code:
                            dialog.destroy()
                            self.join_http_room_game(http_url, code, player_name=nick_var.get())
                            return
                    show_tab("room")
                    refresh_rooms()
                    messagebox.showinfo("Phone Host Found", f"Connected to {http_url}. Ask the phone host to tap 'Create Room' or click Scan Rooms.", parent=dialog)
                    return

                dialog.destroy()
                self.join_lan_game(h, p, player_name=nick_var.get())

            tk.Button(
                join_card, text="Connect & Play", font=("Segoe UI", 9, "bold"),
                bg=t["accent_green"], fg="#FFFFFF", relief="flat", bd=0, pady=6, cursor="hand2",
                command=do_join
            ).pack(fill="x")

            # Serial / USB-C COM Bridge panel
            ser_card = tk.Frame(tab_direct_frame, bg=t["card"], highlightthickness=1, highlightbackground=t["border"], padx=14, pady=8)
            ser_card.pack(fill="x", padx=20, pady=(0, 8))
            tk.Label(
                ser_card, text="USB-C Serial / UART Bridge (COM Port)", font=("Segoe UI", 9, "bold"),
                fg=t["accent_soft"], bg=t["card"]
            ).pack(anchor="w")

            ser_row = tk.Frame(ser_card, bg=t["card"])
            ser_row.pack(fill="x", pady=(4, 0))
            port_choices = serial_ports or ["No COM ports detected"]
            ser_var = tk.StringVar(value=port_choices[0])
            ser_menu = tk.OptionMenu(ser_row, ser_var, *port_choices)
            ser_menu.config(font=("Consolas", 8), bg=t["btn_bg"], fg=t["text"], highlightthickness=0, bd=0)
            ser_menu.pack(side="left", fill="x", expand=True, padx=(0, 4))

            def refresh_com():
                ports_now = list_serial_ports() or ["No COM ports detected"]
                menu = ser_menu["menu"]
                menu.delete(0, tk.END)
                for p in ports_now:
                    menu.add_command(label=p, command=lambda val=p: ser_var.set(val))
                ser_var.set(ports_now[0])

            def do_ser(as_host):
                chosen_p = ser_var.get().strip()
                if not chosen_p or chosen_p.startswith("No COM"):
                    messagebox.showinfo("No COM Port", "Plug in a USB-C Serial / UART bridge adapter first, then click Refresh.", parent=dialog)
                    return
                dialog.destroy()
                if as_host:
                    self.start_serial_host(
                        chosen_p,
                        host_side=host_side_var.get(),
                        time_control=lan_tc_var.get(),
                        chess960=bool(host_960_var.get()),
                        player_name=nick_var.get(),
                    )
                else:
                    self.join_serial_game(chosen_p, player_name=nick_var.get())

            tk.Button(
                ser_row, text="⟳", font=("Segoe UI", 8, "bold"),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, padx=6, pady=3, cursor="hand2",
                command=refresh_com
            ).pack(side="left", padx=2)
            tk.Button(
                ser_row, text="Host COM", font=("Segoe UI", 8, "bold"),
                bg=t["accent_blue"], fg="#FFFFFF", relief="flat", bd=0, padx=8, pady=3, cursor="hand2",
                command=lambda: do_ser(True)
            ).pack(side="left", padx=2)
            tk.Button(
                ser_row, text="Join COM", font=("Segoe UI", 8, "bold"),
                bg=t["accent_green"], fg="#FFFFFF", relief="flat", bd=0, padx=8, pady=3, cursor="hand2",
                command=lambda: do_ser(False)
            ).pack(side="left", padx=(2, 0))

            # ---------- TAB 2: CROSS-DEVICE (PC <-> PHONE / ONLINE ROOM) ----------
            room_card = tk.Frame(tab_room_frame, bg=t["card"], highlightthickness=1, highlightbackground=t["border"], padx=14, pady=10)
            room_card.pack(fill="x", padx=20, pady=(0, 8))
            tk.Label(
                room_card, text="Play Desktop ↔ Phone or Online via Room Server", font=("Segoe UI", 10, "bold"),
                fg=t["accent_soft"], bg=t["card"]
            ).pack(anchor="w")
            tk.Label(
                room_card,
                text=(
                    "Leave URL blank/local to host right from this PC on Wi-Fi/Hotspot.\n"
                    "For different networks/cities, paste your shared https:// tunnel or relay URL."
                ),
                font=("Segoe UI", 8), fg=t["muted"], bg=t["card"], justify="left"
            ).pack(anchor="w", pady=(2, 6))

            default_relay = getattr(self, "relay_server_url", "") or (
                f"http://127.0.0.1:{getattr(self, '_mobile_port', 8080)}"
            )
            relay_url_var = tk.StringVar(value=default_relay)
            tk.Label(room_card, text="Relay Server URL:", font=("Segoe UI", 8, "bold"), fg=t["text"], bg=t["card"]).pack(anchor="w")
            tk.Entry(
                room_card, textvariable=relay_url_var, font=("Consolas", 9),
                bg=t["list_bg"], fg=t["text"], insertbackground=t["text"], relief="flat", bd=5
            ).pack(fill="x", pady=(2, 8))

            hosted_room_state = {"code": "", "share_url": ""}
            qr_share_box = tk.Frame(
                room_card, bg=t["list_bg"], highlightbackground=t["border"], highlightthickness=1, padx=8, pady=6
            )
            qr_canvas = tk.Canvas(qr_share_box, width=124, height=124, bg="#FFFFFF", highlightthickness=0)
            qr_canvas.pack(side="left", padx=(0, 10))
            qr_info_col = tk.Frame(qr_share_box, bg=t["list_bg"])
            qr_info_col.pack(side="left", fill="both", expand=True)
            qr_title_lbl = tk.Label(
                qr_info_col, text="Scan QR or Open Link", font=("Segoe UI", 9, "bold"),
                fg=t["accent_soft"], bg=t["list_bg"], anchor="w"
            )
            qr_title_lbl.pack(fill="x")
            qr_url_var = tk.StringVar(value="")
            tk.Entry(
                qr_info_col, textvariable=qr_url_var, state="readonly", font=("Consolas", 8),
                readonlybackground=t["card"], fg=t["text"], relief="flat", bd=4
            ).pack(fill="x", pady=(4, 6))

            def show_qr_invite(target_link, headline="Scan QR on Phone"):
                qr_title_lbl.config(text=headline)
                qr_url_var.set(target_link)
                _draw_qr_canvas(qr_canvas, target_link, size_px=124)
                if not qr_share_box.winfo_ismapped():
                    qr_share_box.pack(fill="x", pady=(0, 8))
                    _center_modal(self.root, dialog)

            def copy_qr_invite():
                link = qr_url_var.get().strip()
                if link:
                    self.root.clipboard_clear()
                    self.root.clipboard_append(link)
                    self.status_label.config(text=f"Copied invite: {link}")

            qr_btn_row = tk.Frame(qr_info_col, bg=t["list_bg"])
            qr_btn_row.pack(fill="x")
            tk.Button(
                qr_btn_row, text="📋 Copy Link", font=("Segoe UI", 8, "bold"),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, padx=8, pady=4,
                cursor="hand2", command=copy_qr_invite
            ).pack(side="left")
            tk.Button(
                qr_btn_row, text="✓ Play on Board", font=("Segoe UI", 8, "bold"),
                bg=t["accent_green"], fg="#FFFFFF", relief="flat", bd=0, padx=8, pady=4,
                cursor="hand2", command=dialog.destroy
            ).pack(side="right")

            def do_host_room():
                res = self.start_http_room_host(
                    base_url=relay_url_var.get(),
                    host_side=host_side_var.get(),
                    time_control=lan_tc_var.get(),
                    chess960=bool(host_960_var.get()),
                    player_name=nick_var.get(),
                )
                if res:
                    info, share_url = res
                    hosted_room_state["code"] = info["code"]
                    hosted_room_state["share_url"] = share_url
                    room_code_var.set(info["code"])
                    invite = f"{share_url.rstrip('/')}/?room={info['code']}"
                    show_qr_invite(invite, headline=f"Room {info['code']} ({info['hostColor']}) — Scan QR")

            def do_go_online():
                mgr = getattr(self, "_tunnel_mgr", None)
                if mgr is None:
                    mgr = InternetTunnelManager()
                    self._tunnel_mgr = mgr
                if mgr.is_running() and mgr.public_url:
                    pub = mgr.public_url.rstrip("/")
                    code = hosted_room_state["code"] or room_code_var.get().strip().upper()
                    invite = f"{pub}/?room={code}" if code else pub
                    relay_url_var.set(pub)
                    show_qr_invite(invite, headline=f"🌍 Worldwide Live{f' · Room {code}' if code else ''}")
                    return

                if not getattr(self, "_mobile_server", None):
                    try:
                        srv, port, _ = start_mobile_server(port=8080)
                    except OSError:
                        srv, port, _ = start_mobile_server(port=0)
                    self._mobile_server = srv
                    self._mobile_port = port

                go_online_btn.config(state="disabled", text="⏳ Opening Internet Tunnel...")

                def on_url(pub_url):
                    if not dialog.winfo_exists():
                        return
                    def _apply():
                        pub = pub_url.rstrip("/")
                        relay_url_var.set(pub)
                        code = hosted_room_state["code"] or room_code_var.get().strip().upper()
                        invite = f"{pub}/?room={code}" if code else pub
                        go_online_btn.config(state="normal", text="🌍 Worldwide Live (Copy/Refresh)")
                        show_qr_invite(invite, headline=f"🌍 Worldwide Live{f' · Room {code}' if code else ''}")
                    dialog.after(0, _apply)

                def on_err(err_msg):
                    if not dialog.winfo_exists():
                        return
                    def _apply():
                        go_online_btn.config(state="normal", text="🌍 Go Online (Public Link + QR)")
                        messagebox.showwarning("Go Online", err_msg, parent=dialog)
                    dialog.after(0, _apply)

                mgr.start(self._mobile_port, on_url=on_url, on_error=on_err)

            host_action_row = tk.Frame(room_card, bg=t["card"])
            host_action_row.pack(fill="x", pady=(0, 8))
            tk.Button(
                host_action_row, text="🏠 Host Cross-Play Room", font=("Segoe UI", 9, "bold"),
                bg=t["accent_blue"], fg="#FFFFFF", relief="flat", bd=0, pady=6, padx=10, cursor="hand2",
                command=do_host_room
            ).pack(side="left", fill="x", expand=True, padx=(0, 6))
            go_online_btn = tk.Button(
                host_action_row, text="🌍 Go Online (Public Link + QR)", font=("Segoe UI", 9, "bold"),
                bg="#0D9488", fg="#FFFFFF", relief="flat", bd=0, pady=6, padx=10, cursor="hand2",
                command=do_go_online
            )
            go_online_btn.pack(side="left", fill="x", expand=True)

            rm_hdr = tk.Frame(room_card, bg=t["card"])
            rm_hdr.pack(fill="x")
            tk.Label(rm_hdr, text="Active Rooms / Join by Code:", font=("Segoe UI", 9, "bold"), fg=t["accent_soft"], bg=t["card"]).pack(side="left")

            room_list = tk.Listbox(
                room_card, height=3, font=("Consolas", 9),
                bg=t["list_bg"], fg=t["text"], selectbackground=t["accent_blue"],
                selectforeground="#FFFFFF", bd=0, highlightthickness=1, highlightbackground=t["border"]
            )
            room_list.pack(fill="x", pady=(4, 6))
            room_items = []
            room_code_var = tk.StringVar()

            def refresh_rooms():
                room_list.delete(0, tk.END)
                room_list.insert(tk.END, "  Scanning Phone Hotspots & Room Relays...")

                def _w():
                    bases = []
                    typed_base = (relay_url_var.get() or "").strip()
                    if typed_base:
                        bases.append((typed_base, "Configured"))
                    if getattr(self, "_mobile_port", None):
                        local_b = f"http://127.0.0.1:{self._mobile_port}"
                        if all(b[0] != local_b for b in bases):
                            bases.append((local_b, "This PC"))
                    try:
                        for rel in discover_room_relays(timeout=0.75):
                            u = rel.get("url", "")
                            if u and all(b[0] != u for b in bases):
                                bases.append((u, rel.get("host") or u))
                    except Exception:
                        pass

                    items = []
                    first_live_url = None
                    for base_u, host_lbl in bases:
                        try:
                            rms = list_http_rooms(base_u, timeout=1.5)
                            if first_live_url is None and base_u != typed_base:
                                first_live_url = base_u
                            for rm in rms:
                                items.append({**rm, "relay_url": base_u, "relay_host": host_lbl})
                        except Exception:
                            pass

                    if not dialog.winfo_exists():
                        return

                    def _apply():
                        room_items.clear()
                        room_items.extend(items)
                        room_list.delete(0, tk.END)
                        if not items:
                            if first_live_url and not typed_base:
                                relay_url_var.set(first_live_url)
                            room_list.insert(tk.END, "  No open rooms yet — Host one above or type code below.")
                        else:
                            for rm in items:
                                st_tag = "In Game" if rm.get("guestJoined") else "Open"
                                room_list.insert(
                                    tk.END,
                                    f" [{rm['code']}] {rm['hostName']} ({rm['timeControl']}) @ {rm['relay_host']} - {st_tag}"
                                )
                            room_code_var.set(items[0]["code"])
                            relay_url_var.set(items[0]["relay_url"])

                    dialog.after(0, _apply)

                threading.Thread(target=_w, daemon=True).start()

            def on_select_room(_ev=None):
                sel = room_list.curselection()
                if sel and sel[0] < len(room_items):
                    chosen_rm = room_items[sel[0]]
                    room_code_var.set(chosen_rm["code"])
                    if chosen_rm.get("relay_url"):
                        relay_url_var.set(chosen_rm["relay_url"])

            tab_room_btn.config(command=lambda: (show_tab("room"), refresh_rooms()))

            room_list.bind("<<ListboxSelect>>", on_select_room)
            tk.Button(
                rm_hdr, text="⟳ Scan Rooms", font=("Segoe UI", 8, "bold"),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, padx=8, pady=2,
                cursor="hand2", command=refresh_rooms
            ).pack(side="right")

            rm_join_row = tk.Frame(room_card, bg=t["card"])
            rm_join_row.pack(fill="x", pady=(0, 6))
            tk.Entry(
                rm_join_row, textvariable=room_code_var, width=10, font=("Consolas", 11, "bold"),
                bg=t["list_bg"], fg=t["text"], insertbackground=t["text"], relief="flat", bd=5
            ).pack(side="left", padx=(0, 6))

            def do_join_room():
                code = room_code_var.get().strip().upper()
                if not code:
                    messagebox.showinfo("Room Code Needed", "Enter or select a Room Code first.", parent=dialog)
                    return
                url = relay_url_var.get().strip()
                dialog.destroy()
                self.join_http_room_game(url, code, player_name=nick_var.get())

            tk.Button(
                rm_join_row, text="🔗 Join Room & Play", font=("Segoe UI", 9, "bold"),
                bg=t["accent_green"], fg="#FFFFFF", relief="flat", bd=0, pady=6, cursor="hand2",
                command=do_join_room
            ).pack(side="left", fill="x", expand=True)

            tk.Label(
                tab_room_frame,
                text="Internet Tip: Run `ssh -R 80:localhost:8080 nokey@localhost.run` in PowerShell for an instant https:// link!",
                font=("Segoe UI", 8), fg=t["muted"], bg=t["sidebar"], padx=20
            ).pack(pady=(0, 6))

            show_tab("direct")

            tk.Button(
                dialog, text="Close", font=("Segoe UI", 9),
                bg=t["btn_bg"], fg=t["muted"], relief="flat", bd=0, pady=5, cursor="hand2",
                command=dialog.destroy
            ).pack(fill="x", padx=20, pady=(0, 12))

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            _center_modal(self.root, dialog)
            dialog.after(120, run_scan)
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False
            self._start_clock()

    def open_drill_picker_dialog(self):
        if self.engine_busy or self.review_busy:
            return
        t = self.theme
        self._in_modal = True
        self._stop_clock()
        selected_cat = {"value": None}
        launch_coord = {"go": False}
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Training Decks & Speed Drills")
            dialog.resizable(False, False)
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog, text="🎓 Chess Training Suite", font=("Segoe UI", 13, "bold"),
                fg=t["text"], bg=t["sidebar"], padx=24
            ).pack(pady=(14, 4))
            tk.Label(
                dialog,
                text=(
                    f"Solved: {self.puzzle_solved}  ·  Current Streak: {self.puzzle_streak}  ·  "
                    f"Best: {self.puzzle_best_streak}"
                ),
                font=("Segoe UI", 9, "bold"),
                fg=t["accent_soft"], bg=t["sidebar"], padx=24
            ).pack(pady=(0, 10))

            btns = tk.Frame(dialog, bg=t["sidebar"], padx=24)
            btns.pack(fill="x", pady=(0, 14))

            def pick(cat):
                selected_cat["value"] = cat
                dialog.destroy()

            def go_coord():
                launch_coord["go"] = True
                dialog.destroy()

            for cat, desc, bgc in (
                ("Tactics", "🧩 Tactics Puzzles (24 Curated Mates & Forks)", "#D97706"),
                ("Puzzle Rush", f"🔥 Puzzle Rush (3-Min Speed · Best: {getattr(self, 'puzzle_rush_best', 0)})", "#DC2626"),
                ("Survival", f"❤️ Puzzle Survival (3 Lives · Best: {getattr(self, 'puzzle_survival_best', 0)})", "#7C3AED"),
                ("Endgames", "👑 Endgame Drills (Lucena / Ladder / Promotion)", t["accent_blue"]),
                ("Openings", "📖 Opening Repertoire Trainer (White & Black)", t["accent_green"]),
            ):
                tk.Button(
                    btns, text=desc, font=("Segoe UI", 10, "bold"),
                    bg=bgc, fg="#FFFFFF", relief="flat", bd=0, pady=8, padx=14,
                    cursor="hand2", command=lambda c=cat: pick(c)
                ).pack(fill="x", pady=4)

            tk.Button(
                btns, text="🎯 Coordinate Speed Drill (60s Square Vision)",
                font=("Segoe UI", 10, "bold"), bg=t["btn_bg"], fg=t["text"],
                relief="flat", bd=0, pady=8, cursor="hand2", command=go_coord
            ).pack(fill="x", pady=4)

            tk.Button(
                btns, text="Cancel", font=("Segoe UI", 9),
                bg=t["btn_bg"], fg=t["muted"], relief="flat", bd=0, pady=5,
                cursor="hand2", command=dialog.destroy
            ).pack(fill="x", pady=(6, 0))

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            _center_modal(self.root, dialog)
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False

        if launch_coord["go"]:
            self.open_coordinate_trainer()
        elif selected_cat["value"]:
            self.start_puzzle(index=0, category=selected_cat["value"])
        else:
            self._start_clock()

    def open_coordinate_trainer(self):
        t = self.theme
        pal = BOARD_THEMES.get(self.board_theme_name, BOARD_THEMES["Classic Green"])
        self._in_modal = True
        self._stop_clock()
        timer_id = {"id": None}
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("Coordinate Speed Drill (60s)")
            dialog.resizable(False, False)
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            state = {
                "target": generate_coord_target(),
                "hits": 0,
                "attempts": 0,
                "remaining": 60,
                "active": True,
            }

            hdr = tk.Label(
                dialog,
                text=f"Find square: {state['target'].upper()}   |   Score: 0/0   |   60s",
                font=("Segoe UI", 12, "bold"),
                fg=t["accent_soft"],
                bg=t["sidebar"],
                pady=10,
            )
            hdr.pack(fill="x")

            board_px = 360
            sq_px = board_px / 8.0
            cv = tk.Canvas(dialog, width=board_px, height=board_px, highlightthickness=2, highlightbackground=t["border"])
            cv.pack(padx=18, pady=(0, 10))

            for r in range(8):
                for c in range(8):
                    fill = pal["light"] if (r + c) % 2 == 0 else pal["dark"]
                    cv.create_rectangle(c * sq_px, r * sq_px, (c + 1) * sq_px, (r + 1) * sq_px, fill=fill, outline="")

            def refresh_hdr():
                hdr.config(
                    text=f"Find square: {state['target'].upper()}   |   Score: {state['hits']}/{state['attempts']}   |   {state['remaining']}s"
                )

            def on_sq_click(event):
                if not state["active"]:
                    return
                c = max(0, min(7, int(event.x / sq_px)))
                r = max(0, min(7, int(event.y / sq_px)))
                clicked = f"{chr(ord('a') + c)}{8 - r}"
                state["attempts"] += 1
                ok = (clicked == state["target"])
                if ok:
                    state["hits"] += 1
                    state["target"] = generate_coord_target(prev_square=state["target"])
                cv.delete("flash")
                cv.create_rectangle(
                    c * sq_px + 2, r * sq_px + 2, (c + 1) * sq_px - 2, (r + 1) * sq_px - 2,
                    outline="#22C55E" if ok else "#EF4444", width=4, tags="flash"
                )
                refresh_hdr()

            cv.bind("<Button-1>", on_sq_click)

            def tick():
                if not dialog.winfo_exists():
                    return
                state["remaining"] -= 1
                if state["remaining"] <= 0:
                    state["active"] = False
                    acc = (100.0 * state["hits"] / state["attempts"]) if state["attempts"] else 0.0
                    hdr.config(
                        text=f"Time Up!  {state['hits']}/{state['attempts']} correct ({acc:.0f}%)",
                        fg=t["headline_white"],
                    )
                    return
                refresh_hdr()
                timer_id["id"] = dialog.after(1000, tick)

            timer_id["id"] = dialog.after(1000, tick)

            tk.Button(
                dialog, text="Close", font=("Segoe UI", 9, "bold"),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, pady=6, cursor="hand2",
                command=dialog.destroy
            ).pack(fill="x", padx=18, pady=(0, 12))

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            _center_modal(self.root, dialog)
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            if timer_id["id"] is not None:
                try:
                    dialog.after_cancel(timer_id["id"])
                except Exception:
                    pass
            self._in_modal = False
            self._start_clock()

    def show_about_and_updates(self):
        t = self.theme
        self._in_modal = True
        try:
            dialog = tk.Toplevel(self.root)
            dialog.title("About Gambit Chess & Updates")
            dialog.resizable(False, False)
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()

            tk.Label(
                dialog, text=f"♟ Gambit Chess v{APP_VERSION}", font=("Segoe UI", 14, "bold"),
                fg=t["text"], bg=t["sidebar"], padx=24
            ).pack(pady=(16, 4))

            status_lbl = tk.Label(
                dialog,
                text="C++17 Negamax/PVS/NMP/LMR/TT/Multi-PV Engine + Desktop GUI\nChecking GitHub Releases...",
                font=("Segoe UI", 9),
                fg=t["muted"], bg=t["sidebar"], justify="center", padx=24
            )
            status_lbl.pack(pady=(0, 12))

            def check_worker():
                msg = f"Local Version: v{APP_VERSION} (GitHub Releases ready)"
                try:
                    req = urllib.request.Request(
                        "https://api.github.com/repos/jaivardhansingh0502/gambit-engine/releases/latest",
                        headers={"User-Agent": "GambitChess"},
                    )
                    with urllib.request.urlopen(req, timeout=3.5) as resp:
                        data = json.loads(resp.read().decode("utf-8", errors="replace"))
                        tag = data.get("tag_name") or ""
                        if tag:
                            msg = f"Local: v{APP_VERSION}   |   Latest GitHub Release: {tag}"
                except Exception:
                    pass
                if dialog.winfo_exists():
                    dialog.after(0, lambda m=msg: status_lbl.config(text=m, fg=t["accent_soft"]))

            threading.Thread(target=check_worker, daemon=True).start()

            btns = tk.Frame(dialog, bg=t["sidebar"], padx=24)
            btns.pack(fill="x", pady=(0, 14))
            tk.Button(
                btns, text="Open Releases Download Page", font=("Segoe UI", 10, "bold"),
                bg=t["accent_blue"], fg="#FFFFFF", relief="flat", bd=0, pady=6, cursor="hand2",
                command=lambda: webbrowser.open(GITHUB_RELEASES_URL)
            ).pack(fill="x", pady=(0, 6))
            tk.Button(
                btns, text="Close", font=("Segoe UI", 9),
                bg=t["btn_bg"], fg=t["text"], relief="flat", bd=0, pady=5, cursor="hand2",
                command=dialog.destroy
            ).pack(fill="x")

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            _center_modal(self.root, dialog)
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False

    def open_mobile_dialog(self):
        """Launch and share the installable Gambit Chess Mobile Web App (PWA) over Wi-Fi / Hotspot."""
        if getattr(self, "_in_modal", False):
            return
        self._in_modal = True
        try:
            from mobile_server import start_mobile_server

            if not getattr(self, "_mobile_server", None):
                try:
                    srv, port, _ = start_mobile_server(port=8080)
                except OSError:
                    srv, port, _ = start_mobile_server(port=0)
                self._mobile_server = srv
                self._mobile_port = port

            port = self._mobile_port
            ips = get_local_ip_addresses()
            urls = [f"http://{ip}:{port}" for ip in ips] or [f"http://127.0.0.1:{port}"]

            t = self.theme
            dialog = tk.Toplevel(self.root)
            dialog.title("Play on Mobile (Android & iPhone)")
            dialog.configure(bg=t["sidebar"])
            dialog.transient(self.root)
            dialog.grab_set()
            dialog.resizable(False, False)

            tk.Label(
                dialog,
                text="📱 Gambit Chess Mobile App",
                font=("Segoe UI", 13, "bold"),
                fg=t["text"],
                bg=t["sidebar"],
                padx=22,
                pady=10,
            ).pack(anchor="w")

            tk.Label(
                dialog,
                text=(
                    "1. Connect your phone & laptop to the same Wi-Fi or Phone Hotspot.\n"
                    "2. Open one of the URLs below on Chrome (Android) or Safari (iPhone).\n"
                    "3. Tap 'Install' / 'Add to Home Screen' for offline full-screen play!\n"
                    "Also hosts local Wi-Fi 1v1 rooms while Gambit Desktop stays open."
                ),
                font=("Segoe UI", 9),
                fg=t["muted"],
                bg=t["sidebar"],
                justify="left",
                padx=22,
            ).pack(anchor="w", pady=(0, 8))

            url_box = tk.Frame(dialog, bg=t["card"], highlightbackground=t["border"], highlightthickness=1, padx=12, pady=10)
            url_box.pack(fill="x", padx=22, pady=(0, 10))
            primary_url_var = tk.StringVar(value=urls[0])
            url_row = tk.Frame(url_box, bg=t["card"])
            url_row.pack(fill="x")
            qr_canvas = tk.Canvas(url_row, width=138, height=138, bg="#FFFFFF", highlightthickness=0)
            qr_canvas.pack(side="left", padx=(0, 12))
            _draw_qr_canvas(qr_canvas, urls[0], size_px=138)
            url_list_col = tk.Frame(url_row, bg=t["card"])
            url_list_col.pack(side="left", fill="both", expand=True)
            tk.Label(
                url_list_col, text="Scan with Phone Camera:", font=("Segoe UI", 9, "bold"),
                fg=t["text"], bg=t["card"], anchor="w"
            ).pack(fill="x", pady=(0, 4))
            primary_lbl = tk.Label(
                url_list_col,
                textvariable=primary_url_var,
                font=("Consolas", 10, "bold"),
                fg=t["accent_soft"],
                bg=t["card"],
                anchor="w",
                wraplength=240,
                justify="left",
            )
            primary_lbl.pack(fill="x", pady=2)
            for u in urls[1:]:
                tk.Label(
                    url_list_col,
                    text=u,
                    font=("Consolas", 9),
                    fg=t["muted"],
                    bg=t["card"],
                    anchor="w",
                ).pack(fill="x", pady=1)

            btns = tk.Frame(dialog, bg=t["sidebar"], padx=22)
            btns.pack(fill="x", pady=(0, 14))

            def copy_primary():
                active_u = primary_url_var.get().strip() or urls[0]
                self.root.clipboard_clear()
                self.root.clipboard_append(active_u)
                self.status_label.config(text=f"Copied Mobile URL: {active_u}")

            def go_online_mobile():
                mgr = getattr(self, "_tunnel_mgr", None)
                if mgr is None:
                    mgr = InternetTunnelManager()
                    self._tunnel_mgr = mgr
                if mgr.is_running() and mgr.public_url:
                    pub = mgr.public_url.rstrip("/")
                    primary_url_var.set(pub)
                    _draw_qr_canvas(qr_canvas, pub, size_px=138)
                    return
                online_btn.config(state="disabled", text="⏳ Opening Public Link...")

                def on_url(pub_url):
                    if not dialog.winfo_exists():
                        return
                    def _apply():
                        pub = pub_url.rstrip("/")
                        primary_url_var.set(pub)
                        _draw_qr_canvas(qr_canvas, pub, size_px=138)
                        online_btn.config(state="normal", text="🌍 Worldwide Link Active!")
                    dialog.after(0, _apply)

                def on_err(err_msg):
                    if not dialog.winfo_exists():
                        return
                    def _apply():
                        online_btn.config(state="normal", text="🌍 Go Online (Different Wi-Fi / 5G)")
                        messagebox.showwarning("Go Online", err_msg, parent=dialog)
                    dialog.after(0, _apply)

                mgr.start(port, on_url=on_url, on_error=on_err)

            def stop_srv():
                mgr = getattr(self, "_tunnel_mgr", None)
                if mgr:
                    mgr.stop()
                srv = getattr(self, "_mobile_server", None)
                if srv:
                    try:
                        srv.shutdown()
                        srv.server_close()
                    except Exception:
                        pass
                    self._mobile_server = None
                    self._mobile_port = None
                dialog.destroy()

            tk.Button(
                btns,
                text="📋 Copy Phone URL",
                font=("Segoe UI", 9, "bold"),
                bg=t["accent_blue"],
                fg="#FFFFFF",
                relief="flat",
                bd=0,
                pady=6,
                cursor="hand2",
                command=copy_primary,
            ).pack(fill="x", pady=(0, 6))
            online_btn = tk.Button(
                btns,
                text="🌍 Go Online (Different Wi-Fi / 5G)",
                font=("Segoe UI", 9, "bold"),
                bg="#0D9488",
                fg="#FFFFFF",
                relief="flat",
                bd=0,
                pady=6,
                cursor="hand2",
                command=go_online_mobile,
            )
            online_btn.pack(fill="x", pady=(0, 6))
            tk.Button(
                btns,
                text="🌐 Preview on This PC",
                font=("Segoe UI", 9),
                bg=t["btn_bg"],
                fg=t["text"],
                relief="flat",
                bd=0,
                pady=5,
                cursor="hand2",
                command=lambda: webbrowser.open(f"http://127.0.0.1:{port}"),
            ).pack(fill="x", pady=(0, 6))
            tk.Button(
                btns,
                text="Keep Running & Close",
                font=("Segoe UI", 9),
                bg=t["btn_bg"],
                fg=t["text"],
                relief="flat",
                bd=0,
                pady=5,
                cursor="hand2",
                command=dialog.destroy,
            ).pack(fill="x", pady=(0, 6))
            tk.Button(
                btns,
                text="Stop Mobile Server",
                font=("Segoe UI", 9),
                bg=t["accent_red"],
                fg="#FFFFFF",
                relief="flat",
                bd=0,
                pady=5,
                cursor="hand2",
                command=stop_srv,
            ).pack(fill="x")

            dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
            _center_modal(self.root, dialog)
            dialog.lift()
            self.root.wait_window(dialog)
        finally:
            self._in_modal = False
