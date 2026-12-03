"""Cross-device PWA server & Wi-Fi / Online Room Relay for Gambit Chess."""

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import random
import re
import shutil
import socket
import string
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, urlparse

from chess_utils import STANDARD_START_FEN, get_resource_path
from lan_net import DISCOVERY_PORT, DISCOVERY_PROBE, get_local_ip_addresses


class MobileRoomStore:
    """Thread-safe in-memory store for 2-player Wi-Fi, Hotspot & Online rooms."""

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

    def _prune_locked(self, now):
        stale = [k for k, v in self._rooms.items() if now - v["updated"] > 14400]
        for k in stale:
            self._rooms.pop(k, None)

    def create_room(
        self,
        host_color="WHITE",
        fen=None,
        host_name="Host",
        time_control="Untimed",
        chess960=False,
    ):
        with self._lock:
            now = time.time()
            self._prune_locked(now)

            color = (host_color or "WHITE").upper()
            if color == "RANDOM":
                color = random.choice(["WHITE", "BLACK"])
            guest_color = "BLACK" if color == "WHITE" else "WHITE"
            init_fen = fen or STANDARD_START_FEN
            code = self._gen_code()
            self._rooms[code] = {
                "code": code,
                "hostColor": color,
                "guestColor": guest_color,
                "hostName": str(host_name or "Host")[:24],
                "guestName": "",
                "guestJoined": False,
                "timeControl": str(time_control or "Untimed"),
                "chess960": bool(chess960),
                "initialFen": init_fen,
                "fen": init_fen,
                "moves": [],
                "events": [],
                "updated": now,
            }
            return {
                "code": code,
                "hostColor": color,
                "guestColor": guest_color,
                "hostName": self._rooms[code]["hostName"],
                "timeControl": self._rooms[code]["timeControl"],
                "chess960": self._rooms[code]["chess960"],
                "initialFen": init_fen,
                "fen": init_fen,
            }

    def join_room(self, code, guest_name="Guest"):
        with self._lock:
            room = self._rooms.get((code or "").strip().upper())
            if not room:
                return None
            room["guestJoined"] = True
            if guest_name:
                room["guestName"] = str(guest_name)[:24]
            room["updated"] = time.time()
            return self._snapshot_locked(room)

    def list_rooms(self):
        with self._lock:
            now = time.time()
            self._prune_locked(now)
            out = []
            for room in sorted(self._rooms.values(), key=lambda r: -r["updated"]):
                out.append({
                    "code": room["code"],
                    "hostName": room["hostName"],
                    "hostColor": room["hostColor"],
                    "guestColor": room["guestColor"],
                    "guestJoined": room["guestJoined"],
                    "timeControl": room["timeControl"],
                    "chess960": room["chess960"],
                    "moveCount": len(room["moves"]),
                })
            return out

    def add_move(self, code, uci, fen="", san="", w_clock=None, b_clock=None):
        with self._lock:
            room = self._rooms.get((code or "").strip().upper())
            if not room:
                return None
            entry = {"uci": uci, "fen": fen, "san": san}
            if isinstance(w_clock, (int, float)) and isinstance(b_clock, (int, float)):
                entry["wClock"] = float(w_clock)
                entry["bClock"] = float(b_clock)
            room["moves"].append(entry)
            if fen:
                room["fen"] = fen
            room["updated"] = time.time()
            return len(room["moves"])

    def add_event(self, code, sender, ev_type, payload=None):
        with self._lock:
            room = self._rooms.get((code or "").strip().upper())
            if not room:
                return None
            now = time.time()
            room["updated"] = now
            extra = dict(payload or {})
            if ev_type == "TAKEBACK_ACC" and room["moves"]:
                room["moves"].pop()
                if room["moves"]:
                    room["fen"] = room["moves"][-1].get("fen") or room["initialFen"]
                else:
                    room["fen"] = room["initialFen"]
            elif ev_type == "REMATCH_ACC":
                room["hostColor"], room["guestColor"] = room["guestColor"], room["hostColor"]
                new_fen = extra.get("initialFen") or room["initialFen"]
                room["initialFen"] = new_fen
                room["fen"] = new_fen
                room["moves"] = []
                extra["hostColor"] = room["hostColor"]
                extra["guestColor"] = room["guestColor"]
                extra["initialFen"] = new_fen
                extra["timeControl"] = room["timeControl"]

            seq = len(room["events"]) + 1
            ev = {
                "seq": seq,
                "sender": str(sender or "HOST"),
                "type": str(ev_type or ""),
                **extra,
            }
            room["events"].append(ev)
            return seq

    def _snapshot_locked(self, room):
        return {
            "code": room["code"],
            "hostColor": room["hostColor"],
            "guestColor": room["guestColor"],
            "hostName": room["hostName"],
            "guestName": room["guestName"],
            "guestJoined": room["guestJoined"],
            "timeControl": room["timeControl"],
            "chess960": room["chess960"],
            "initialFen": room["initialFen"],
            "fen": room["fen"],
            "moves": list(room["moves"]),
            "events": list(room["events"]),
        }

    def get_state(self, code):
        with self._lock:
            room = self._rooms.get((code or "").strip().upper())
            if not room:
                return None
            return self._snapshot_locked(room)


def get_mobile_web_dir():
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mobile")
    if os.path.isdir(local):
        return local
    return get_resource_path("mobile")


def detect_tunnel_binary():
    """Return ('cloudflared', path) or ('ssh', path) if available for internet sharing."""
    cf = shutil.which("cloudflared")
    if cf:
        return ("cloudflared", cf)
    ssh = shutil.which("ssh")
    if ssh:
        return ("ssh", ssh)
    return (None, None)


_TUNNEL_URL_RE = re.compile(
    r"https://(?!admin\.|www\.)[A-Za-z0-9.-]+\.(?:lhr\.life|localhost\.run|trycloudflare\.com)(?:/[^\s\"'<>]*)?",
    re.IGNORECASE,
)
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def extract_tunnel_url(line):
    """Extract a public https tunnel URL from cloudflared or localhost.run ssh output."""
    cleaned = _ANSI_RE.sub("", str(line or ""))
    match = _TUNNEL_URL_RE.search(cleaned)
    return match.group(0).rstrip(".,)") if match else None


class InternetTunnelManager:
    """Manages an optional public HTTPS tunnel (cloudflared or ssh localhost.run) for worldwide 1v1."""

    def __init__(self):
        self.process = None
        self.public_url = ""
        self._stop = False

    def start(self, local_port, on_url=None, on_error=None):
        self.stop()
        kind, binary = detect_tunnel_binary()
        if not binary:
            if on_error:
                on_error("Neither 'cloudflared' nor OpenSSH 'ssh' was found on PATH.")
            return False

        self._stop = False
        self.public_url = ""
        if kind == "cloudflared":
            cmd = [binary, "tunnel", "--url", f"http://127.0.0.1:{int(local_port)}"]
        else:
            null_hosts = "NUL" if os.name == "nt" else "/dev/null"
            cmd = [
                binary,
                "-T",
                "-o", "StrictHostKeyChecking=no",
                "-o", f"UserKnownHostsFile={null_hosts}",
                "-o", "ServerAliveInterval=30",
                "-o", "ExitOnForwardFailure=yes",
                "-R", f"80:127.0.0.1:{int(local_port)}",
                "nokey@localhost.run",
            ]

        kwargs = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "stdin": subprocess.DEVNULL,
            "text": True,
            "errors": "replace",
        }
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

        try:
            self.process = subprocess.Popen(cmd, **kwargs)
        except Exception as exc:
            if on_error:
                on_error(str(exc))
            return False

        def _reader():
            delivered = False
            proc = self.process
            try:
                while proc and not self._stop:
                    line = proc.stdout.readline()
                    if not line:
                        if proc.poll() is not None:
                            break
                        continue
                    url = extract_tunnel_url(line)
                    if url and not delivered:
                        delivered = True
                        self.public_url = url
                        if on_url:
                            on_url(url)
                if not delivered and not self._stop and on_error:
                    on_error("Tunnel closed before providing a public URL (check internet connection).")
            except Exception as exc:
                if not delivered and not self._stop and on_error:
                    on_error(str(exc))

        threading.Thread(target=_reader, daemon=True).start()
        return True

    def stop(self):
        self._stop = True
        self.public_url = ""
        proc = self.process
        self.process = None
        if proc is not None:
            try:
                proc.terminate()
                proc.wait(timeout=2)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass


def make_handler(web_dir, store):
    class GambitMobileHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=web_dir, **kwargs)

        def log_message(self, format, *args):
            return

        def _send_cors_headers(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")

        def do_OPTIONS(self):
            self.send_response(204)
            self._send_cors_headers()
            self.end_headers()

        def _send_json(self, code, payload):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self):
            length = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(length) if length > 0 else b"{}"
            return json.loads(body.decode("utf-8"))

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == "/api/health":
                self._send_json(200, {"ok": True, "app": "GambitChess"})
                return
            if parsed.path == "/api/room/list":
                self._send_json(200, {"rooms": store.list_rooms()})
                return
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
                res = store.create_room(
                    host_color=data.get("hostColor", "WHITE"),
                    fen=data.get("fen"),
                    host_name=data.get("hostName", "Host"),
                    time_control=data.get("timeControl", "Untimed"),
                    chess960=bool(data.get("chess960", False)),
                )
                self._send_json(200, res)
            elif parsed.path == "/api/room/join":
                res = store.join_room(data.get("code", ""), guest_name=data.get("guestName", "Guest"))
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
                    w_clock=data.get("wClock"),
                    b_clock=data.get("bClock"),
                )
                if cnt is None:
                    self._send_json(404, {"error": "Room not found"})
                else:
                    self._send_json(200, {"ok": True, "count": cnt})
            elif parsed.path == "/api/room/event":
                seq = store.add_event(
                    data.get("code", ""),
                    data.get("sender", "HOST"),
                    data.get("type", ""),
                    payload={k: v for k, v in data.items() if k not in ("code", "sender", "type")},
                )
                if seq is None:
                    self._send_json(404, {"error": "Room not found"})
                else:
                    self._send_json(200, {"ok": True, "seq": seq})
            else:
                self._send_json(404, {"error": "Unknown endpoint"})

    return GambitMobileHandler


def _start_mobile_udp_beacon(actual_port):
    try:
        dsock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        dsock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        dsock.bind(("", DISCOVERY_PORT))
        dsock.settimeout(0.5)
    except OSError:
        return None

    stop_evt = threading.Event()
    reply = json.dumps(
        {
            "app": "GambitChess",
            "kind": "pc_mobile_relay",
            "host": socket.gethostname(),
            "port": actual_port,
        },
        separators=(",", ":"),
    ).encode("utf-8")

    def _loop():
        while not stop_evt.is_set():
            try:
                data, addr = dsock.recvfrom(1024)
            except socket.timeout:
                continue
            except OSError:
                break
            if data.strip() == DISCOVERY_PROBE:
                try:
                    dsock.sendto(reply, addr)
                except OSError:
                    pass
        try:
            dsock.close()
        except OSError:
            pass

    threading.Thread(target=_loop, daemon=True).start()
    return stop_evt


def start_mobile_server(host="0.0.0.0", port=8080, web_dir=None, store=None, enable_discovery=None):
    target_dir = web_dir or get_mobile_web_dir()
    room_store = store or MobileRoomStore()
    handler_cls = make_handler(target_dir, room_store)
    server = ThreadingHTTPServer((host, int(port)), handler_cls)
    actual_port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    use_disc = (host != "127.0.0.1") if enable_discovery is None else bool(enable_discovery)
    beacon_stop = _start_mobile_udp_beacon(actual_port) if use_disc else None
    if beacon_stop is not None:
        orig_close = server.server_close

        def _wrapped_close():
            beacon_stop.set()
            orig_close()

        server.server_close = _wrapped_close

    return server, actual_port, room_store


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    server, actual_port, _ = start_mobile_server(port=port)
    ips = get_local_ip_addresses()
    print("=== Gambit Chess Mobile & Cross-Play Server ===")
    print(f"Open on this PC:   http://127.0.0.1:{actual_port}")
    for ip in ips:
        print(f"Open on Mobile:    http://{ip}:{actual_port}")
    print("Tip: Connect phone & PC to the same Wi-Fi or Hotspot, open the URL above, and tap 'Add to Home Screen' / 'Install'.")
    print("Cross-device Room Relay API is active on /api/room/*")
    print("Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1.0)
    except KeyboardInterrupt:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
