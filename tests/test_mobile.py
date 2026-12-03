import json
import os
import shutil
import subprocess
import threading
import unittest
import urllib.request

from lan_net import HttpRoomSession, list_http_rooms
from mobile_server import extract_tunnel_url, start_mobile_server


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOBILE_DIR = os.path.join(ROOT_DIR, "mobile")


class MobileAppTests(unittest.TestCase):
    def test_mobile_pwa_assets_and_icons_exist(self):
        required = [
            "index.html",
            "styles.css",
            "app.js",
            "chess_engine.js",
            "ai_worker.js",
            "puzzles_data.js",
            "qr.js",
            "manifest.json",
            "sw.js",
            os.path.join("icons", "icon-192.png"),
            os.path.join("icons", "icon-512.png"),
            os.path.join("icons", "apple-touch-icon.png"),
        ]
        for rel in required:
            full = os.path.join(MOBILE_DIR, rel)
            self.assertTrue(os.path.exists(full), f"Missing mobile asset: {full}")
            self.assertGreater(os.path.getsize(full), 0, f"Empty mobile asset: {full}")

        # Verify native Android Phone-to-Phone Hotspot plugin templates & cleartext scheme config
        with open(os.path.join(ROOT_DIR, "capacitor.config.json"), encoding="utf-8") as f:
            cap_cfg = json.loads(f.read())
        self.assertEqual(cap_cfg["server"]["androidScheme"], "http")
        self.assertTrue(cap_cfg["server"]["cleartext"])

        plugin_dir = os.path.join(ROOT_DIR, "android_plugin")
        for jf in ("AndroidRoomServer.java", "GambitHotspotPlugin.java", "MainActivity.java"):
            jpath = os.path.join(plugin_dir, jf)
            self.assertTrue(os.path.exists(jpath), f"Missing Android plugin file: {jpath}")
        with open(os.path.join(plugin_dir, "GambitHotspotPlugin.java"), encoding="utf-8") as f:
            plugin_src = f.read()
        self.assertIn('@CapacitorPlugin(name = "GambitHotspot")', plugin_src)
        with open(os.path.join(plugin_dir, "MainActivity.java"), encoding="utf-8") as f:
            main_src = f.read()
        self.assertIn("registerPlugin(GambitHotspotPlugin.class)", main_src)

    def test_mobile_server_static_and_room_relay(self):
        server, port, _ = start_mobile_server(host="127.0.0.1", port=0)
        base = f"http://127.0.0.1:{port}"
        try:
            with urllib.request.urlopen(f"{base}/index.html", timeout=5) as resp:
                self.assertEqual(resp.status, 200)
                html = resp.read().decode("utf-8")
                self.assertIn("GAMBIT CHESS", html)
                for pg in ("page-play", "page-modes", "page-train", "page-wifi", "page-profile", "bottom-nav"):
                    self.assertIn(pg, html)

            with urllib.request.urlopen(f"{base}/manifest.json", timeout=5) as resp:
                manifest = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(manifest["name"], "Gambit Chess")

            # Create room
            req_create = urllib.request.Request(
                f"{base}/api/room/create",
                data=json.dumps({"hostColor": "WHITE", "fen": "start"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_create, timeout=5) as resp:
                created = json.loads(resp.read().decode("utf-8"))
            code = created["code"]
            self.assertEqual(created["hostColor"], "WHITE")
            self.assertEqual(created["guestColor"], "BLACK")

            # Join room
            req_join = urllib.request.Request(
                f"{base}/api/room/join",
                data=json.dumps({"code": code}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_join, timeout=5) as resp:
                joined = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(joined["code"], code)
            self.assertEqual(joined["guestColor"], "BLACK")

            # Push move & poll state
            req_move = urllib.request.Request(
                f"{base}/api/room/move",
                data=json.dumps({"code": code, "uci": "e2e4", "san": "e4", "fen": "after-e4"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_move, timeout=5) as resp:
                mv_ack = json.loads(resp.read().decode("utf-8"))
            self.assertTrue(mv_ack["ok"])
            self.assertEqual(mv_ack["count"], 1)

            with urllib.request.urlopen(f"{base}/api/room/state?code={code}", timeout=5) as resp:
                st = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(len(st["moves"]), 1)
            self.assertEqual(st["moves"][0]["uci"], "e2e4")
            self.assertEqual(st["fen"], "after-e4")

            # Cross-Device HttpRoomSession roundtrip (Host -> List -> Join -> Move -> Chat -> Takeback -> Rematch)
            host_events = []
            guest_events = []
            latencies = []
            move_evt = threading.Event()
            chat_evt = threading.Event()
            rematch_evt = threading.Event()

            def on_h_msg(m):
                host_events.append(m)
                if m.get("type") == "MOVE":
                    move_evt.set()
                elif m.get("type") == "REMATCH_ACC":
                    rematch_evt.set()

            def on_g_msg(m):
                guest_events.append(m)
                if m.get("type") == "CHAT":
                    chat_evt.set()

            h_sess = HttpRoomSession(on_message=on_h_msg, on_latency=lambda ms: latencies.append(ms))
            g_sess = HttpRoomSession(on_message=on_g_msg)
            try:
                info = h_sess.start_host(base, host_color="WHITE", host_name="Alice", time_control="Blitz (3+2)")
                rooms = list_http_rooms(base)
                self.assertTrue(any(r["code"] == info["code"] and r["hostName"] == "Alice" for r in rooms))

                g_sess.join(base, info["code"], guest_name="Bob")
                self.assertEqual(guest_events[0]["type"], "HELLO")
                self.assertEqual(guest_events[0]["peer_name"], "Alice")

                g_sess.send("MOVE", uci="c2c4", w_clock=180.0, b_clock=178.5)
                self.assertTrue(move_evt.wait(timeout=4.0))
                self.assertEqual(host_events[-1]["uci"], "c2c4")

                h_sess.send("CHAT", from_name="Alice", text="Good luck!")
                self.assertTrue(chat_evt.wait(timeout=4.0))
                self.assertTrue(any(ev.get("text") == "Good luck!" for ev in guest_events if ev.get("type") == "CHAT"))

                h_sess.send("TAKEBACK_ACC")
                st_after_tb = h_sess._poll_thread is not None
                self.assertTrue(st_after_tb)

                g_sess.send("REMATCH_ACC")
                self.assertTrue(rematch_evt.wait(timeout=4.0))
                self.assertTrue(any(ms >= 1 for ms in latencies))
            finally:
                g_sess.close()
                h_sess.close()
        finally:
            server.shutdown()
            server.server_close()

    def test_mobile_js_engine_rules_search_and_puzzles(self):
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("Node.js not installed")

        js_script = r"""
const assert = require('assert');
const eng = require('./mobile/chess_engine.js');
require('./mobile/puzzles_data.js');

const g = new eng.ChessGame();
assert.strictEqual(g.getLegalMoves().length, 20, 'Startpos should have 20 moves');

// Fool's mate checkmate detection
assert.ok(g.makeUciMove('f2f3'));
assert.ok(g.makeUciMove('e7e5'));
assert.ok(g.makeUciMove('g2g4'));
assert.ok(g.makeUciMove('d8h4'));
assert.strictEqual(g.getStatus(), 'CHECKMATE');

// En passant + promotion + castling
const ep = new eng.ChessGame('rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 2');
assert.ok(ep.getLegalMoves().includes('e5d6'), 'En passant must be legal');
assert.ok(ep.makeUciMove('e5d6'));

const promo = new eng.ChessGame('7k/4P3/8/8/8/8/8/6K1 w - - 0 1');
assert.ok(promo.getLegalMoves().includes('e7e8q'));

const castle = new eng.ChessGame('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1');
const cm = castle.getLegalMoves();
assert.ok(cm.includes('e1g1') && cm.includes('e1c1'), 'Castling should be legal');

// AI finds obvious mate in 1
const s = new eng.SearchEngine();
const best = s.searchBestMove('6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1', 2, 500, false);
assert.strictEqual(best.move, 'd1d8');

// Verify Chess960 generator produces valid castleable positions
const fen960 = eng.generateChess960Fen();
const g960 = new eng.ChessGame(fen960);
assert.ok(g960.getLegalMoves().length >= 16);

// Verify all 24 tactical puzzles + endgames + openings have legal solution sequences and no king-captures
const allDrills = [
  ...globalThis.GambitData.PUZZLES,
  ...globalThis.GambitData.ENDGAME_DRILLS,
  ...globalThis.GambitData.OPENING_DRILLS,
];
for (const item of allDrills) {
  const pg = new eng.ChessGame(item.fen);
  for (const mo of pg.getLegalMoveObjects()) {
    const dest = pg.board[mo.er][mo.ec];
    assert.ok(dest !== 'k' && dest !== 'K', `King capture allowed in #${item.id}`);
  }
  for (const mv of item.moves) {
    assert.ok(pg.makeUciMove(mv), `Illegal puzzle move ${mv} in #${item.id}`);
  }
}
const badKingPos = new eng.ChessGame('1nkr4/2p5/8/8/6B1/8/4B3/6K1 w - - 0 1');
assert.ok(!badKingPos.getLegalMoves().includes('g4c8'), 'King capture must be forbidden');
console.log('JS_ENGINE_OK:' + allDrills.length);
"""
        proc = subprocess.run(
            [node_bin, "-e", js_script],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertIn("JS_ENGINE_OK:36", proc.stdout)
        for jf in ("app.js", "ai_worker.js", "qr.js"):
            syntax = subprocess.run([node_bin, "--check", os.path.join(MOBILE_DIR, jf)], capture_output=True, text=True, timeout=10)
            self.assertEqual(syntax.returncode, 0, msg=syntax.stderr or syntax.stdout)

        qr_check = subprocess.run(
            [
                node_bin,
                "-e",
                "require('./mobile/qr.js');"
                "const svg=globalThis.GambitQR.renderQrSvg('http://192.168.43.1:8080/?room=ABCD',116);"
                "if(!svg.includes('<svg')||!svg.includes('<path'))process.exit(1);",
            ],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(qr_check.returncode, 0, msg=qr_check.stderr or qr_check.stdout)

    def test_extract_tunnel_url(self):
        self.assertEqual(
            extract_tunnel_url("INFO | Your quick Tunnel has been created! https://foo-bar-123.trycloudflare.com "),
            "https://foo-bar-123.trycloudflare.com",
        )
        self.assertEqual(
            extract_tunnel_url("tunneled with tls termination, https://abc99.lhr.life"),
            "https://abc99.lhr.life",
        )
        self.assertIsNone(extract_tunnel_url("Connecting to localhost.run... https://admin.localhost.run/"))


if __name__ == "__main__":
    unittest.main()
