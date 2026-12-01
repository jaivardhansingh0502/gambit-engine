"""Analysis, evaluation bars/graph, Multi-PV hints, and game review mixin for GambitUI."""

import threading
from tkinter import messagebox

from ai import (
    ExternalUCIEngine,
    analyze_position_with_engine,
    get_cpp_best_move,
    get_multi_pv_with_engine,
    get_position,
    send_move_to_engine,
    set_fen,
)
from chess_utils import (
    STANDARD_START_FEN,
    calculate_accuracy,
    classify_cp_loss,
    format_san_move,
)
from evaluation import analyze_material, evaluate_board, format_evaluation_summary
from themes import GAME_OVER_STATUSES, MODE_AIVAI, MODE_PUZZLE, compute_advantage_ratio


class UIAnalysisMixin:
    """Provides evaluation visuals, Multi-PV hints, and async game review."""

    def _draw_eval_graph(self):
        if not hasattr(self, "eval_graph"):
            return
        gw = self.eval_graph.winfo_width()
        gh = self.eval_graph.winfo_height()
        if gw <= 4 or gh <= 4:
            return

        self.eval_graph.delete("all")
        t = self.theme
        mid_y = gh / 2.0
        self.eval_graph.create_rectangle(0, 0, gw, mid_y, fill=t["graph_top"], outline="")
        self.eval_graph.create_rectangle(0, mid_y, gw, gh, fill=t["graph_bottom"], outline="")
        self.eval_graph.create_line(0, mid_y, gw, mid_y, fill=t["border"], width=1)

        n = len(self.eval_history)
        if n == 0:
            return

        col_w = gw / max(1, n)
        for idx, score_pawns in enumerate(self.eval_history):
            clamped = max(-8.0, min(8.0, float(score_pawns)))
            x1 = idx * col_w
            x2 = max(x1 + 1.5, (idx + 1) * col_w)
            bar_h = (abs(clamped) / 8.0) * (mid_y - 2)
            if clamped >= 0:
                self.eval_graph.create_rectangle(
                    x1, mid_y - bar_h, x2, mid_y,
                    fill="#E2E8F0" if self.sidebar_theme_name != "Arctic Light" else "#0F766E",
                    outline=""
                )
            else:
                self.eval_graph.create_rectangle(
                    x1, mid_y, x2, mid_y + bar_h,
                    fill="#64748B", outline=""
                )

        if 0 <= self.view_index < n:
            mx = (self.view_index + 0.5) * col_w
            self.eval_graph.create_line(mx, 0, mx, gh, fill=t["accent_badge_fg"], width=2)

    def on_eval_graph_click(self, event):
        if self.engine_busy or not self.position_history or not self.eval_history:
            return
        gw = max(1, self.eval_graph.winfo_width())
        idx = int((event.x / gw) * len(self.eval_history))
        idx = max(0, min(len(self.position_history) - 1, idx))
        self._cancel_animation()
        self._exit_variation_if_active()
        self._apply_view_index(idx)

    def _draw_eval_bar(self, score):
        bar_width = self.eval_bar.winfo_width()
        bar_height = self.eval_bar.winfo_height()
        if bar_width <= 1 or bar_height <= 1:
            return

        self.eval_bar.delete("all")
        ratio = compute_advantage_ratio(score)
        split_x = int(bar_width * ratio)

        self.eval_bar.create_rectangle(
            0, 0, split_x, bar_height,
            fill="#F8FAFC",
            outline=""
        )
        self.eval_bar.create_rectangle(
            split_x, 0, bar_width, bar_height,
            fill=self.theme["list_bg"],
            outline=""
        )
        mid_x = bar_width // 2
        self.eval_bar.create_line(
            mid_x, 0, mid_x, bar_height,
            fill="#64748B",
            width=1
        )

    def _draw_board_eval_bar(self, score):
        if not hasattr(self, "board_eval_bar") or not self.show_eval_bar:
            return
        bw = self.board_eval_bar.winfo_width()
        bh = self.board_eval_bar.winfo_height()
        if bw <= 1 or bh <= 1:
            return

        self.board_eval_bar.delete("all")
        ratio = compute_advantage_ratio(score)
        white_fill = "#F8FAFC"
        black_fill = "#0F172A"

        if self.board_flipped:
            split_y = int(bh * ratio)
            self.board_eval_bar.create_rectangle(0, 0, bw, split_y, fill=white_fill, outline="")
            self.board_eval_bar.create_rectangle(0, split_y, bw, bh, fill=black_fill, outline="")
        else:
            split_y = int(bh * (1.0 - ratio))
            self.board_eval_bar.create_rectangle(0, 0, bw, split_y, fill=black_fill, outline="")
            self.board_eval_bar.create_rectangle(0, split_y, bw, bh, fill=white_fill, outline="")

        mid_y = bh // 2
        self.board_eval_bar.create_line(0, mid_y, bw, mid_y, fill="#64748B", width=1)

        if abs(self.ai_eval_cp) >= 90000:
            mate_in = max(1, (100000 - abs(self.ai_eval_cp) + 1) // 2)
            badge_txt = f"M{mate_in}" if abs(self.ai_eval_cp) < 100000 else "M"
        else:
            badge_txt = f"{abs(score):.1f}"
        white_ahead = score >= 0
        white_at_bottom = not self.board_flipped
        put_bottom = (white_ahead == white_at_bottom)
        txt_y = bh - 10 if put_bottom else 10
        txt_fg = "#0F172A" if white_ahead else "#E2E8F0"
        self.board_eval_bar.create_text(
            bw / 2, txt_y, text=badge_txt, font=("Consolas", 7, "bold"), fill=txt_fg
        )

    def _format_live_ai_display(self, ai_cp):
        """Format White-perspective AI+ centipawn/mate score for the headline and eval bar."""
        if abs(ai_cp) >= 100000:
            if ai_cp > 0:
                return "White wins (Mate)", "WHITE", 20.0, "+M0"
            return "Black wins (Mate)", "BLACK", -20.0, "-M0"
        if abs(ai_cp) >= 90000:
            mate_in = max(1, (100000 - abs(ai_cp) + 1) // 2)
            if ai_cp > 0:
                return f"White has Mate in M{mate_in}", "WHITE", 20.0, f"+M{mate_in}"
            return f"Black has Mate in M{mate_in}", "BLACK", -20.0, f"-M{mate_in}"
        ai_pawns = ai_cp / 100.0
        headline, side, _ = format_evaluation_summary(ai_pawns)
        ai_sign = "+" if ai_pawns > 0 else ""
        return headline, side, ai_pawns, f"{ai_sign}{ai_pawns:.2f}"

    def update_evaluation_panel(self, board, engine_eval=None, ai_eval=None):
        if self.closing or not board:
            return

        if engine_eval is not None:
            self.engine_eval = engine_eval
        if ai_eval is not None:
            self.ai_eval_cp = int(ai_eval)
        elif engine_eval is None and not self.position_history:
            self.ai_eval_cp = int(round(evaluate_board(board)))

        material = analyze_material(board)
        material_score = material["score"]
        self.current_material_score = material_score

        headline, side, bar_score, ai_display = self._format_live_ai_display(self.ai_eval_cp)
        self.current_eval_score = bar_score

        t = self.theme
        dark_colors = {
            "WHITE": t["headline_white"],
            "BLACK": t["headline_black"],
            "EQUAL": t["headline_equal"],
        }
        self.eval_headline_label.config(
            text=headline,
            fg=dark_colors.get(side, t["headline_equal"])
        )
        self._draw_eval_bar(bar_score)
        self._draw_board_eval_bar(bar_score)

        engine_tag = "External UCI" if getattr(self, "use_external_uci", False) and getattr(self, "external_uci_path", "") else "Search AI+"
        self.ai_eval_label.config(
            text=f"AI Positional Eval ({engine_tag}): {ai_display}"
        )

        cpp_score = self.engine_eval if engine_eval is None else engine_eval
        cpp_sign = "+" if cpp_score > 0 else ""
        self.engine_eval_label.config(
            text=f"C++ Engine Eval (material-only): {cpp_sign}{cpp_score:.1f}"
        )

        wc = material["white_counts"]
        bc = material["black_counts"]
        self.white_material_label.config(
            text=(
                f"W: Q{wc['Q']} R{wc['R']} "
                f"B{wc['B']} N{wc['N']} P{wc['P']}"
            )
        )
        self.black_material_label.config(
            text=(
                f"B: q{bc['Q']} r{bc['R']} "
                f"b{bc['B']} n{bc['N']} p{bc['P']}"
            )
        )

        mat_sign = "+" if material_score > 0 else ""
        self.material_diff_label.config(
            text=(
                f"{material['explanation']} "
                f"({mat_sign}{material_score:.1f} pts)"
            )
        )

    def request_hint(self):
        if (
            self.engine_busy
            or self.animating
            or not self.board
            or not self.is_viewing_live()
            or self.game_status in GAME_OVER_STATUSES
            or self.game_mode == MODE_AIVAI
        ):
            return

        if self.game_mode == MODE_PUZZLE:
            deck = self._active_training_deck()
            pz = deck[self.puzzle_index % len(deck)]
            if 0 <= self.puzzle_step < len(pz["moves"]):
                sol_mv = pz["moves"][self.puzzle_step]
                self.hint_move = sol_mv
                self.hint_moves = [(sol_mv, 0)]
                self.draw_board()
            return

        self.engine_busy = True
        self._update_controls()
        threading.Thread(
            target=self._process_hint,
            daemon=True
        ).start()

    def _process_hint(self):
        try:
            top_lines = []
            if (
                getattr(self, "use_external_uci", False)
                and getattr(self, "external_uci_path", "")
            ):
                ext = None
                try:
                    ext = self._get_or_start_external_uci()
                    mv, sc, mpv = ext.search(
                        fen=self.initial_fen,
                        moves=list(self.move_history),
                        movetime_ms=900,
                        multi_pv=3,
                        white_to_move=self.white_turn,
                    )
                    top_lines = mpv or ([(mv, sc)] if mv else [])
                except Exception:
                    top_lines = []

            if not top_lines:
                with self.engine_lock:
                    self._ensure_engine_alive(replay_state=True)
                    top_lines = get_multi_pv_with_engine(
                        self.engine,
                        k=3,
                        depth=4,
                        time_limit_ms=900,
                    )
                    if not top_lines:
                        single, sc, _ = get_cpp_best_move(
                            self.engine, depth=4, time_limit_ms=900
                        )
                        top_lines = [(single, sc)] if single else []

            if not self.closing:
                self.root.after(
                    0,
                    lambda lines=top_lines: self._apply_hint(lines)
                )
        except Exception:
            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._apply_hint([])
                )

    def _apply_hint(self, hint_lines):
        if self.closing:
            return
        self.engine_busy = False
        if isinstance(hint_lines, str):
            hint_lines = [(hint_lines, 0)]
        self.hint_moves = list(hint_lines or [])
        self.hint_move = self.hint_moves[0][0] if self.hint_moves else None
        self._update_opening_banner(self.view_index)
        self._update_controls()
        self.draw_board()

    def review_game(self):
        if self.engine_busy or self.review_busy or not self.move_history:
            return
        self.review_busy = True
        self._update_controls()
        moves_copy = list(self.move_history)
        start_fen = self.initial_fen
        threading.Thread(
            target=self._run_game_review,
            args=(moves_copy, start_fen),
            daemon=True
        ).start()

    def _run_game_review(self, moves_list, start_fen):
        proc = None
        ext_uci = None
        annotations = []
        eval_history_pawns = []
        white_losses = []
        black_losses = []
        try:
            proc = self._spawn_engine_process()
            if start_fen and start_fen != STANDARD_START_FEN:
                set_fen(proc, start_fen)

            if getattr(self, "use_external_uci", False) and getattr(self, "external_uci_path", ""):
                try:
                    ext_uci = ExternalUCIEngine(self.external_uci_path)
                    ext_uci.start(timeout=4.0)
                    ext_uci.new_game(chess960=(start_fen != STANDARD_START_FEN))
                except Exception:
                    if ext_uci is not None:
                        ext_uci.close()
                    ext_uci = None

            def eval_pos(prefix_moves, white_to_move):
                if ext_uci is not None:
                    best_m, sc_cp, _ = ext_uci.search(
                        fen=start_fen,
                        moves=prefix_moves,
                        movetime_ms=140,
                        multi_pv=1,
                        white_to_move=white_to_move,
                    )
                    return best_m, sc_cp
                best_m, sc_cp, _ = analyze_position_with_engine(proc, depth=3, time_limit_ms=130)
                return best_m, sc_cp

            positions_cache = []
            board, legal, status, turn = get_position(proc)
            _, cur_eval_cp = eval_pos([], turn == "WHITE")
            positions_cache.append((board, legal, status, turn, cur_eval_cp))
            eval_history_pawns.append(max(-8.0, min(8.0, cur_eval_cp / 100.0)))

            best_moves = []
            for idx, mv in enumerate(moves_list):
                board_b, legal_b, _, turn_b, pre_eval_cp = positions_cache[idx]
                best_mv, _ = eval_pos(moves_list[:idx], turn_b == "WHITE")
                best_moves.append((board_b, legal_b, turn_b, pre_eval_cp, best_mv))

                resp = send_move_to_engine(proc, mv)
                if resp != "MOVE_OK":
                    raise RuntimeError(f"Review move rejected: {mv} -> {resp}")
                next_board, next_legal, next_status, next_turn = get_position(proc)
                if next_status == "CHECKMATE":
                    after_eval_cp = -10000 if next_turn == "WHITE" else 10000
                elif next_status in GAME_OVER_STATUSES:
                    after_eval_cp = 0
                else:
                    _, after_eval_cp = eval_pos(moves_list[: idx + 1], next_turn == "WHITE")
                positions_cache.append((next_board, next_legal, next_status, next_turn, after_eval_cp))
                eval_history_pawns.append(max(-8.0, min(8.0, after_eval_cp / 100.0)))

            for idx, mv in enumerate(moves_list):
                board_b, legal_b, turn_b, pre_eval_cp, best_mv = best_moves[idx]
                after_eval_cp = positions_cache[idx + 1][4]

                pre_clamped = max(-1500, min(1500, pre_eval_cp))
                after_clamped = max(-1500, min(1500, after_eval_cp))
                is_white = (turn_b == "WHITE")
                cp_loss = (
                    max(0, pre_clamped - after_clamped)
                    if is_white
                    else max(0, after_clamped - pre_clamped)
                )
                is_best = (best_mv is not None and mv == best_mv)
                symbol, label = classify_cp_loss(cp_loss, is_best_move=is_best)

                best_san = (
                    format_san_move(board_b, legal_b, best_mv)
                    if best_mv else ""
                )
                if is_white:
                    white_losses.append(cp_loss)
                else:
                    black_losses.append(cp_loss)

                annotations.append({
                    "symbol": symbol,
                    "label": label,
                    "cp_loss": cp_loss,
                    "best_uci": best_mv,
                    "best_san": best_san,
                    "eval_pawns": after_eval_cp / 100.0,
                })

            summary = {
                "white_acc": calculate_accuracy(white_losses),
                "black_acc": calculate_accuracy(black_losses),
                "inaccuracies": sum(1 for a in annotations if a["symbol"] == "?!"),
                "mistakes": sum(1 for a in annotations if a["symbol"] == "?"),
                "blunders": sum(1 for a in annotations if a["symbol"] == "??"),
            }
            if not self.closing:
                self.root.after(
                    0,
                    lambda: self._finish_game_review(
                        annotations, summary, eval_history_pawns
                    )
                )
        except Exception as e:
            if not self.closing:
                self.root.after(
                    0,
                    lambda err=str(e): self._fail_game_review(err)
                )
        finally:
            if ext_uci is not None:
                ext_uci.close()
            if proc is not None:
                try:
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait(timeout=2)
                    if proc.stdin:
                        proc.stdin.close()
                    if proc.stdout:
                        proc.stdout.close()
                except Exception:
                    pass

    def _finish_game_review(self, annotations, summary, eval_history_pawns):
        if self.closing:
            return
        self.review_busy = False
        if len(annotations) == len(self.move_history):
            self.review_annotations = annotations
            self.review_summary = summary
            if len(eval_history_pawns) == len(self.position_history):
                self.eval_history = eval_history_pawns
            self._apply_view_index(self.view_index)
            self.update_move_history()
            self._highlight_history_for_view(self.view_index)
            self._update_opening_banner(self.view_index)
            self._draw_eval_graph()
        self._update_controls()
        self.draw_board()

    def _fail_game_review(self, err):
        if self.closing:
            return
        self.review_busy = False
        self._update_controls()
        messagebox.showerror("Review Error", err)
