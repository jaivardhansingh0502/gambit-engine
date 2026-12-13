# Gambit Chess Engine — Development Log

Repository: `https://github.com/jaivardhansingh0502/gambit-engine`  
Branch: `main`  
Baseline Commit: `b070b5e` (*Temporary Move Removed*)

---

## Milestone Plan

1. **Milestone 1 — Baseline Stabilization & Thread-Safe Human-vs-AI Integration**
   - Stabilize the `ui.py` ↔ `ai.py` integration, serialize engine I/O with a lock, keep UI state mutations on the Tkinter main thread, prevent shutdown race errors, and gate verbose per-node search logging in `ai.py`.
2. **Milestone 2 — Fix C++ Engine Promotion Bug & Add Automated Engine/Protocol Tests**
   - Fix `main.cpp` `MAKE_MOVE` parsing so 5-character promotion moves (e.g., `e7e8n`) preserve the promotion piece, recompile `gambit.exe`, and add `tests/test_engine.py` covering protocol commands, castling, en passant, promotions, checkmate, stalemate, and insufficient material.
3. **Milestone 3 — GUI Interaction, Promotion Dialog & Game-State Indicators**
   - Replace text-prompt promotion with a clickable piece-selection dialog, highlight the king square when in check, add an Undo Move button, and improve game-over presentation.
4. **Milestone 4 — AI Search Depth Control, Side/Turn Polish & AI Tests**
   - Add configurable AI search depth in the UI, improve engine/AI turn handling and `tests/test_ai.py` (mate-in-1 detection, capture preference, and engine state preservation).
5. **Milestone 5 — Final Stability Testing, Documentation & Cleanup**
   - Update `README.md` with accurate architecture, build, run, and test instructions, run the full test suite, and verify a clean repository state.

---

## Milestone 1 — Baseline Stabilization & Thread-Safe Human-vs-AI Integration

- **Status:** Completed
- **Commit:** `ae1edd5`
- **Changes Implemented:**
  - `ai.py`: Added `verbose=False` parameter to `send_move_to_engine()` and `AI.__init__()` so minimax/quiescence search no longer floods stdout on every node while preserving optional debug output.
  - `ui.py`:
    - Integrated `AI`, `get_position`, and `send_move_to_engine` cleanly into `GambitUI`.
    - Added `self.engine_lock` (`threading.Lock`) to serialize all subprocess stdin/stdout communication.
    - Added `self.closing` guard and `_handle_move_error()` to prevent background threads from raising Tkinter error dialogs during window shutdown.
    - Moved `move_history` and `last_move` updates into `update_position()` / `_apply_new_game_state()` on the Tkinter main thread.
    - Removed redundant `get_position()` call between `process_human_move()` and `process_ai_turn()` and kept `engine_busy=True` continuously across the human → AI turn transition.
- **Files Modified:**
  - `ai.py`
  - `ui.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile ai.py evaluation.py ui.py` — Passed.
  - AI smoke test (`e2e4` followed by `AI.find_best_move` and engine state verification) — Passed (`best=b8c6`, `nodes=1790`, engine turn/moves preserved).
  - Headless `GambitUI` smoke test (initial position load → `make_move('e2e4')` → AI reply → `new_game()` → `close()`) — Passed.

---

## Milestone 2 — Fix C++ Engine Promotion Bug & Add Automated Engine/Protocol Tests

- **Status:** Completed
- **Commit:** `780a14d`
- **Changes Implemented:**
  - `main.cpp`: Fixed `MAKE_MOVE` parsing (`moveString.substr(2)` instead of `moveString.substr(2, 2)`) so 5-character promotion moves (e.g., `a7b8n`) preserve the promotion piece, and added input length/promotion-character validation returning `MOVE_INVALID` on malformed input.
  - Recompiled `gambit.exe` with `g++ -std=c++17 -O2` (note: `*.exe` is gitignored).
  - `tests/test_engine.py`: Added 7 unit tests covering initial board/protocol, invalid & malformed moves, `UNDO_MOVE` & `NEW_GAME`, kingside & queenside castling, en passant capture, under-promotion preservation, and checkmate/`GAME_OVER` guard.
- **Files Modified:**
  - `main.cpp`
  - `tests/test_engine.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `g++ -std=c++17 -O2 main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp -o gambit.exe` — Passed.
  - `python -m unittest discover -s tests -v` — 7 tests passed in 0.104s.

---

## Milestone 3 — GUI Interaction, Promotion Dialog & Game-State Indicators

- **Status:** Completed
- **Commit:** `52c9011`
- **Changes Implemented:**
  - `ui.py`:
    - Replaced `simpledialog.askstring` in `choose_promotion()` with a clickable modal `tk.Toplevel` dialog (`♕ Queen`, `♖ Rook`, `♗ Bishop`, `♘ Knight`).
    - Added king-in-check / checkmate square highlighting (`#E06C75`) via `find_king_square()`.
    - Added `Undo Move` button (`undo_last_turn()`, `_process_undo()`, `_apply_undo_state()`) and `_update_controls()` so human players can cleanly undo turns without breaking AI turn parity.
    - Extracted `square_to_notation()`, `find_king_square()`, `get_promotion_map()`, `format_status_text()`, and `get_board_geometry()` helpers, removing duplicated geometry math and fixing status label spacing/coloring.
  - `tests/test_ui_logic.py`: Added 6 unit & headless UI integration tests covering UI helper functions and the full move → AI reply → undo → new game flow.
- **Files Modified:**
  - `ui.py`
  - `tests/test_ui_logic.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m unittest discover -s tests -v` — 13 tests passed in 0.826s.

---

## Milestone 4 — AI Search Depth Control, Search Polish & AI Tests

- **Status:** Completed
- **Commit:** `59ed906`
- **Changes Implemented:**
  - `ai.py`:
    - Added configurable `depth=2` parameter to `AI.find_best_move()`.
    - Applied `order_moves()` at the root move loop in `find_best_move()` and respected `self.verbose` in `send_move_to_engine()`.
    - Added mate-distance scoring bonuses in `minimax()` (`100000 + depth * 10`) and `quiescence_search()` (`100000 + remaining_depth`) so the AI always prefers faster forced checkmates.
  - `ui.py`:
    - Added an `AI Level` selector (`Easy (Depth 1)`, `Medium (Depth 2)`, `Hard (Depth 3)`) via `AI_DIFFICULTY_DEPTHS` and `get_ai_depth()`, disabled while the engine is busy.
    - Closed subprocess `stdin`/`stdout` pipes cleanly in `close()`.
  - `tests/test_ai.py`: Added 4 AI unit tests verifying configurable search depth, engine state preservation after search, Scholar's Mate & Fool's Mate mate-in-1 detection, and alpha-beta node reduction vs minimax.
  - `tests/test_ui_logic.py`: Added assertions covering `get_ai_depth()` default and updated difficulty selection.
- **Files Modified:**
  - `ai.py`
  - `ui.py`
  - `tests/test_ai.py`
  - `tests/test_ui_logic.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m unittest discover -s tests -v` — 17 tests passed in 1.249s.

---

## Milestone 5 — Final Stability Testing, Documentation & Project Cleanup

- **Status:** Completed
- **Commit:** `ab6076c`
- **Changes Implemented:**
  - `README.md`: Updated project documentation with current features, architecture diagram, project structure (including `tests/` and `DEVELOPMENT_LOG.md`), C++17 build instructions, desktop GUI launch command, and `unittest` suite instructions; fixed an unclosed code block in the Markdown.
  - Verified clean tracked repository file list via `git ls-files` (no untracked temporary files or binaries committed).
  - Recompiled `gambit.exe` and ran full syntax checks and test suite end-to-end.
- **Files Modified:**
  - `README.md`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `g++ -std=c++17 -O2 main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp -o gambit.exe` — Passed.
  - `python -m py_compile ai.py evaluation.py ui.py tests/test_engine.py tests/test_ai.py tests/test_ui_logic.py` — Passed.
  - `python -m unittest discover -s tests -v` — 17 tests passed in 1.321s.

---

## Milestone 6 — Game Mode Selection (PvP / PvAI) & Position Evaluation Panel

- **Status:** Completed
- **Commit:** `e59366c`
- **Changes Implemented:**
  - `main.cpp`: Added `EVALUATE` command calling `evaluation.evaluateBoard(chessboard.getBoard())` (`Evaluation.cpp` material-only score) and recompiled `gambit.exe`.
  - `ai.py`: Added `get_engine_evaluation(engine)` to read `EVAL <score>` cleanly over the engine pipe.
  - `evaluation.py`: Added `analyze_material(board)` and `format_evaluation_summary(score, threshold=0.25)` for White/Black piece counts (Q/R/B/N/P, excluding kings), White-perspective material score, thresholded headline formatting, and natural-language material difference explanations.
  - `ui.py`:
    - Added Game Mode selection (`MODE_PVP`, `MODE_PVAI`) via `choose_game_mode()`, startup mode prompt, `New Game` mode switching, prominent mode banner (`mode_label`), mode-aware piece selection (`can_human_interact`, `is_own_piece`), PvP-safe AI gating, and mode-aware `Undo Move` (`get_undo_count`).
    - Added Position Evaluation Panel showing White-perspective headline (`White is better` / `Black is better` / `Position is equal`), visual advantage bar (`_draw_eval_bar`, `compute_advantage_ratio`), separate C++ Engine Eval (material-only `Evaluation.cpp`) and AI Search Eval (`evaluation.py` Material + Knight/Pawn PST), plus White/Black material counts and difference explanation updated after every move, undo, and reset under `self.engine_lock`.
  - `tests/test_engine.py`, `tests/test_evaluation.py`, `tests/test_ui_logic.py`: Added tests for `EVALUATE` command, material breakdown/captures/promotions/orientation, PvP manual play without AI, PvAI Black-only AI response, mode switching via `new_game`, and evaluation updates.
- **Files Modified:**
  - `main.cpp`
  - `ai.py`
  - `evaluation.py`
  - `ui.py`
  - `tests/test_engine.py`
  - `tests/test_evaluation.py`
  - `tests/test_ui_logic.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `g++ -std=c++17 -O2 main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp -o gambit.exe` — Passed.
  - `python -m py_compile ai.py evaluation.py ui.py tests/test_engine.py tests/test_ai.py tests/test_evaluation.py tests/test_ui_logic.py` — Passed.
  - `python -m unittest discover -s tests -v` — 24 tests passed in 2.017s.

---

## Milestone 7 — Modern Tkinter UI Overhaul, Inline Mode Switcher & Competitive AI

- **Status:** Completed
- **Commit:** `60570c1`
- **Changes Implemented:**
  - `evaluation.py`: Switched `evaluate_board()` to balanced centipawn `AI_PIECE_VALUES` (`P=100, N=320, B=330, R=500, Q=900`), added full piece-square tables (`PAWN_TABLE`, `KNIGHT_TABLE`, `BISHOP_TABLE`, `ROOK_TABLE`, `QUEEN_TABLE`, `KING_MIDDLE_TABLE`, `KING_END_TABLE`), bishop pair bonus (`+30` cp), and endgame king centralization, while preserving conventional `1/3/5/9` `PIECE_VALUES` for `analyze_material()`.
  - `ai.py`: Upgraded `AI` with iterative deepening (`depth` + optional `time_limit`), best-move transposition hint table (`best_move_table`), killer-move ordering (`killer_moves`), en passant capture ordering, and PST-delta quiet move ordering (`68.71%` alpha-beta node reduction vs minimax).
  - `ui.py`:
    - Redesigned Tkinter GUI with a modern dark slate theme (`THEME`), framed tournament board (`#EEEED2` / `#769656`), legal move dots & capture rings, and bold outlined solid piece glyphs.
    - Added an always-visible segmented Game Mode selector (`Player vs AI` / `Player vs Player`) directly in the sidebar (`select_mode_from_sidebar()`, `_refresh_mode_buttons()`) alongside dark-themed startup/promotion modals.
    - Upgraded default Medium AI difficulty to `Medium (Depth 3)` with a `2.0s` iterative-deepening budget (`Hard (Depth 4)` with `4.5s`, `Easy (Depth 1)` with `0.5s`) and formatted AI Positional Eval in pawns.
  - `tests/test_ai.py`, `tests/test_ui_logic.py`: Added `test_captures_hanging_queen`, sidebar mode-switching checks, and Medium depth/time-limit assertions.
- **Files Modified:**
  - `evaluation.py`
  - `ai.py`
  - `ui.py`
  - `tests/test_ai.py`
  - `tests/test_ui_logic.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile ai.py evaluation.py ui.py tests/test_engine.py tests/test_ai.py tests/test_evaluation.py tests/test_ui_logic.py` — Passed.
  - `python -m unittest discover -s tests -v` — 25 tests passed in 1.634s (68.71% Alpha-Beta node reduction).

---

## Milestone 8 — Resign Support (PvP & PvAI) and Animated Move History Replay

- **Status:** Completed
- **Commit:** `dcc0f86`
- **Changes Implemented:**
  - `ui.py`:
    - Removed the player-facing `Undo Move` button (`undo_last_turn()`, `get_undo_count()`) so players cannot take back moves during a game.
    - Added `🏳 Resign` (`resign_game()`, `RESIGNED_WHITE`, `RESIGNED_BLACK`) working in both `PvP` (active player resigns) and `PvAI` (human resigns), disabling further moves until `New Game`.
    - Added non-destructive move history navigation (`◀ Back`, `Next ▶`, `⏭ Live`) backed by `position_history`, `view_index`, `is_viewing_live()`, and smooth canvas piece animation (`_animate_move_step()`, `step_back()`, `step_forward()`, `jump_to_live()`), keeping evaluation and move-history highlight synchronized while blocking new moves during review.
  - `tests/test_ui_logic.py`: Updated tests to confirm Undo removal and verify animated Back/Forward replay, `jump_to_live()`, and `resign_game()` in both `PvAI` and `PvP`.
- **Files Modified:**
  - `ui.py`
  - `tests/test_ui_logic.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile ai.py evaluation.py ui.py tests/test_engine.py tests/test_ai.py tests/test_evaluation.py tests/test_ui_logic.py` — Passed.
  - `python -m unittest discover -s tests -v` — 25 tests passed in 2.819s.

---

## Milestone 9 — Chess Clock, Play as Black vs AI & Flip Board

- **Status:** Completed
- **Commit:** `87ba995`
- **Changes Implemented:**
  - `ui.py`:
    - Added selectable Chess Clocks (`TIME_CONTROLS`: `Untimed`, `Bullet (1+0)`, `Blitz (3+2)`, `Rapid (10+0)`) with Top/Bottom clock displays, active turn highlighting, low-time `<15s` warning, move increment (`_apply_increment`), live 100ms countdown (`_tick_clock`), and timeout termination (`TIMEOUT_WHITE`, `TIMEOUT_BLACK`).
    - Added Play as White / Black / Random in `PvAI` via `human_color`, `should_ai_move_for_turn()`, automatic AI opening move when human plays Black (`_maybe_start_ai_opening()`), and updated `can_human_interact()` & `format_status_text()`.
    - Added `⇅ Flip` board perspective toggle (`flip_board()`, `board_to_display_coords()`, `display_to_board_coords()`), updating board rendering, rank/file coordinates, mouse clicks, Back/Next animations, and Top/Bottom clock alignment.
  - `tests/test_ui_logic.py`: Added tests for clock formatting, coordinate flipping, White/Black AI turn helpers, and full headless integration test (`test_play_as_black_flip_board_and_clock_timeout`).
- **Files Modified:**
  - `ui.py`
  - `tests/test_ui_logic.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile ai.py evaluation.py ui.py tests/test_engine.py tests/test_ai.py tests/test_evaluation.py tests/test_ui_logic.py` — Passed.
  - `python -m unittest discover -s tests -v` — 26 tests passed in 3.171s.

---

## Milestone 10 — Inline Sidebar Time & Side Selectors and Laptop Screen Layout Fix

- **Status:** Completed
- **Commit:** `69e1bd6`
- **Changes Implemented:**
  - `ui.py`:
    - Added inline **Time** (`Untimed`, `Bullet (1+0)`, `Blitz (3+2)`, `Rapid (10+0)`) and **Side** (`White`, `Black`, `Random`) dropdown selectors directly in the sidebar (`on_sidebar_time_change()`, `on_sidebar_side_change()`) synchronized with `_apply_game_config()` and `_update_controls()`.
    - Fixed sidebar packing order by packing bottom controls (`action_frame`, `review_frame`, `settings_frame`) with `side="bottom"` before the `height=4` expandable `history_list`, preventing `Resign` and `New Game` buttons from clipping off 720p/768p laptop screens.
  - `tests/test_ui_logic.py`: Added `test_sidebar_time_and_side_selectors` and verified all sidebar controls fit cleanly inside `1280x680`.
- **Files Modified:**
  - `ui.py`
  - `tests/test_ui_logic.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `1280x680` sidebar geometry check (`time_menu`, `side_menu`, `difficulty_menu`, `back_button`, `flip_button`, `resign_button`, `new_game_button` all within `sidebar h=713`) — Passed.
  - `python -m py_compile ai.py evaluation.py ui.py tests/test_engine.py tests/test_ai.py tests/test_evaluation.py tests/test_ui_logic.py` — Passed.
  - `python -m unittest discover -s tests -v` — 27 tests passed in 3.258s.

---

## Milestone 11 — Fix Modal `pady` Crash Blocking Startup Setup and Clock Ticking

- **Status:** Completed
- **Commit:** `65a55b6`
- **Changes Implemented:**
  - `ui.py`:
    - Moved tuple `pady=(16, 4)`, `pady=(0, 10)`, and `pady=(14, 6)` from `tk.Label(...)` constructors into `.pack(...)` in `choose_game_mode()` and `choose_promotion()` (fixing the `TclError` that prevented the Game Setup modal from opening and left `_in_modal = True`, which blocked `_start_clock()`).
    - Wrapped `choose_game_mode()` in `try ... finally: self._in_modal = False` so `_in_modal` is always cleared on exit.
    - Updated `new_game()` so direct sidebar time/side resets apply immediately without re-opening the setup modal.
  - `tests/test_ui_logic.py`: Added `test_startup_modal_and_live_clock_ticking` verifying the startup modal opens cleanly, selects `Blitz (3+2)`, clears `_in_modal`, and counts down the active player's clock in real time.
- **Files Modified:**
  - `ui.py`
  - `tests/test_ui_logic.py`
  - `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile ai.py evaluation.py ui.py tests/test_engine.py tests/test_ai.py tests/test_evaluation.py tests/test_ui_logic.py` — Passed.
  - `python -m unittest discover -s tests -v` — 28 tests passed in 4.777s.

---

## Milestone 12 — SAN & Captured Tray, Sound Effects, FIDE Draws, FEN/PGN, C++17 Search Engine, Drag-and-Drop, Live Animation & Hints

- **Status:** Completed
- **Commit:** `0b83ca0`
- **Changes Implemented:**
  - **C++ Rules, FEN & Search Engine (`Board.h`, `Board.cpp`, `Search.h`, `Search.cpp`, `main.cpp`):**
    - Tracked `halfmoveClock` and `fullmoveNumber` across `initializeBoard()`, `makeMove()`, `saveState()`, `restoreState()`; added `isFiftyMoveDraw()`, `getPositionKey()`, `getFEN()`, and `loadFEN()`.
    - Tracked position repetition history in `main.cpp`, added `DRAW_FIFTY_MOVE` & `DRAW_THREEFOLD_REPETITION` (suppressing further legal moves when drawn), and added protocol commands `GET_FEN`, `SET_FEN <fen>`, and `BEST_MOVE <depth> <time_ms>`.
    - Implemented C++17 iterative-deepening Alpha-Beta search with Quiescence search, 64-bit Zobrist 65,536-entry Transposition Table, MVV-LVA, Killer Moves, and PST evaluation in `Search.h` / `Search.cpp`.
  - **Python Utilities & Engine Bridge (`chess_utils.py`, `ai.py`):**
    - Added `chess_utils.py` for Standard Algebraic Notation (`format_san_move`), capture extraction (`get_captured_piece`, including en passant), sorted captured-piece trays (`format_captured_tray`), PGN export (`pgn_result`, `build_pgn`), and non-blocking Windows audio (`play_sound`).
    - Added `get_cpp_best_move()`, `get_fen()`, and `set_fen()` to `ai.py`.
  - **Tkinter GUI Upgrades (`ui.py`):**
    - Switched PvAI move search to C++ `BEST_MOVE` (`Easy (Depth 2)`, `Medium (Depth 4)`, `Hard (Depth 6)`), while retaining `AI` fallback cleanly.
    - Added SAN move history display, per-side captured piece trays synchronized during `Back`/`Next`/`Live` review, `FEN` load button, `PGN` export button, `🔊`/`🔇` sound mute button, `½ Draw` agreement button in PvP mode, and `💡 Hint` button drawing a gold best-move arrow on the board.
    - Added smooth drag-and-drop (`on_mouse_down`, `on_mouse_drag`, `on_mouse_up`) alongside click-to-move and smooth live move animations (`animate_from`) without blocking rapid follow-up clicks or board flips.
- **Files Created / Modified:**
  - `Board.h`, `Board.cpp`, `Search.h`, `Search.cpp`, `main.cpp`
  - `ai.py`, `chess_utils.py`, `ui.py`
  - `tests/test_chess_utils.py`, `tests/test_engine.py`, `tests/test_ui_logic.py`
  - `README.md`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `g++ -std=c++17 -O2 main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp Search.cpp -o gambit.exe` — Compiled cleanly (exit code 0).
  - `python -m py_compile ai.py chess_utils.py evaluation.py ui.py tests/test_chess_utils.py tests/test_engine.py tests/test_ui_logic.py tests/test_ai.py tests/test_evaluation.py` — Passed.
  - `python -m unittest discover -s tests -v` — 37 tests passed in 5.861s (`OK`).
  - `1280x680` sidebar layout verification (`fen_button` through `new_game_button` bottom <= 710px within 729px window height) — Passed (`ALL_FIT_OK`).

---

## Milestone 13 — Stronger, More Human C++ AI (Opening Book, Tapered Eval & Search Pruning Upgrades)

- **Status:** Completed
- **Commit:** `bb924d6`
- **Changes Implemented:**
  - **Built-in ECO Opening Book (`Search.cpp`):**
    - Precomputes transposition-aware position keys (`Board::getPositionKey()`) across classic ECO openings (Italian, Ruy Lopez, Scotch, Sicilian Najdorf/Classical/Rossolimo, French, Caro-Kann, Queen's Gambit Declined/Slav/Accepted, Nimzo/Queen's/King's Indian, Grunfeld, English, Reti) and selects varied legal book moves instantaneously (`1` node).
  - **Tapered Eval & Positional Knowledge (`Search.cpp`):**
    - Added phase-interpolated middlegame/endgame piece-square tables (`PAWN_MG_PST` / `PAWN_EG_PST`, `KING_MID_PST` / `KING_END_PST`) weighted via non-king piece phases (`N/B=1, R=2, Q=4`).
    - Added zero-allocation stack evaluation for passed pawns, doubled & isolated pawns, protected pawn chains, bishop pair, knight outposts, rooks on open/semi-open files & 7th rank, king middlegame pawn shields, and side-to-move tempo.
  - **Search Speed & Pruning Upgrades (`Board.h`, `Board.cpp`, `Search.cpp`):**
    - Added `Board::makeNullMove()` for safe null-move state transitions (`saveState()` / `restoreState()`).
    - Converted C++ search to Negamax with Principal Variation Search (PVS), root Aspiration Windows (`±60` cp at `d >= 4`), Null-Move Pruning (`R = 2/3`, guarded in PV/check/pawn-only endgames), Late Move Reductions (LMR), check extensions, 2-fold search-path repetition detection, mate-distance TT score adjustment, History Heuristic, and early stand-pat / delta pruning in Quiescence.
  - **Tests (`tests/test_engine.py`):**
    - Added `test_opening_book_black_mate_sign_and_endgame_search` verifying instant White/Black opening book hits, White-perspective negative mate score on Fool's Mate, and K+P vs K endgame opposition search.
- **Files Modified:**
  - `Board.h`, `Board.cpp`, `Search.cpp`
  - `tests/test_engine.py`
  - `README.md`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `g++ -std=c++17 -O2 main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp Search.cpp -o gambit.exe` — Compiled cleanly (exit code 0, zero warnings in `Search.cpp`).
  - `python -m unittest discover -s tests -v` — 38 tests passed (`OK`) in 13.032s.
  - Open middlegame benchmark (`r1bq1rk1/ppp2ppp/2np1n2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 w - - 0 7`): Depth 4 `19,800` nodes in `0.4560s` (`43,417` nps, `c1g5`); Depth 6/7 at `54,020`–`56,084` nps.

---

## Milestone 14 — Expanded 30+ Opening Repertoire, Slower AI Move Animation & Option B Pro UX

- **Status:** Completed
- **Commit:** `dbcd5c8`
- **Changes Implemented:**
  - **Expanded ECO Opening Book (`Search.cpp`):**
    - Expanded `getOpeningBookMap()` to 42 theoretical lines covering 30+ distinct chess openings and variations (Ruy Lopez Morphy/Berlin/Exchange/Arkhangelsk, Italian Giuoco Piano/Evans Gambit/Two Knights/Fried Liver, Scotch, Petroff, Vienna, King's Gambit, Bishop's Opening, Philidor, Sicilian Najdorf/Dragon/Classical/Taimanov/Accelerated Dragon/Rossolimo/Alapin, French Classical/Winawer/Tarrasch/Advance, Caro-Kann Classical/Advance/Panov, Scandinavian, Pirc, Alekhine, Modern, QGD, Slav, Semi-Slav, QGA, London System, Catalan, Nimzo/Queen's/King's Indian, Grunfeld, Benoni, Dutch, English, Reti, and King's Indian Attack).
  - **Slower, Visible AI Move Animations (`ui.py`):**
    - Added minimum `0.22s` cadence before AI replies on instant book/shallow searches and parameterized `update_position(..., animate_steps=20, animate_frame_ms=25)` (~`500ms` smooth eased piece slide for AI moves vs `~128ms` for human clicks).
  - **Option B Pro Desktop UX (`ui.py`):**
    - **Clickable Move History:** Aligned columns (`on_history_click`) so clicking the White or Black column jumps directly to that ply.
    - **Right-Click Highlights & Arrows:** Added `on_right_down` / `on_right_up` square highlights and emerald analysis arrows (cleared on left-click or move).
    - **Premove Queue:** Added `_can_premove_now` / `_handle_premove_click` allowing players in PvAI to queue a premove while Gambit AI thinks, executing automatically if legal once the AI responds (right-click or `Esc` cancels).
    - **Board Themes, Keyboard Shortcuts & Mini Eval Graph:** Added `🎨` `BOARD_THEMES` menu (`Classic Green`, `Walnut Wood`, `Slate Blue`, `Tournament Charcoal`), clickable `eval_graph` momentum chart inside the evaluation panel, and global shortcuts (`←`/`→`, `Home`/`End`, `F`, `H`, `M`, `Esc`).
- **Files Modified:**
  - `Search.cpp`, `ui.py`
  - `tests/test_engine.py`, `tests/test_ui_logic.py`
  - `README.md`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `g++ -std=c++17 -O2 main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp Search.cpp -o gambit.exe` — Compiled cleanly (exit code 0).
  - `python -m py_compile ai.py chess_utils.py evaluation.py ui.py tests/test_chess_utils.py tests/test_engine.py tests/test_ui_logic.py tests/test_ai.py tests/test_evaluation.py` — Passed.
  - `python -m unittest discover -s tests -v` — 39 tests passed in 6.869s (`OK`).
  - `1280x680` sidebar layout verification (`theme_button` through `new_game_button` bottom <= 710px within 729px window height) — Passed (`ALL_FIT_OK`).

---

## Milestone 15 — Live ECO Opening Name Banner & Post-Game Blunder Review / Accuracy % (Option D)

- **Status:** Completed
- **Commit:** `7f554a4`
- **Changes Implemented:**
  - **C++ Engine Analysis Protocol (`Search.h`, `Search.cpp`, `main.cpp`, `ai.py`):**
    - Added `bool useBook = true` to `Search::findBestMove` and exposed `ANALYZE_MOVE <depth> <time_ms>` in `main.cpp` and `analyze_position_with_engine()` in `ai.py` to obtain unbiased engine evaluations and best moves across opening book positions too.
  - **Opening Detection, Blunder Classification & Accuracy (`chess_utils.py`):**
    - Added `detect_opening_name()` covering 60+ ECO move-prefix definitions (Sicilian Najdorf/Dragon/Classical/Taimanov/Rossolimo/Alapin, Ruy Lopez variations, Italian variations, French, Caro-Kann, Queen's Gambit/Slav, Indian Defenses, London, Catalan, English, Reti) updating dynamically during play and history review.
    - Added `classify_cp_loss()` (`!`, `Good`, `?!`, `?`, `??`) and `calculate_accuracy()` exponential centipawn-loss accuracy scoring (`0–100%`).
  - **Tkinter GUI Review Workflow (`ui.py`):**
    - Added `opening_label` banner and `🔍 Review` (`review_game_button`) button in the Move History header.
    - Runs non-blocking post-game scan in an isolated background `gambit.exe` instance, annotating Move History with `!`/`?!`/`?`/`??`, updating the Evaluation Swing Graph with engine evaluations, showing White/Black Accuracy % in the banner, and drawing a sky-blue missed best-move arrow (`review_best_move`) when inspecting suboptimal moves.
  - **Tests (`tests/test_chess_utils.py`, `tests/test_engine.py`, `tests/test_ui_logic.py`):**
    - Added tests for ECO opening detection, centipawn-loss classification, accuracy math, `ANALYZE_MOVE` protocol, and full `review_game()` workflow (`test_option_d_opening_banner_and_post_game_review`).
- **Files Modified:**
  - `Search.h`, `Search.cpp`, `main.cpp`
  - `ai.py`, `chess_utils.py`, `ui.py`
  - `tests/test_chess_utils.py`, `tests/test_engine.py`, `tests/test_ui_logic.py`
  - `README.md`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `g++ -std=c++17 -O2 main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp Search.cpp -o gambit.exe` — Compiled cleanly (exit code 0).
  - `python -m py_compile` across all Python app and test modules — Passed.
  - `python -m unittest discover -s tests -v` — 41 tests passed (`OK`).
  - `1280x680` sidebar layout verification (`theme_button` through `new_game_button` bottom <= 710px within 729px window height) — Passed (`ALL_FIT_OK`).

---

## Milestone 16 — Persistent User Settings, Custom Time Controls & Windows Desktop Packaging (Option E)

- **Status:** Completed
- **Commit:** `d822c09`
- **Changes Implemented:**
  - **Settings Persistence & Custom Time Controls (`chess_utils.py`, `ui.py`):**
    - Added `DEFAULT_TIME_CONTROLS` (`Untimed`, `Bullet (1+0)`, `Blitz (3+2)`, `Blitz (5+3)`, `Rapid (10+0)`, `Rapid (15+10)`), `parse_custom_time_control()`, and `resolve_time_control_spec()`.
    - Added `load_user_settings()` / `save_user_settings()` reading/writing `settings.json` (git-ignored) and preserving board theme, sound toggle, AI difficulty, game mode, side, and custom/preset time control across launches (`settings_path` injectable for isolated tests).
    - Added `Custom...` option (`prompt_custom_time_control()`, `apply_custom_time_control()`) in the sidebar Time menu.
  - **Custom Windows App Icon & Desktop Launchers (`chess_utils.py`, `assets/gambit.ico`, `Launch Gambit Chess.vbs`, `install_desktop_shortcut.ps1`):**
    - Added pure-stdlib multi-bitmap 32×32 BGRA `.ico` generator (`generate_app_icon()`) creating `assets/gambit.ico` and applied `root.iconbitmap(...)` on startup.
    - Added zero-console `Launch Gambit Chess.vbs` (`pythonw.exe ui.py`) and `install_desktop_shortcut.ps1` to rebuild `gambit.exe` and create a Desktop shortcut cleanly.
  - **Tests (`tests/test_chess_utils.py`, `tests/test_ui_logic.py`):**
    - Added `test_custom_time_settings_persistence_and_icon_generation` and `test_option_e_settings_persistence_custom_time_and_icon`.
- **Files Created / Modified:**
  - `.gitignore`, `chess_utils.py`, `ui.py`
  - `assets/gambit.ico`, `Launch Gambit Chess.vbs`, `install_desktop_shortcut.ps1`
  - `tests/test_chess_utils.py`, `tests/test_ui_logic.py`
  - `README.md`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile` across all Python app and test modules — Passed.
  - `python -m unittest discover -s tests -v` — 43 tests passed in 7.820s (`OK`).

---

## Milestone 17 — Perft Verification, Standard UCI Protocol, Cleanup & Coverage Expansion (Option C)

- **Status:** Completed
- **Commit:** `658a672`
- **Changes Implemented:**
  - **C++ Perft Verification (`Search.h`, `Search.cpp`, `main.cpp`, `ai.py`):**
    - Added `Search::perft(Board&, int depth)` and `PERFT <depth>` protocol command (`get_perft()` in `ai.py`), preserving board state non-destructively via `saveState()`/`restoreState()`.
    - Verified exact legal node counts against standard chess Perft suites: Starting position (`20`, `400`, `8,902`, `197,281`), Kiwipete (`48`, `2,039`, `97,862`), En-Passant Pos 3 (`14`, `191`, `2,812`, `43,238`), and Promotion/Castling Pos 4 (`6`, `264`).
  - **Standard UCI Protocol (`main.cpp`):**
    - Added `uci` (`id name Gambit Chess Engine`, `uciok`), `isready` (`readyok`), `ucinewgame`, `position [startpos | fen ...] [moves ...]`, `go [depth | movetime | wtime/btime/winc/binc | infinite]`, `setoption`, `stop`, `ponderhit`, and `quit` alongside Gambit's native GUI commands.
  - **Code Cleanup & Expanded Tests (`ai.py`, `tests/test_ai.py`, `tests/test_engine.py`, `tests/test_ui_logic.py`):**
    - Unified `get_cpp_best_move()` and `analyze_position_with_engine()` via shared `_run_cpp_search_command()`, removed unused standalone `play_test_moves()`/`__main__` code, and normalized spacing in `ai.py` (`1,356` → `959` lines).
    - Added Perft, UCI, `undo_move`/promotion, PGN dialog, promotion modal, non-animated replay, and sound tests.
- **Files Modified:**
  - `Search.h`, `Search.cpp`, `main.cpp`
  - `ai.py`
  - `tests/test_ai.py`, `tests/test_engine.py`, `tests/test_ui_logic.py`
  - `README.md`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `g++ -std=c++17 -O2 main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp Search.cpp -o gambit.exe` — Compiled cleanly (exit code 0).
  - `python -m py_compile` across all Python app and test modules — Passed.
  - `python -m unittest discover -s tests -v` — 47 tests passed (`OK`).
  - Python `trace` coverage across `47/47` tests: `78.0%` overall (`ai.py` `84.7%`, `chess_utils.py` `93.9%`, `evaluation.py` `97.9%`, `ui.py` `73.5%`).

---

## Milestone 18 — Fix Windows No-Console Engine Pipe Subprocess & Auto-Recovery (`[Errno 22] Invalid argument`)

- **Status:** Completed
- **Commit:** `926e4ed`
- **Changes Implemented:**
  - `ui.py`:
    - Centralized engine launching in `_spawn_engine_process()` using the resolved `gambit.exe` directory path, `stderr=subprocess.DEVNULL`, and `creationflags=CREATE_NO_WINDOW` (eliminating stray console windows and invalid handles when running under `pythonw.exe` / `Launch Gambit Chess.vbs`).
    - Added `_ensure_engine_alive(replay_state=...)` and pipe cleanup (`_close_engine_pipes()`) + `OSError` recovery in `process_human_move()`, `process_ai_turn()`, `_process_hint()`, `load_initial_position()`, `_process_load_fen()`, and `send_new_game()` so an unexpectedly terminated engine process restarts seamlessly and restores the board position.
  - `tests/test_ui_logic.py`: Added `test_engine_auto_recovers_after_process_termination` and verified detached `pythonw.exe` (`DETACHED_PROCESS`) execution.
- **Files Modified:**
  - `ui.py`, `tests/test_ui_logic.py`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile` across modified Python files — Passed.
  - Detached `pythonw.exe` (`DETACHED_PROCESS`) launch and move check — Passed (`OK hist=['e2e4', 'g7g6']`).
  - `python -m unittest discover -s tests -v` — 48 tests passed (`OK`).

---

## Milestone 19 — Real-Time C++ AI+ Position Evaluation & Cleaner Sidebar UI

- **Status:** Completed
- **Commit:** `71d3a63` (plus `d324e20` sidebar Obsidian Carbon & Emerald Teal color update)
- **Changes Implemented:**
  - **Real-Time AI+ Search Evaluation (`ui.py`):**
    - Added `_compute_live_ai_eval(status, turn)` querying `analyze_position_with_engine(self.engine, depth=4, time_limit_ms=160)` (`ANALYZE_MOVE`) inside `with self.engine_lock:` on initial startup, FEN load, New Game, every human move, and every AI move (with exact mate-distance handling `White has Mate in M1` / `White wins (Mate)` / draws -> `0`).
    - Replaced static material-only headline/bar updates with real-time White-perspective AI+ search scores in `update_evaluation_panel()` and `_format_live_ai_display()`, storing `ai_eval` in each `position_history` snapshot and plotting `eval_history` momentum live across every move and replay (`Back`/`Next`/History click/`Live`).
  - **Cleaner, More Spacious Sidebar UI (`ui.py`):**
    - Refined palette (`THEME` updated in `d324e20` to Obsidian Carbon & Emerald Teal), widened sidebar (`width=386`) and outer spacing (`padx=16` inner rhythm), and replaced the congested `tk.LabelFrame` box with a flat modern `eval_frame` card featuring a `POSITION EVALUATION` + `AI+ LIVE` pill header, sleek borderless advantage bar/graph, concise AI+ Search & C++ material readouts, and a single-row side-by-side `White` / `Black` material balance (`W: Q1 R2 B2 N2 P8` / `B: q1 r2 b2 n2 p8`).
  - **Tests (`tests/test_ui_logic.py`):**
    - Updated `test_pvp_mode_replay_eval_and_resign_both_sides` for real-time AI+ score progression & equal replay restoration, and added `test_realtime_ai_plus_evaluation_mate_and_replay` verifying live AI+ mate detection (`+M1`, `+M0`, `current_eval_score == 20.0`) on equal-material tactical FENs and history replay.
- **Files Modified:**
  - `ui.py`, `tests/test_ui_logic.py`, `README.md`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile ui.py tests/test_ui_logic.py` — Passed.
  - `1280x680` sidebar geometry check (`sidebar=386x705`, `abs_action_bottom=706 <= 729`, `fit_ok=True`, `mat_gap=110px`) — Passed.
  - `python -m unittest discover -s tests -v` — 49 tests passed in 10.946s (`OK`).

---

## Milestone 20 — PGN Import, Branch-to-AI, Game Library Stats, Board Eval Bar, Selectable Sidebar Themes & Cross-Platform App Packaging (Options A + D + Windows/macOS Distribution)

- **Status:** Completed
- **Changes Implemented:**
  - **Option A — PGN Import, Play From Here & Auto-Saved Game Library (`chess_utils.py`, `ui.py`):**
    - Added `parse_pgn_text()`, `san_to_uci_move()` (reusing FIDE `format_san_move()`), `compute_game_outcome()`, `load_saved_games()`, `save_completed_game_record()`, and `compute_player_stats()`.
    - Added `PGN ▾` menu (`Import PGN...` paste or `.pgn` file browser + `Export PGN...`), `▶ Play Here` branching from any reviewed position directly into live PvAI (`play_from_here()`), automatic completed-game saving to `games/saved_games.json`, and the `📚` **Game Library & Stats** modal (`open_game_library()`).
  - **Option D — Board Eval Bar, Selectable Sidebar Themes & Clock Advantage Badges (`ui.py`, `chess_utils.py`):**
    - Added a vertical board-adjacent evaluation bar (`board_eval_bar`, `_draw_board_eval_bar()`, flip-aware & toggleable via `🎨` → `Board Eval Bar`).
    - Added 4 live-switchable `SIDEBAR_THEMES` (`Obsidian Emerald`, `Midnight Indigo`, `Warm Espresso`, `Arctic Light`) via `apply_sidebar_theme()`, persisted in `settings.json`.
    - Added net material advantage badges (`+3`, `+5`) in each clock header box (`top_advantage_label`, `bottom_advantage_label`).
  - **Cross-Platform Windows & macOS Standalone Packaging (`chess_utils.py`, `ui.py`, `build_app.py`, `.github/workflows/build-releases.yml`):**
    - Added frozen-bundle & OS-aware path resolution (`get_resource_path()`, `get_engine_path()`, `get_user_data_dir()` storing `settings.json` / `saved_games.json` in `%LOCALAPPDATA%\GambitChess` on Windows and `~/Library/Application Support/GambitChess` on macOS when packaged).
    - Added macOS Aqua Tk zoom fallback (`_maximize_window()`), guarded `.ico` loading, trackpad right-click `<ButtonPress-2>`/`<ButtonRelease-2>` bindings, and macOS `afplay` sound support.
    - Compiled static C++ `gambit.exe` (`-static -static-libgcc -static-libstdc++`) and built standalone 13.0 MB `dist/GambitChess.exe` + `dist/GambitChess-Windows.zip` via `build_app.py`, alongside a dual-OS GitHub Actions workflow (`build-releases.yml`) that builds & publishes both Windows `.zip` and macOS `.app`/`.dmg` bundles automatically.
- **Files Created / Modified:**
  - `build_app.py`, `.github/workflows/build-releases.yml`
  - `chess_utils.py`, `ui.py`, `.gitignore`
  - `tests/test_chess_utils.py`, `tests/test_ui_logic.py`
  - `README.md`, `DEVELOPMENT_LOG.md`
- **Tests Performed:**
  - `python -m py_compile ui.py chess_utils.py build_app.py tests/test_ui_logic.py tests/test_chess_utils.py` — Passed.
  - `python build_app.py` — Built static `gambit.exe` and standalone `dist/GambitChess.exe` + `dist/GambitChess-Windows.zip` cleanly.
  - Isolated `dist/GambitChess.exe` launch test from an empty temp directory — Passed (`EXE_ALIVE_ISOLATED: True`, `13.0 MB`).
  - `1280x680` geometry check (`fit_ok=True`, `eval_bar_mapped=1`, `hdr_end=352`, `sidebar_w=386`) — Passed.
  - `python -m unittest discover -s tests -v` — **51 / 51 tests passed (`OK`)**.
- **Commits:** `e2efdbc`, `4bede3a`.

---

## Milestone 21: Puzzles, Multi-PV Hints, Endgame Mop-Up, Wood Audio, Auto-Play, AI vs AI & Chess960

### Implemented Features
1. **Chess Puzzles / Tactics Trainer (`puzzles.py`, `ui.py`):**
   - Added `puzzles.py` with 24 curated puzzles (`PUZZLES`, IDs `1–24`) spanning `Mate in 1`, `Mate in 2`, `Back-Rank Mate`, `Smothered Mate`, `Arabian Mate`, `Bishop Mate`, and `Knight Fork` — every puzzle verified against `gambit.exe`.
   - Added the `Puzzles` sidebar mode switch button, forced opponent reply execution, streak tracking with wrong-move reset/reload, `Next` puzzle cycling, and persistent `puzzle_solved` / `puzzle_best_streak` settings.
2. **Post-Game Summary Card & Cross-Platform Synthesized Wood Audio (`chess_utils.py`, `ui.py`):**
   - Added `show_post_game_summary()` modal displaying result, opening, move count, accuracy percentages, and classification counts with one-click Review / New Game actions.
   - Added pure-stdlib synthesized cached wood sound pack (`DEFAULT_SOUNDS_DIR`, `ensure_sound_pack()`, `move/capture/castle/check/gameover.wav`) and cross-platform playback (`winsound.PlaySound` on Windows preserving `winsound.Beep` when mocked, `afplay`/`aplay`/`paplay` on macOS/Linux).
3. **C++ Endgame Mop-Up Evaluation & Top-3 Multi-PV Hints (`Search.h`, `Search.cpp`, `main.cpp`, `ai.py`, `ui.py`):**
   - Added winning endgame mop-up evaluation inside `evaluateCentipawns()` (corner-push and winning-king proximity on `K+Q/R` vs `K`-like endgames).
   - Added `Search::findMultiPV()` and the `MULTI_PV <k> <depth> <time_ms>` command in `main.cpp`, exposed in `ai.py` via `get_multi_pv_with_engine()`.
   - Upgraded `ui.py` Hint display to render Top-3 ranked arrows (Gold / Teal / Sky) plus compact multi-PV banner scores.
4. **AI vs AI Mode, Auto-Play Replay & Chess960 (`chess_utils.py`, `ui.py`, `build_app.py`):**
   - Added `MODE_AIVAI` spectator match loop with `_game_generation` stale-callback cancellation.
   - Added `Auto` / `Pause` replay control in Move History.
   - Added `generate_chess960_fen()` FIDE Chess960 starting position generator integrated into `choose_game_mode()`, `new_game(chess960=True)`, and engine reset (`send_new_game()`), plus `"puzzles"` hidden import in `build_app.py`.

### Verification
- `g++ -std=c++17 -O2 -static -static-libgcc -static-libstdc++ main.cpp Board.cpp Move.cpp Search.cpp Evaluation.cpp -o gambit.exe` — Passed (`MULTI_PV 3` verified, `ANALYZE_MOVE` endgame eval verified).
- `python -m py_compile ui.py chess_utils.py ai.py puzzles.py build_app.py tests/test_engine.py tests/test_chess_utils.py tests/test_ui_logic.py` — Passed.
- `1280x680` layout check (`fit_ok=True`, `sidebar_w=386`, `mode_w=352`, `autoplay_w=56`, `eval_bar_mapped=1`, `hdr_end=352`, `title_overlap=False`) — Passed.
- `python -m unittest discover -s tests -v` — **54 / 54 tests passed (`OK`)**.

- **Files Created / Modified:**
  - `puzzles.py`
  - `Search.h`, `Search.cpp`, `main.cpp`
  - `ai.py`, `chess_utils.py`, `ui.py`, `build_app.py`
  - `tests/test_engine.py`, `tests/test_chess_utils.py`, `tests/test_ui_logic.py`
  - `README.md`, `DEVELOPMENT_LOG.md`
- **Commit:** `b72564c`.

---

## Milestone 22: LAN Multiplayer, External UCI Engine, Full Chess960 Castling, Vector Pieces, What-If Variations, Training Suite & Modular Architecture (`v2.0.0`)

### Implemented Features
1. **Full FIDE Chess960 Castling & Enhanced Engine Eval (`Board.h`, `Board.cpp`, `Search.cpp`, `chess_utils.py`, `ai.py`):**
   - Added general Chess960 home-column tracking and FIDE castling legality/execution (`resolveCastlingMove()`, `executeCastling()`, Shredder-FEN `A-H`/`a-h` and `KQkq` castling parsing) including cases where the king starts on its destination square (`c1`/`g1`), plus Chess960 SAN `"O-O"` / `"O-O-O"` formatting and local board simulation.
   - Added enemy-pawn-safe piece mobility (`N`/`B`/`R`/`Q`), connected rooks bonus, and castled king zone pressure in `Search.cpp`.
2. **External UCI Engine Integration (`ai.py`, `ui_dialogs.py`, `ui_analysis.py`, `ui.py`):**
   - Added `ExternalUCIEngine` and `probe_uci_engine()` supporting external UCI executables (e.g., Stockfish) for PvAI turns, Gambit-vs-External spectator battles in AI vs AI, Multi-PV hints, and Post-Game Review.
3. **LAN Peer-to-Peer 1v1 Multiplayer (`lan_net.py`, `themes.py`, `ui_dialogs.py`, `ui.py`):**
   - Implemented pure-stdlib newline-delimited JSON TCP sessions (`LANSession`, `get_local_ip_addresses()`, `parse_lan_address()`) with non-blocking host/join dialogs, `HELLO` sync (including Chess960), live `MOVE` sync, `RESIGN`, and `DRAW_OFFER`/`DRAW_RESPONSE`.
4. **Vector Piece Rendering, Blindfold Mode, What-If Variations & Training Suite (`ui_board.py`, `drills.py`, `ui_dialogs.py`, `ui.py`):**
   - Added Canvas-rendered `Vector Staunton`, `Modern Minimal`, and `Classic Unicode` piece styles plus toggleable Blindfold Mode.
   - Added non-destructive **What-If Variation Explorer** (`toggle_variation_mode()`, `play_variation_move()`) cleanly isolated from `move_history`.
   - Added `drills.py` with verified `ENDGAME_DRILLS` and `OPENING_DRILLS` plus a 60-second **Coordinate Speed Drill**.
5. **Modular UI Refactor & Release Tooling (`themes.py`, `ui_board.py`, `ui_analysis.py`, `ui_dialogs.py`, `build_app.py`, `chess_utils.py`):**
   - Extracted constants/themes/helpers (`themes.py`), piece rendering (`ui_board.py`), analysis/review mixin (`ui_analysis.py`), and modal dialogs (`ui_dialogs.py`) out of `ui.py`, added `APP_VERSION = "2.0.0"` + GitHub Releases updater dialog, and updated PyInstaller hidden imports in `build_app.py`.

### Verification
- `g++ -std=c++17 -O2 -static -static-libgcc -static-libstdc++ main.cpp Board.cpp Move.cpp Pawn.cpp Knight.cpp Bishop.cpp Rook.cpp Queen.cpp King.cpp Evaluation.cpp Search.cpp -o gambit.exe` — Passed (`SET_FEN 1rk2r2/... w BF` `c1b1` & `ANALYZE_MOVE d8d5` `+35 cp` verified).
- `python -m py_compile` across all modules and tests — Passed.
- `1280x680` layout check (`fit_ok=True`, `sidebar_w=386`, `mode_w=352`, `autoplay_w=56`, `whatif_w=70`, `hdr_end=352`, `title_overlap=False`) — Passed.
- `python -m unittest discover -s tests -v` — **57 / 57 tests passed (`OK` in 52.709s)**.
- **Commit:** `dfa6586` (tag `v2.0.0`).

---

## Milestone 23: Sculpted Staunton Pieces & AI vs AI Stop / Free-Play Explore / Return-to-Stop

### Implemented Features
1. **Lustrous Sculpted Vector Pieces (`ui_board.py`):**
   - Upgraded `Vector Staunton` and `Modern Minimal` in `ui_board.py` from flat angular polygons to curved (`smooth=True`), lathe-shaded tournament pieces with warm cream-ivory (`#FFF8E7`) & champagne shading (`#DEC597`) vs lustrous ebony (`#272A34`) & slate-pewter specular highlights/engraved collars, expressive knight mane/eye, crown jewels, and plinth shadows.
2. **AI vs AI Pause / Analyze / Free-Play Explore & Return to Original (`themes.py`, `ui.py`):**
   - Added `⏸ Stop AI` / `▶ Resume AI` control (and `Space` shortcut) usable mid-match in `MODE_AIVAI`.
   - Pausing freezes `aivai_stop_index` and unlocks both full history/review analysis (`◀ Back`, `Next ▶`, `🔍 Review`, `💡 Hint`) and immediate interactive **both-sides free-play** on the board (non-destructive exploration moves that keep original `move_history` intact).
   - Added `↩ Original` (`return_to_aivai_stop()`) to snap straight back to the exact stopped AI vs AI board after exploring any number of moves, plus `▶ Resume AI` (`resume_aivai()`) to deterministically resync C++ engine state and continue self-play.

### Verification
- `python -m py_compile ui.py themes.py ui_board.py tests/test_ui_logic.py` — Passed.
- `1280x680` layout check (`fit_ok=True`, `sidebar_w=386`, `mode_w=352`, `autoplay_w=56`, `whatif_w=70`, `hdr_end=352`, `title_overlap=False`) — Passed.
- `python -m unittest discover -s tests -v` — **57 / 57 tests passed (`OK` in 21.653s)**.
- **Commits:** `edb422f`, `0f812b0`.

---

## Milestone 24: Direct Cable (USB4 / Thunderbolt & USB-C Serial Bridge) + Sidebar AI vs AI Button

### Implemented Features
1. **Direct Sidebar `AI vs AI` Mode Button (`ui.py`):**
   - Added `🤖 AI vs AI` directly alongside `Player vs AI`, `Player vs Player`, and `🧩 Puzzles` in `mode_switch_frame` (`1280x680` fit verified without overlap).
2. **Zero-Config USB4 / Thunderbolt Type-C P2P Auto-Discovery (`lan_net.py`, `ui_dialogs.py`, `ui.py`):**
   - Enhanced `get_local_ip_addresses()` + `is_link_local_ip()` to surface `169.254.x.x` USB4 / Thunderbolt P2P bridge interfaces alongside Wi-Fi/LAN IPs.
   - Added UDP broadcast/link-local beacon & `discover_lan_hosts()` scanner on port `47292` inside `LANSession.start_host()` and `open_lan_dialog()` (`🔍 Scan Cable / LAN`), eliminating manual IP entry when two laptops connect via Thunderbolt / USB4 Type-C or LAN.
3. **Pure-Stdlib USB-C Serial / UART Bridge (`SerialSession` in `lan_net.py`, `ui_dialogs.py`, `ui.py`):**
   - Implemented `list_serial_ports()` (Windows `winreg` `SERIALCOMM`, macOS `/dev/cu.usb*`, Linux `/dev/ttyUSB*`/`/dev/ttyACM*`) and `SerialSession` over Win32 `kernel32` COM APIs (`ctypes`) / POSIX `termios`, matching `LANSession` with `HELLO_REQ` order-independent handshake so two machines can also link over USB-C Serial/UART bridge adapters (`Host COM` / `Join COM`).

### Verification
- `python -m py_compile lan_net.py ui.py ui_dialogs.py tests/test_chess_utils.py` — Passed.
- `python -m unittest discover -s tests -v` — **57 / 57 tests passed (`OK` in 19.352s)**, including loopback UDP auto-discovery (`discover_lan_hosts()`), `169.254.x.x` link-local detection, and bidirectional `SerialSession` pipe JSON roundtrips.

---

## Milestone 25: Mobile App (Installable Offline PWA, Local Wi-Fi Server & Android APK CI)

### Implemented Features
1. **Touch-First Offline Mobile Web App / PWA (`mobile/`):**
   - Created standalone chess engine + Web Worker search (`mobile/chess_engine.js`, `mobile/ai_worker.js`, `mobile/puzzles_data.js`) supporting legal move generation, castling, en passant, promotion, threefold/50-move/insufficient draws, Chess960, Negamax PVS + Quiescence + Zobrist TT + Opening Book, and all 36 Training Challenges (24 Tactics Puzzles + 6 Endgame Drills + 6 Opening Drills + 60s Coordinate Speed Quiz).
   - Built responsive mobile UI (`mobile/index.html`, `mobile/styles.css`, `mobile/app.js`) featuring sculpted SVG Staunton / Modern Minimal / Classic Unicode pieces, tap + pointer drag-and-drop, Web Audio synthesized wood sounds, 4 board & 4 UI themes, clocks, Top-3 Hint arrows, AI vs AI Pause / Play What-If / Return to Original Position, PGN/FEN tools, Saved Games & W-L-D stats, Service Worker (`mobile/sw.js`), `manifest.json`, and generated PNG app icons (`mobile/icons/`).
2. **Local Phone Server & Wi-Fi 1v1 Room Relay (`mobile_server.py`, `ui.py`, `ui_dialogs.py`, `build_app.py`):**
   - Added pure-stdlib `mobile_server.py` serving `mobile/` over `0.0.0.0:8080` alongside `/api/room/create`, `/api/room/join`, `/api/room/move`, and `/api/room/state` for two phones on the same Wi-Fi/hotspot.
   - Added `📱` header launcher button (`open_mobile_dialog()` in `ui_dialogs.py`) and bundled `mobile/` + `mobile_server` inside `build_app.py`.
3. **Android APK & GitHub Pages Workflows (`package.json`, `capacitor.config.json`, `.github/workflows/`):**
   - Configured Capacitor Android CI build (`build-android` in `.github/workflows/build-releases.yml` outputting `GambitChess-Android.apk`) and `.github/workflows/deploy-mobile-pages.yml` for GitHub Pages PWA deployment.

### Verification
- `python -m py_compile mobile_server.py build_app.py ui.py ui_dialogs.py tests/test_mobile.py` — Passed.
- `python -m unittest discover -s tests -v` — **60 / 60 tests passed (`OK` in 20.072s)**, including Node.js engine/36-puzzle legal-sequence checks and `mobile_server.py` HTTP + room relay integration tests.

---

## Milestone 26: Laptop-to-Laptop Wi-Fi / Mobile Hotspot PvP Polish

### Implemented Features
1. **Multi-Adapter Wi-Fi & Hotspot Auto-Discovery (`lan_net.py`):**
   - Added `is_private_wifi_ip()` and ranked `get_local_ip_addresses()` to prioritize private Wi-Fi/Hotspot subnets (`192.168.*`, `10.*`, `172.16-31.*`) ahead of link-local (`169.254.*`) and virtual adapters.
   - Upgraded `discover_lan_hosts()` to send UDP discovery probes over per-interface bound sockets alongside the default socket (`select` across all sockets), ensuring mobile Hotspot and secondary Wi-Fi adapters discover peers reliably on multi-adapter Windows laptops.
2. **Direct `📶 Wi-Fi 1v1` Access, Clock Sync & Rematch (`ui.py`, `ui_dialogs.py`):**
   - Added a `📶 Wi-Fi 1v1` button directly on the sidebar mode header row (`mode_row`, verified no overlap at `1280x680` with `title_overlap=False`, `mode_overlap=False`).
   - Added Host IP:Port display on the status banner while waiting, `📋 Copy IP:Port` in `open_lan_dialog()`, idempotent `HELLO_REQ` client handshake, clock synchronization (`w_clock` / `b_clock`) on each `MOVE`, and 1-click post-game `🔄 Rematch` (`REMATCH_REQ` / `REMATCH_ACC` with swapped colors).

### Verification
- `python -m py_compile lan_net.py ui.py ui_dialogs.py tests/test_chess_utils.py` — Passed.
- `1280x680` UI fit probe: `LAYOUT_FIT: 386 mode_overlap: False title_overlap: False wifi_btn_w: 83`.
- `python -m unittest discover -s tests -v` — **60 / 60 tests passed (`OK` in 23.519s)**.

---

## Milestone 27: Wi-Fi Match Chat, Takeback, Ping & Cross-Device (PC ↔ Phone / Online Room) 1v1

### Implemented Features
1. **In-Game Chat, Takeback, Nicknames & Ping (`ms`) (`ui.py`, `ui_dialogs.py`, `chess_utils.py`, `lan_net.py`):**
   - Persisted `player_name` & `relay_server_url` in `settings.json`; clock labels & `mode_label` show player vs opponent names plus live latency (`ms`) via `PING`/`PONG` and HTTP polling RTT.
   - During live `MODE_LAN` matches, `hint_button` switches to `💬 Chat` (opening a live chat + quick-reactions window: `👋 GLHF!`, `👏 Nice!`, `😅 Oops!`, `🤝 GG!`) and `whatif_button` switches to `↩ Takeback` (`TAKEBACK_REQ` -> opponent confirm -> engine `UNDO_MOVE`).
   - Host time control selector (`TIME_CONTROLS`) and player name input added directly inside `open_lan_dialog()`.
2. **Cross-Device (`Desktop ↔ Phone`) & Online Room Code Sync (`mobile_server.py`, `lan_net.py`, `mobile/`):**
   - Added CORS support, `/api/health`, `/api/room/list`, and `/api/room/event` (`CHAT`, `RESIGN`, `DRAW_OFFER`, `DRAW_RESPONSE`, `TAKEBACK_REQ`, `TAKEBACK_ACC`, `REMATCH_REQ`, `REMATCH_ACC`) to `MobileRoomStore` and `GambitMobileHandler` in `mobile_server.py`.
   - Implemented `HttpRoomSession` & `list_http_rooms()` in `lan_net.py` so `GambitChess.exe` can host or join rooms over local Wi-Fi/Hotspot or public tunnel URLs (`ssh -R` / `https://`) seamlessly against Android APK / iPhone Safari / another Desktop.
   - Upgraded `mobile/index.html` + `mobile/app.js` + `mobile/sw.js` (`v2`) with Player Name, Relay URL setting (for standalone APK/online), Live Room Scanner, Takeback, Rematch, Resign/Draw sync, Ping (`ms`), and Mini Chat + Quick Reactions.

### Verification
- `python -m py_compile chess_utils.py lan_net.py mobile_server.py ui.py ui_dialogs.py tests/test_mobile.py` & `node --check mobile/app.js` — Passed.
- `python -m unittest discover -s tests -v` — **60 / 60 tests passed (`OK` in 25.600s)**, including `HttpRoomSession` end-to-end Move/Chat/Takeback/Rematch/Latency tests and Node.js JS syntax + 36-drill checks.

---

## Milestone 28: Direct Phone-to-Phone Hotspot Multiplayer in Android APK (Zero Laptop Required)

### Implemented Features
1. **Pure-Java Embedded Android Room Server & Discovery Plugin (`android_plugin/`):**
   - Created `AndroidRoomServer.java` (pure Java `ServerSocket` HTTP/1.1 + CORS JSON room server on port `8080`, static asset serving from `assets/public/`, and UDP discovery responder on port `47292`).
   - Created `GambitHotspotPlugin.java` & `MainActivity.java` exposing `startServer`, `stopServer`, `getLocalIps`, and `scanHosts` (UDP broadcast + direct Hotspot gateway/AP `192.168.43.1` HTTP `/api/health` fallback) to the Capacitor WebView via `window.Capacitor.Plugins.GambitHotspot`.
2. **Mobile APK Cleartext & Auto-Hotspot Flow (`capacitor.config.json`, `mobile/app.js`, `mobile/index.html`, `mobile/sw.js`, `mobile_server.py`):**
   - Configured `"androidScheme": "http"` + `"cleartext": true` in `capacitor.config.json` and patched `AndroidManifest.xml` (`usesCleartextTraffic="true"`, `ACCESS_WIFI_STATE`, `ACCESS_NETWORK_STATE`) inside `.github/workflows/build-releases.yml`.
   - Updated `createWifiRoom()`, `scanWifiRooms()`, and `joinWifiRoom()` in `mobile/app.js` so Phone 1 launches the embedded Hotspot server seamlessly when creating a room and Phone 2 auto-discovers Phone 1 + lists open rooms cleanly with zero laptop server required.
   - Added UDP responder (`_start_mobile_udp_beacon`) to `mobile_server.py` (`kind: pc_mobile_relay`) so phones can also auto-scan a PC relay.

### Verification
- `python -m py_compile mobile_server.py tests/test_mobile.py` — Passed.
- `python -m unittest discover -s tests -v` — **60 / 60 tests passed (`OK` in 28.907s)**, including `android_plugin/*.java` + `capacitor.config.json` checks, Node.js engine/36-drill tests, and `HttpRoomSession` relay tests.

---

## Milestone 29: Desktop Auto-Discovery of Phone Hotspot Rooms & Updated Windows Build

### Implemented Features
1. **Relay & Phone Hotspot Auto-Discovery (`lan_net.py`):**
   - Preserved `kind` (`tcp`, `mobile`, `pc_mobile_relay`) and `rooms` metadata inside `discover_lan_hosts()`.
   - Added `discover_room_relays()` combining UDP `DISCOVERY_PORT` probes with direct Hotspot/router gateway `/api/health` probing (`192.168.43.1:8080`, `192.168.137.1:8080`, and active local subnet `.1:8080`).
2. **Unified Desktop Peer Routing (`ui_dialogs.py`):**
   - Labeled discovered Phone/Relay hosts (`📱 Phone/Room`) separately from Laptop (`📶 Laptop`) and USB4/TB (`⚡ Cable`) peers inside `open_lan_dialog()`, routing Phone/Relay joins automatically through `join_http_room_game()`.
   - Wired Tab 2 (`🌍 PC ↔ Phone / Online Room`) `⟳ Scan Rooms` & tab-open to auto-discover Phone Hotspot rooms via `discover_room_relays()`.

### Verification
- `python -m py_compile lan_net.py ui_dialogs.py tests/test_chess_utils.py` — Passed.
- `python -m unittest discover -s tests -v` — **60 / 60 tests passed (`OK` in 27.063s)**.
- Rebuilt `dist\GambitChess.exe` (`13.7` MB) & `dist\GambitChess-Windows.zip` (`EXE_ALIVE_ISOLATED: True`).

---

## Milestone 30: QR Auto-Join, 1-Click Worldwide Play Tunnel, Personal Elo Rating, 6 Named AI Bots & Puzzle Rush / Survival

### Implemented Features
1. **Zero-Dependency QR Code Invite & Auto-Join (`qr_utils.py`, `mobile/qr.js`, `ui_dialogs.py`, `mobile/app.js`):**
   - Built pure-Python stdlib ISO-18004 Byte-mode QR encoder (`encode_qr_matrix`) rendered onto Tkinter `Canvas` (`_draw_qr_canvas`) inside Desktop `open_lan_dialog()` Tab 2 (`Host Cross-Play Room`) and `open_mobile_dialog()`.
   - Built pure-JS `GambitQR.renderQrSvg` rendered inside `#wifiQrBox` in `mobile/index.html` + `mobile/app.js`, and added `?room=<code>&relay=<url>` URL query auto-join in `mobile/app.js` BOOT.
2. **1-Click "🌍 Go Online" Worldwide Play Tunnel (`mobile_server.py`, `ui_dialogs.py`, `ui.py`):**
   - Added `extract_tunnel_url()` and `InternetTunnelManager` (`cloudflared` or Windows built-in `ssh -R 80:127.0.0.1:<port> nokey@localhost.run`), wired into Desktop `open_lan_dialog()` and `open_mobile_dialog()` with automatic tunnel teardown in `ui.py` `close()`.
3. **Personal Gambit Elo Rating, 6 Named Bot Personalities & Puzzle Rush / Survival (`themes.py`, `chess_utils.py`, `ai.py`, `drills.py`, `ui.py`, `ui_dialogs.py`, `mobile/`):**
   - Added `BOT_PERSONALITIES` (`Rookie Leo (650)`, `Tactician Mira (1050)`, `Tal Bot (1450)`, `Iron Tigran (1550)`, `Endgame Aria (1750)`, `Grandmaster Rex (2050)`), `get_bot_profile()`, and `choose_personality_cpp_move()` across Desktop and Mobile Web Worker (`mobile/ai_worker.js`), preserving full backwards compatibility with `Easy / Medium / Hard`.
   - Added persistent `elo_rating` (default `1200`), `elo_peak`, `compute_elo_update()` (`K=32`) for completed PvAI matches, plus `Puzzle Rush` (3-Min + 3 Strikes) and `Survival` (Untimed + 3 Lives) modes (`get_puzzle_rush_deck()`) across Desktop (`ui.py`, `open_drill_picker_dialog`, `open_game_library`) and Mobile (`mobile/index.html`, `mobile/app.js`, `mobile/sw.js` `v4`).

### Verification
- `python -m py_compile qr_utils.py mobile_server.py themes.py chess_utils.py drills.py ai.py ui.py ui_dialogs.py build_app.py` — Passed.
- `node --check mobile/app.js`, `mobile/ai_worker.js`, `mobile/qr.js`, and SVG QR + 36-drill Node tests — Passed.
- `python -m unittest discover -s tests -v` — **62 / 62 tests passed (`OK` in 61.335s)**.

---

## Milestone 31: Multi-Page UI Architecture & Uncluttered Workspace Redesign (Desktop & Mobile)

### Implemented Features
1. **Desktop Navigation Rail & Dedicated Multi-Page Views (`ui_pages.py`, `ui.py`, `build_app.py`):**
   - Added a slim left navigation rail (`74px`, `nav_rail`) switching cleanly between **5 dedicated workspaces**: `♟ Play` (live board + clean sidebar), `🏠 Home` (mode cards, bot selector & Elo hero), `🎓 Train` (Puzzle Rush, Survival, Tactics, Endgames, Openings & Coord cards), `🌍 Online` (Cross-Play QR hub, Mobile server & LAN/USB4 discovery), and `👤 Profile` (Elo/W-D-L stats, Board/App/Piece style pickers, Saved Library, PGN/FEN & External UCI).
   - Replaced the cluttered single-column Play sidebar (`history_frame`) with a clean header (`♟ GAMBIT`, Mode badge, `🏠 Modes`, Sound toggle), Player Clocks card, slim live Eval Headline/Sparkline strip, and **3 focused sidebar tabs**: `📜 Moves` (default spacious notation + replay/match controls), `📊 Analysis` (eval bar, C++/AI breakdown, material & Review/What-If), and `⚙ Match` (time control, side, 6 AI bots, quick mode & utility buttons).
2. **Mobile 5-Page App Shell + Fixed Bottom Navigation (`mobile/index.html`, `mobile/styles.css`, `mobile/app.js`, `mobile/sw.js`):**
   - Converted the single-scroll mobile page into **5 clean screens** (`#page-play`, `#page-modes`, `#page-train`, `#page-wifi`, `#page-profile`) navigated via a fixed **Bottom Navigation Bar** (`.bottom-nav`).
   - Kept `#page-play` uncluttered to fit in one viewport with an expandable `#playMoreDrawer` (`⋯ Moves`) for move history, Resign, Draw, Replay & Chess960, and contextual inline `#playTrainBox` when solving puzzles/rush.

### Verification
- `python -m py_compile ui.py ui_pages.py build_app.py tests/test_ui_logic.py tests/test_mobile.py` — Passed.
- Desktop `1280x680` layout probe across all 5 pages and 3 sidebar tabs (`NAV_RAIL: 74 | PLAY_FRAME: 1196 | HIST: 364 | ACTION_BOTTOM: 434 < WIN_H: 729`) — Passed.
- `python -m unittest discover -s tests -v` — **63 / 63 tests passed (`OK` in 26.423s)** including `test_desktop_multipage_navigation_and_sidebar_tabs`.

---

## Milestone 32: Upgraded Color System, 3D Perspective Chessboard & 3D Sculpted Pieces (Desktop & Mobile)

### Implemented Features
1. **Upgraded & Expanded Color System (`themes.py`, `mobile/puzzles_data.js`, `mobile/index.html`):**
   - Refined contrast, borders, cards, and accent glows across `Obsidian Emerald`, `Midnight Indigo`, `Warm Espresso`, and `Arctic Light`, and added 2 new palettes: **`Royal Amethyst`** and **`Sunset Crimson`**.
   - Upgraded existing `BOARD_THEMES` with matched frame/plinth colors and added 2 luxury boards: **`Emerald Marble`** and **`Cherry Mahogany`**.
2. **Desktop 3D Perspective Board & 3D Sculpted Pieces (`themes.py`, `ui_board.py`, `ui.py`, `ui_pages.py`, `chess_utils.py`):**
   - Added pure-math 3D projection (`get_3d_board_params`, `project_3d_grid`, `get_square_quad_3d`, `unproject_3d_point`) with extruded baseboard plinth, back-to-front painter's depth order, accurate 3D mouse click/drag mapping, and aligned 3D move animations & arrows.
   - Added **`3D Sculpted`** piece style (`_draw_3d_sculpted_piece`) with directional ground shadows and turned pedestal bases, plus a 1-click **`🧊 3D`** toggle button (`toggle_3d_board`) on Play, Theme menu, Home, and Profile.
3. **Mobile CSS 3D Board & 3D Sculpted SVG Pieces (`mobile/styles.css`, `mobile/app.js`, `mobile/index.html`, `mobile/sw.js` `v6`):**
   - Added hardware-accelerated `.board-stage.mode-3d` CSS perspective tilt (`rotateX(27deg)`) with 3D slab depth shadow and counter-tilted upright standing pieces (`rotateX(-24deg)`).
   - Upgraded `getSquareFromPoint` to use `document.elementFromPoint` `.square` datasets for pixel-accurate tap & drag-drop on tilted 3D boards, and added **3D Sculpted** SVG piece rendering.

### Verification
- `python -m unittest discover -s tests -v` — **64 / 64 tests passed (`OK` in 26.333s)** including `test_upgraded_themes_and_3d_projection_roundtrip` (64-square 3D round-trip) and Desktop 3D canvas render & click tests.

---

## Milestone 33: Desktop Single-Laptop Pass & Play Auto-Flip Board

### Implemented Features
1. **Persistent PvP Auto-Flip Preference (`chess_utils.py`, `ui.py`):**
   - Added `"auto_flip_pvp": True` to `DEFAULT_USER_SETTINGS` and persisted it via `GambitUI._save_preferences()`.
   - Updated `GambitUI.update_position()` so that in live local **Player vs Player (`MODE_PVP`)** games (when `auto_flip_pvp` is enabled, not in What-If variation mode, and before game-over), the board automatically orients to the active side (`self.board_flipped = not self.white_turn`), keeping clocks, captured piece trays, and the evaluation bar aligned after every turn.
2. **One-Click UI Toggles (`ui.py`, `ui_pages.py`):**
   - Added `toggle_auto_flip_pvp()` and `set_auto_flip_pvp()` with instant board orientation sync when enabled in live PvP.
   - Added **`⇅ PvP Auto-Flip Board`** checkbutton in the **`🎨 Theme ▾`** menu, **`⇅ Auto-Flip: ON/OFF`** button in the **`⚙ Match`** setup panel (`setup_net_row`), and **`⇅ PvP Flip: ON/OFF`** in the **`👤 Profile`** appearance settings (`ui_pages.py`).

### Verification
- `python -m py_compile chess_utils.py ui.py ui_pages.py tests\test_ui_logic.py` — Passed.
- `python -m unittest discover -s tests -v` — **66 / 66 tests passed (`OK` in 28.742s)** including `test_pvp_auto_flip_board_on_turn_change`.

---

## Milestone 34: GitHub Actions Cross-Platform CI & Build Failure Resolution

### Tracked Failures & Fixes
1. **macOS C++ Engine Compile Failure (`main.cpp`, `Board.cpp`):**
   - `main.cpp` unguardedly included `<windows.h>` and called `SetConsoleOutputCP(CP_UTF8)` / `SetConsoleCP(CP_UTF8)`, breaking `clang++` in `Build (macOS)` on commits `e2efdbc`–`4f361ff`. Guarded both with `#ifdef _WIN32 ... #endif`.
   - Removed 3 unused `char king;` declarations in `Board.cpp` (`canRookSaveKing`, `canBishopSaveKing`, `canQueenSaveKing`) for zero-warning `-Wall -Wextra` builds.
2. **macOS Runner Queue Cancellation & Concurrency (`.github/workflows/build-releases.yml`):**
   - Switched macOS desktop and unsigned iOS IPA CI jobs from capacity-throttled `macos-latest` (`arm64` pool cancellations on `77ab9ab`, `969914e`, `beb0d80`, `c360359`) to `macos-15-intel` (builds Universal `arm64` + `x86_64` `gambit` engine, macOS bundle, and iOS IPA), added `concurrency:` to prevent duplicate queued runs, and added `tests/test_mobile.py` to macOS verification.
3. **Cross-Platform Test & Network Discovery Fixes (`tests/test_ai.py`, `tests/test_engine.py`, `tests/test_ui_logic.py`, `lan_net.py`):**
   - Replaced hardcoded `gambit.exe` executable paths in `tests/test_ai.py` and `tests/test_engine.py` with `get_engine_path()` so macOS/Linux CI runs invoke the compiled `./gambit` binary instead of crashing with `Exec format error`.
   - Added a `0.35s` DNS timeout guard and per-scan caching in `lan_net.py` (`get_local_ip_addresses()`, `discover_lan_hosts()`) so `.local` mDNS lookups cannot stall headless macOS/Linux CI VMs.
   - Converted fixed `root.after(...)` delays in `test_startup_modal_and_live_clock_ticking` (`step_check_clock`) and `test_puzzles_multipv_autoplay_chess960_aivai_and_summary` (`step_after_p1_wrong`) into bounded polling loops so slower CI runners cannot race engine/clock startup or puzzle reload timers.

### Verification
- `g++ -std=c++17 -O2 -Wall -Wextra -static -static-libgcc -static-libstdc++ ... -o gambit.exe` — Passed (0 warnings, 0 errors).
- `python -m unittest discover -s tests -v` — **66 / 66 tests passed (`OK` in 28.652s)**.

---

## Milestone 35: Final Release `v2.7.0` & Atomic Multi-Platform Release Pipeline

### Implemented Changes
1. **Atomic GitHub Release Pipeline (`.github/workflows/build-releases.yml`):**
   - Eliminated parallel `softprops/action-gh-release@v2` race conditions across the 4 OS/mobile build jobs by consolidating release creation into a single dependent `release` job (`needs: [build, build-android, build-ios]`) that downloads all `GambitChess-*` artifacts via `actions/download-artifact@v4` (`merge-multiple: true`) and uploads every installer together (`GambitChess-Windows.zip`, `GambitChess-macOS.zip`, `GambitChess-macOS.dmg`, `GambitChess-Android.apk`, `GambitChess-iOS.ipa`) with generated release notes.
2. **Version Synchronization (`chess_utils.py`, `package.json`, `mobile/sw.js`, `README.md`):**
   - Updated `APP_VERSION` (`2.7.0`), `package.json` (`2.7.0`), service worker cache (`gambit-chess-mobile-v7`), and `README.md` release/test documentation ahead of tagging `v2.7.0`.

### Verification
- `python -m py_compile chess_utils.py ui_dialogs.py` — Passed.
- `python -m unittest discover -s tests -v` — **66 / 66 tests passed (`OK` in 64.065s)**.









