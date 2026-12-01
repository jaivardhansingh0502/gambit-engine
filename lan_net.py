"""Lightweight LAN / peer-to-peer TCP/JSON transport for Gambit Chess."""

import json
import socket
import threading


DEFAULT_LAN_PORT = 47291


def get_local_ip_addresses():
    """Return likely LAN IPv4 addresses for display to a hosting player."""
    ips = []
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("192.0.2.1", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                ips.append(ip)
        finally:
            sock.close()
    except Exception:
        pass

    try:
        host_ips = socket.gethostbyname_ex(socket.gethostname())[2]
        for ip in host_ips:
            if "." in ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass

    if not ips:
        ips.append("127.0.0.1")
    return ips


def parse_lan_address(text, default_port=DEFAULT_LAN_PORT):
    """Parse 'host[:port]' or IPv4 address strings into (host, port)."""
    raw = str(text or "").strip()
    if not raw:
        raise ValueError("Host address is required.")
    if ":" in raw and raw.count(":") == 1:
        host, port_s = raw.split(":", 1)
        host = host.strip()
        port = int(port_s.strip())
    else:
        host = raw
        port = int(default_port)
    if not host:
        raise ValueError("Host address cannot be empty.")
    if not (1 <= port <= 65535):
        raise ValueError("Port must be between 1 and 65535.")
    return host, port


class LANSession:
    """Bidirectional newline-delimited JSON TCP session (host or client)."""

    def __init__(self, on_message=None, on_connect=None, on_disconnect=None):
        self.on_message = on_message
        self.on_connect = on_connect
        self.on_disconnect = on_disconnect
        self._server_sock = None
        self._peer_sock = None
        self._send_lock = threading.Lock()
        self._closed = False
        self.is_host = False
        self.bound_port = None
        self.peer_address = None

    @property
    def connected(self):
        return (self._peer_sock is not None) and (not self._closed)

    def start_host(self, port=DEFAULT_LAN_PORT, bind_ip="0.0.0.0"):
        """Bind TCP server socket and accept one remote peer in the background."""
        self.close()
        self._closed = False
        self.is_host = True

        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((bind_ip, int(port)))
        srv.listen(1)
        srv.settimeout(0.5)
        self._server_sock = srv
        self.bound_port = srv.getsockname()[1]

        threading.Thread(target=self._accept_loop, daemon=True).start()
        return self.bound_port

    def _accept_loop(self):
        while not self._closed and self._server_sock is not None:
            try:
                conn, addr = self._server_sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            conn.settimeout(0.5)
            self._peer_sock = conn
            self.peer_address = f"{addr[0]}:{addr[1]}"
            try:
                self._server_sock.close()
            except OSError:
                pass
            self._server_sock = None

            if self.on_connect:
                self.on_connect(self.peer_address)
            self._recv_loop(conn)
            break

    def connect(self, host, port=DEFAULT_LAN_PORT, timeout=6.0):
        """Connect as a guest client to a hosting Gambit Chess instance."""
        self.close()
        self._closed = False
        self.is_host = False

        conn = socket.create_connection((host, int(port)), timeout=float(timeout))
        conn.settimeout(0.5)
        self._peer_sock = conn
        self.peer_address = f"{host}:{int(port)}"
        if self.on_connect:
            self.on_connect(self.peer_address)
        threading.Thread(target=self._recv_loop, args=(conn,), daemon=True).start()

    def _recv_loop(self, conn):
        buffer = b""
        reason = "Connection closed"
        while not self._closed:
            try:
                chunk = conn.recv(4096)
            except socket.timeout:
                continue
            except OSError as exc:
                reason = str(exc) or "Connection lost"
                break

            if not chunk:
                reason = "Opponent disconnected"
                break

            buffer += chunk
            while b"\n" in buffer:
                line, buffer = buffer.split(b"\n", 1)
                text = line.decode("utf-8", errors="replace").strip()
                if not text:
                    continue
                try:
                    payload = json.loads(text)
                except json.JSONDecodeError:
                    continue
                if isinstance(payload, dict) and self.on_message:
                    self.on_message(payload)

        was_closed = self._closed
        self._peer_sock = None
        try:
            conn.close()
        except OSError:
            pass
        if not was_closed and self.on_disconnect:
            self.on_disconnect(reason)

    def send(self, msg_type, **fields):
        """Send a JSON packet to the connected peer."""
        sock = self._peer_sock
        if sock is None or self._closed:
            return False
        payload = {"type": msg_type, **fields}
        raw = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        with self._send_lock:
            try:
                sock.sendall(raw)
                return True
            except OSError:
                return False

    def close(self):
        """Close active server and peer sockets safely."""
        self._closed = True
        for sock in (self._peer_sock, self._server_sock):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        self._peer_sock = None
        self._server_sock = None
        self.peer_address = None
