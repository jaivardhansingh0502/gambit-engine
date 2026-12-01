"""Local mobile PWA server & lightweight Wi-Fi/Hotspot 1v1 room relay for Gambit Chess."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import random
import string
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

from chess_utils import get_resource_path
from lan_net import get_local_ip_addresses


class MobileRoomStore:
    """Thread-safe in-memory store for 2-player Wi-Fi/Hotspot mobile rooms."""

    def __init__(self):
        self._lock = threading.Lock()
        self._rooms = {}

    def _gen_code(self):
        chars = string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789"
        for _ in range(40):
            code = "".join(random.choice(chars) for _ in range(4))
            if code not in self._rooms:
                return code
        return "".join(random.choice(chars) for _ in range(6))

    def create_room(self, host_color="WHITE", fen=None):
        with self._lock:
            now = time.time()
            # Prune rooms idle for > 4 hours
            stale = [k for k, v in self._rooms.items() if now - v["updated"] > 14400]
            for k in stale:
                self._rooms.pop(k, None)

            color = host_color.upper() if host_color else "WHITE"
            if color == "RANDOM":
                color = random.choice(["WHITE", "BLACK"])
            guest_color = "BLACK" if color == "WHITE" else "WHITE"
            code = self._gen_code()
            self._rooms[code] = {
                "code": code,
                "hostColor": color,
                "guestColor": guest_color,
                "fen": fen,
                "moves": [],
                "updated": now,
            }
            return {
                "code": code,
                "hostColor": color,
                "guestColor": guest_color,
                "fen": fen,
            }

    def join_room(self, code):
        with self._lock:
            room = self._rooms.get((code or "").strip().upper())
            if not room:
                return None
            room["updated"] = time.time()
            return {
                "code": room["code"],
                "hostColor": room["hostColor"],
                "guestColor": room["guestColor"],
                "fen": room["fen"],
                "moves": list(room["moves"]),
            }

    def add_move(self, code, uci, fen="", san=""):
        with self._lock:
            room = self._rooms.get((code or "").strip().upper())
            if not room:
                return None
            room["moves"].append({"uci": uci, "fen": fen, "san": san})
            if fen:
                room["fen"] = fen
            room["updated"] = time.time()
            return len(room["moves"])

    def get_state(self, code):
        with self._lock:
            room = self._rooms.get((code or "").strip().upper())
            if not room:
                return None
            return {
                "code": room["code"],
                "hostColor": room["hostColor"],
                "guestColor": room["guestColor"],
                "fen": room["fen"],
                "moves": list(room["moves"]),
            }


def get_mobile_web_dir():
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mobile")
    if os.path.isdir(local):
        return local
    return get_resource_path("mobile")


def make_handler(web_dir, store):
    class GambitMobileHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=web_dir, **kwargs)

        def log_message(self, format, *args):
            return

        def _send_json(self, code, payload):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self):
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(body.decode("utf-8"))

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == "/api/room/state":
                qs = parse_qs(parsed.query)
                code = (qs.get("code") or [""])[0]
                st = store.get_state(code)
                if not st:
                    self._send_json(404, {"error": "Room not found"})
                else:
                    self._send_json(200, st)
                return
            if parsed.path in ("/", ""):
                self.path = "/index.html"
            super().do_GET()

        def do_POST(self):
            parsed = urlparse(self.path)
            try:
                data = self._read_json()
            except Exception:
                self._send_json(400, {"error": "Invalid JSON"})
                return

            if parsed.path == "/api/room/create":
                res = store.create_room(data.get("hostColor", "WHITE"), data.get("fen"))
                self._send_json(200, res)
            elif parsed.path == "/api/room/join":
                res = store.join_room(data.get("code", ""))
                if not res:
                    self._send_json(404, {"error": "Room not found"})
                else:
                    self._send_json(200, res)
            elif parsed.path == "/api/room/move":
                cnt = store.add_move(
                    data.get("code", ""),
                    data.get("uci", ""),
                    data.get("fen", ""),
                    data.get("san", ""),
                )
                if cnt is None:
                    self._send_json(404, {"error": "Room not found"})
                else:
                    self._send_json(200, {"ok": True, "count": cnt})
            else:
                self._send_json(404, {"error": "Unknown endpoint"})

    return GambitMobileHandler


def start_mobile_server(host="0.0.0.0", port=8080, web_dir=None, store=None):
    target_dir = web_dir or get_mobile_web_dir()
    room_store = store or MobileRoomStore()
    handler_cls = make_handler(target_dir, room_store)
    server = ThreadingHTTPServer((host, int(port)), handler_cls)
    actual_port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, actual_port, room_store


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    server, actual_port, _ = start_mobile_server(port=port)
    ips = get_local_ip_addresses()
    print("=== Gambit Chess Mobile Server ===")
    print(f"Open on this PC:   http://127.0.0.1:{actual_port}")
    for ip in ips:
        print(f"Open on Mobile:    http://{ip}:{actual_port}")
    print("Tip: Connect phone & PC to the same Wi-Fi or Hotspot, open the URL above, and tap 'Add to Home Screen' / 'Install'.")
    print("Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
