import os
import sys
import tempfile
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from chess_utils import (
    STANDARD_START_FEN,
    build_pgn,
    calculate_accuracy,
    classify_cp_loss,
    compute_elo_update,
    compute_game_outcome,
    compute_player_stats,
    detect_opening_name,
    ensure_sound_pack,
    format_captured_tray,
    format_san_move,
    generate_app_icon,
    generate_chess960_fen,
    get_captured_piece,
    get_engine_executable_name,
    get_resource_path,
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


from drills import generate_coord_target, get_puzzle_rush_deck, get_training_deck
from qr_utils import encode_qr_matrix
from themes import (
    BOARD_THEMES,
    BOT_PERSONALITIES,
    PIECE_STYLES,
    SIDEBAR_THEMES,
    get_bot_profile,
    get_square_quad_3d,
    project_3d_grid,
    unproject_3d_point,
)
from lan_net import (
    LANSession,
    SerialSession,
    discover_lan_hosts,
    discover_room_relays,
    get_local_ip_addresses,
    is_link_local_ip,
    is_private_wifi_ip,
    list_serial_ports,
    parse_lan_address,
)


def empty_board():
    return [["." for _ in range(8)] for _ in range(8)]


def initial_board():
    return [
        list("rnbqkbnr"),
        list("pppppppp"),
        list("........"),
        list("........"),
        list("........"),
        list("........"),
        list("PPPPPPPP"),
        list("RNBQKBNR"),
    ]


class ChessUtilsTests(unittest.TestCase):
    def test_san_opening_castling_and_check_suffixes(self):
        board = initial_board()
        legal = ["e2e4", "g1f3", "b1c3"]
        self.assertEqual(format_san_move(board, legal, "e2e4"), "e4")
        self.assertEqual(format_san_move(board, legal, "g1f3", next_status="CHECK"), "Nf3+")

        b2 = empty_board()
        b2[7][4] = "K"
        b2[7][7] = "R"
        b2[7][0] = "R"
        b2[0][4] = "k"
        self.assertEqual(format_san_move(b2, ["e1g1", "e1c1"], "e1g1"), "O-O")
        self.assertEqual(
            format_san_move(b2, ["e1g1", "e1c1"], "e1c1", next_status="CHECKMATE"),
            "O-O-O#",
        )

    def test_san_disambiguation_captures_ep_and_promotion(self):
        # Two White knights on c3 and g1 both able to reach e2 -> file disambiguation Ncxe2 / Nce2
        b = empty_board()
        b[7][4] = "K"
        b[0][4] = "k"
        b[5][2] = "N"  # c3
        b[7][6] = "N"  # g1
        b[6][4] = "p"  # e2
        legal = ["c3e2", "g1e2"]
        self.assertEqual(format_san_move(b, legal, "c3e2"), "Ncxe2")

        # Same file Knights c3 and c1 reaching e2 -> rank disambiguation
        b3 = empty_board()
        b3[7][4] = "K"
        b3[0][4] = "k"
        b3[5][2] = "N"  # c3
        b3[7][2] = "N"  # c1
        self.assertEqual(format_san_move(b3, ["c3e2", "c1e2"], "c3e2"), "N3e2")

        # En passant capture (e5 pawn captures diagonally onto empty d6)
        ep_board = empty_board()
        ep_board[7][4] = "K"
        ep_board[0][4] = "k"
        ep_board[3][4] = "P"  # e5
        ep_board[3][3] = "p"  # d5
        self.assertEqual(get_captured_piece(ep_board, "e5d6"), "p")
        self.assertEqual(format_san_move(ep_board, ["e5d6"], "e5d6"), "exd6")

        # Capture + promotion + check
        promo = empty_board()
        promo[7][4] = "K"
        promo[0][4] = "k"
        promo[1][0] = "P"  # a7
        promo[0][1] = "r"  # b8
        self.assertEqual(get_captured_piece(promo, "a7b8q"), "r")
        self.assertEqual(
            format_san_move(promo, ["a7b8q"], "a7b8q", next_status="CHECK"),
            "axb8=Q+",
        )

    def test_captured_tray_formatting_and_advantage(self):
        self.assertEqual(format_captured_tray([]), "—")
        tray = format_captured_tray(["p", "q", "n", "p"])
        # Sorted high value first: q, n, p, p -> Black pieces captured by White
        self.assertEqual(tray, "♛ ♞ ♟ ♟")

    def test_pgn_result_and_export(self):
        self.assertEqual(pgn_result("CHECKMATE", True), "0-1")
        self.assertEqual(pgn_result("CHECKMATE", False), "1-0")
        self.assertEqual(pgn_result("DRAW_FIFTY_MOVE", True), "1/2-1/2")
        self.assertEqual(pgn_result("DRAW_AGREED", False), "1/2-1/2")
        self.assertEqual(pgn_result("NORMAL", True), "*")

        pgn = build_pgn(
            ["e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6", "Qxf7#"],
            "CHECKMATE",
            False,
            white_name="Player 1",
            black_name="Gambit AI",
            initial_fen=STANDARD_START_FEN,
        )
        self.assertIn('[Result "1-0"]', pgn)
        self.assertIn("1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0", pgn)

        custom_pgn = build_pgn(
            ["Kh1"],
            "DRAW_AGREED",
            True,
            initial_fen="4k3/8/8/8/8/8/8/4K2R w - - 99 1",
        )
        self.assertIn('[SetUp "1"]', custom_pgn)
        self.assertIn('[FEN "4k3/8/8/8/8/8/8/4K2R w - - 99 1"]', custom_pgn)

    def test_play_sound_safe_when_disabled(self):
        play_sound("move", enabled=False)
        play_sound("capture", enabled=False)
        play_sound("unknown", enabled=False)

    def test_opening_detection_cp_classification_and_accuracy(self):
        self.assertEqual(detect_opening_name([]), "Starting Position")
        self.assertEqual(detect_opening_name(["e2e4"]), "King's Pawn Opening")
        self.assertEqual(
            detect_opening_name(["e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4", "f3d4", "g8f6", "b1c3", "a7a6"]),
            "Sicilian Defense: Najdorf",
        )
        self.assertEqual(
            detect_opening_name(["e2e4"], initial_fen="4k3/8/8/8/8/8/8/4K3 w - - 0 1"),
            "Custom FEN Position",
        )

        self.assertEqual(classify_cp_loss(0, is_best_move=True), ("!", "Best"))
        self.assertEqual(classify_cp_loss(35), ("", "Good"))
        self.assertEqual(classify_cp_loss(95), ("?!", "Inaccuracy"))
        self.assertEqual(classify_cp_loss(210), ("?", "Mistake"))
        self.assertEqual(classify_cp_loss(450), ("??", "Blunder"))

        self.assertEqual(calculate_accuracy([]), 100.0)
        self.assertEqual(calculate_accuracy([0, 0]), 100.0)
        mid_acc = calculate_accuracy([20, 80, 350])
        self.assertGreater(mid_acc, 20.0)
        self.assertLess(mid_acc, 95.0)

    def test_custom_time_settings_persistence_and_icon_generation(self):
        label, spec = parse_custom_time_control(7, 5)
        self.assertEqual(label, "Custom (7+5)")
        self.assertEqual(spec, (420, 5))
        self.assertEqual(resolve_time_control_spec("Custom (7+5)"), (420, 5))
        self.assertEqual(resolve_time_control_spec("Blitz (5+3)"), (300, 3))
        with self.assertRaises(ValueError):
            parse_custom_time_control(0, 0)

        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = os.path.join(tmpdir, "settings.json")
            defaults = load_user_settings(cfg_path)
            self.assertEqual(defaults["board_theme"], "Classic Green")
            self.assertTrue(
                save_user_settings(
                    {
                        "board_theme": "Slate Blue",
                        "sidebar_theme": "Midnight Indigo",
                        "show_eval_bar": False,
                        "sound_enabled": False,
                        "difficulty": "Hard (Depth 6)",
                        "time_control": "Custom (7+5)",
                    },
                    cfg_path,
                )
            )
            loaded = load_user_settings(cfg_path)
            self.assertEqual(loaded["board_theme"], "Slate Blue")
            self.assertEqual(loaded["sidebar_theme"], "Midnight Indigo")
            self.assertFalse(loaded["show_eval_bar"])
            self.assertFalse(loaded["sound_enabled"])
            self.assertEqual(loaded["difficulty"], "Hard (Depth 6)")
            self.assertEqual(loaded["time_control"], "Custom (7+5)")

            ico_path = os.path.join(tmpdir, "gambit.ico")
            generate_app_icon(ico_path)
            with open(ico_path, "rb") as f:
                data = f.read()
            self.assertGreater(len(data), 4000)
            self.assertEqual(data[:4], b"\x00\x00\x01\x00")

    def test_pgn_parsing_san_matching_stats_and_cross_platform_helpers(self):
        sample_pgn = (
            '[Event "Casual"]\n'
            '[White "Alice"]\n'
            '[Black "Bob"]\n\n'
            '1. e4 {King pawn} e5 2. Nf3 (2. f4 exf4) Nc6 3. Bb5! a6 1-0'
        )
        parsed = parse_pgn_text(sample_pgn)
        self.assertEqual(parsed["headers"]["White"], "Alice")
        self.assertIsNone(parsed["initial_fen"])
        self.assertEqual(parsed["san_tokens"], ["e4", "e5", "Nf3", "Nc6", "Bb5!", "a6"])

        board = initial_board()
        uci_e4 = san_to_uci_move(board, ["e2e4", "d2d4", "g1f3"], "e4")
        self.assertEqual(uci_e4, "e2e4")
        self.assertEqual(san_to_uci_move(board, ["g1f3", "b1c3"], "Nf3+"), "g1f3")

        with tempfile.TemporaryDirectory() as tmpdir:
            games_file = os.path.join(tmpdir, "saved_games.json")
            self.assertEqual(load_saved_games(games_file), [])
            save_completed_game_record(
                {"mode": "PvAI", "result": "1-0", "outcome": compute_game_outcome("1-0", "PvAI", "WHITE"), "moves_count": 10},
                path=games_file,
            )
            save_completed_game_record(
                {"mode": "PvAI", "result": "0-1", "outcome": compute_game_outcome("0-1", "PvAI", "WHITE"), "moves_count": 14},
                path=games_file,
            )
            save_completed_game_record(
                {"mode": "PvP", "result": "1/2-1/2", "outcome": compute_game_outcome("1/2-1/2", "PvP", "WHITE"), "moves_count": 20},
                path=games_file,
            )
            loaded_games = load_saved_games(games_file)
            self.assertEqual(len(loaded_games), 3)
            stats = compute_player_stats(loaded_games)
            self.assertEqual(stats["total"], 3)
            self.assertEqual(stats["pvai_total"], 2)
            self.assertEqual(stats["wins"], 1)
            self.assertEqual(stats["losses"], 1)
            self.assertEqual(stats["win_rate"], 50.0)

        self.assertIn("gambit", get_engine_executable_name())
        self.assertTrue(get_resource_path("assets", "gambit.ico").endswith("gambit.ico"))

    def test_chess960_fen_and_wood_wav_sound_pack(self):
        for seed in range(30):
            fen = generate_chess960_fen(seed=seed)
            parts = fen.split()
            self.assertEqual(len(parts), 6)
            ranks = parts[0].split("/")
            self.assertEqual(len(ranks), 8)
            white_rank = ranks[7]
            black_rank = ranks[0]
            self.assertEqual(white_rank.lower(), black_rank)
            self.assertEqual(sorted(white_rank), sorted("RNBQKBNR"))
            bishops = [i for i, ch in enumerate(white_rank) if ch == "B"]
            self.assertNotEqual(bishops[0] % 2, bishops[1] % 2)
            rooks = [i for i, ch in enumerate(white_rank) if ch == "R"]
            king = white_rank.index("K")
            self.assertTrue(rooks[0] < king < rooks[1])

        with tempfile.TemporaryDirectory() as tmpdir:
            pack = ensure_sound_pack(sounds_dir=tmpdir)
            self.assertEqual(
                set(pack.keys()),
                {"move", "capture", "castle", "check", "gameover"},
            )
            for wav_path in pack.values():
                self.assertTrue(os.path.exists(wav_path))
                with open(wav_path, "rb") as f:
                    hdr = f.read(12)
                self.assertEqual(hdr[:4], b"RIFF")
                self.assertEqual(hdr[8:12], b"WAVE")

    def test_chess960_san_drills_settings_and_lan_loopback(self):
        # 1. Chess960 fen keeps KQkq castling & SAN formats king-onto-rook castling properly
        fen0 = generate_chess960_fen(seed=7)
        self.assertEqual(fen0.split()[2], "KQkq")

        b = empty_board()
        b[7][2] = "K"
        b[7][1] = "R"
        b[7][5] = "R"
        self.assertIsNone(get_captured_piece(b, "c1b1"))
        self.assertIsNone(get_captured_piece(b, "c1f1"))
        self.assertEqual(format_san_move(b, ["c1b1", "c1f1"], "c1b1"), "O-O-O")
        self.assertEqual(format_san_move(b, ["c1b1", "c1f1"], "c1f1"), "O-O")

        # 2. Drills & coord quiz helper
        self.assertGreaterEqual(len(get_training_deck("Endgames")), 5)
        self.assertGreaterEqual(len(get_training_deck("Openings")), 5)
        sq1 = generate_coord_target(prev_square="e4")
        self.assertEqual(len(sq1), 2)
        self.assertNotEqual(sq1, "e4")

        # 3. Persistent new user preferences roundtrip
        with tempfile.TemporaryDirectory() as tmpdir:
            sfile = os.path.join(tmpdir, "settings.json")
            save_user_settings(
                {
                    "piece_style": "Modern Minimal",
                    "blindfold_mode": True,
                    "drill_solved": 4,
                    "external_uci_path": "C:/engines/sf.exe",
                    "external_uci_name": "Stockfish",
                    "use_external_uci": True,
                },
                path=sfile,
            )
            loaded = load_user_settings(sfile)
            self.assertEqual(loaded["piece_style"], "Modern Minimal")
            self.assertTrue(loaded["blindfold_mode"])
            self.assertEqual(loaded["drill_solved"], 4)
            self.assertEqual(loaded["external_uci_name"], "Stockfish")
            self.assertTrue(loaded["use_external_uci"])

        # 4. LAN address parsing & real loopback TCP JSON exchange
        self.assertEqual(parse_lan_address("192.168.1.10:5000"), ("192.168.1.10", 5000))
        self.assertTrue(get_local_ip_addresses())

        import threading
        host_msgs = []
        guest_msgs = []
        done_evt = threading.Event()

        def on_host_msg(m):
            host_msgs.append(m)
            if m.get("type") == "MOVE":
                done_evt.set()

        srv = LANSession(on_message=on_host_msg)
        cli = LANSession(on_message=lambda m: guest_msgs.append(m))
        try:
            port = srv.start_host(port=0, bind_ip="127.0.0.1", discovery_port=47299)
            discovered = discover_lan_hosts(timeout=0.45, discovery_port=47299)
            self.assertTrue(any(d["port"] == port and d.get("kind") == "tcp" for d in discovered), discovered)
            self.assertIsInstance(discover_room_relays(timeout=0.25, discovery_port=47299), list)

            cli.connect("127.0.0.1", port=port, timeout=3.0)
            srv.send("HELLO", host_color="WHITE")
            cli.send("MOVE", uci="e2e4")
            self.assertTrue(done_evt.wait(timeout=3.0))
            self.assertEqual(host_msgs[0]["uci"], "e2e4")
        finally:
            cli.close()
            srv.close()

        # 5. Wi-Fi/Hotspot & Link-local IP detection, serial enumeration & pipe SerialSession JSON exchange
        self.assertTrue(is_link_local_ip("169.254.18.42"))
        self.assertFalse(is_link_local_ip("192.168.1.5"))
        self.assertTrue(is_private_wifi_ip("192.168.43.10"))
        self.assertTrue(is_private_wifi_ip("10.0.0.5"))
        self.assertTrue(is_private_wifi_ip("172.20.10.3"))
        self.assertFalse(is_private_wifi_ip("172.32.0.1"))
        self.assertFalse(is_private_wifi_ip("169.254.18.42"))
        self.assertIsInstance(list_serial_ports(), list)

        r_a, w_b = os.pipe()
        r_b, w_a = os.pipe()
        ser_msgs_a = []
        ser_msgs_b = []
        ser_evt = threading.Event()

        def on_ser_b(m):
            ser_msgs_b.append(m)
            if m.get("type") == "MOVE":
                ser_evt.set()

        ser_a = SerialSession(on_message=lambda m: ser_msgs_a.append(m))
        ser_b = SerialSession(on_message=on_ser_b)
        try:
            ser_a.open_pipe_fds(r_a, w_a, is_host=True, label="COM_TEST_A")
            ser_b.open_pipe_fds(r_b, w_b, is_host=False, label="COM_TEST_B")
            ser_b.send("HELLO_REQ")
            ser_a.send("HELLO", host_color="WHITE")
            ser_a.send("MOVE", uci="d2d4")
            self.assertTrue(ser_evt.wait(timeout=3.0))
            self.assertEqual(ser_msgs_b[-1]["uci"], "d2d4")
        finally:
            ser_a.close()
            ser_b.close()

    def test_qr_encoder_elo_bots_and_puzzle_rush_deck(self):
        # 1. Pure-stdlib QR encoder generates square binary matrix with finder patterns
        mat = encode_qr_matrix("https://demo.trycloudflare.com/?room=ABCD")
        self.assertGreaterEqual(len(mat), 21)
        self.assertEqual(len(mat), len(mat[0]))
        self.assertTrue(all(len(row) == len(mat) for row in mat))
        # Top-left finder corner (0,0..6) must be dark
        self.assertEqual(mat[0][:7], [1, 1, 1, 1, 1, 1, 1])

        # 2. Elo update math & clamping
        win_elo, win_delta = compute_elo_update(1200, 1200, 1.0)
        self.assertGreater(win_delta, 0)
        self.assertEqual(win_elo, 1216)
        loss_elo, loss_delta = compute_elo_update(1200, 1200, 0.0)
        self.assertLess(loss_delta, 0)
        self.assertEqual(loss_elo, 1184)
        low_elo, _ = compute_elo_update(100, 2000, 0.0)
        self.assertGreaterEqual(low_elo, 100)

        # 3. 6 Bot Personalities + backwards compatibility with Easy/Medium/Hard
        self.assertGreaterEqual(len(BOT_PERSONALITIES), 6)
        leo = get_bot_profile("Rookie Leo (650)")
        self.assertEqual(leo["elo"], 650)
        self.assertGreater(leo["blunder_rate"], 0)
        med = get_bot_profile("Medium (Depth 4)")
        self.assertEqual(med["depth"], 4)

        # 4. Puzzle Rush & Survival deck contains Puzzles + Endgames sorted Easy -> Medium -> Hard
        rush_deck = get_puzzle_rush_deck()
        self.assertGreaterEqual(len(rush_deck), 28)
        ranks = {"Easy": 0, "Beginner": 0, "Medium": 1, "Intermediate": 1, "Hard": 2, "Advanced": 2}
        mapped = [ranks.get(p.get("difficulty", "Medium"), 1) for p in rush_deck]
        self.assertEqual(mapped, sorted(mapped))
        self.assertEqual(len(get_training_deck("Survival")), len(rush_deck))

    def test_upgraded_themes_and_3d_projection_roundtrip(self):
        self.assertIn("3D Sculpted", PIECE_STYLES)
        for tname in ("Obsidian Emerald", "Midnight Indigo", "Royal Amethyst", "Warm Espresso", "Sunset Crimson", "Arctic Light"):
            self.assertIn(tname, SIDEBAR_THEMES)
        for bname in ("Classic Green", "Walnut Wood", "Emerald Marble", "Cherry Mahogany", "Slate Blue", "Tournament Charcoal"):
            self.assertIn(bname, BOARD_THEMES)

        # Verify all 64 squares round-trip accurately through 3D perspective projection
        w, h = 860, 660
        for dr in range(8):
            for dc in range(8):
                tl, tr, br, bl, cx, cy, sq_s = get_square_quad_3d(dr, dc, w, h)
                self.assertGreater(sq_s, 20.0)
                self.assertLess(tl[1], bl[1])
                self.assertEqual(unproject_3d_point(cx, cy, w, h), (dr, dc))
        # Off-board clicks return None
        self.assertIsNone(unproject_3d_point(5, 5, w, h))


if __name__ == "__main__":
    unittest.main()
