"""Direct USB-C / Thunderbolt / LAN TCP & Serial peer-to-peer transport for Gambit Chess."""

import glob
import json
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

if os.name == "nt":
    import ctypes
    from ctypes import wintypes
    import msvcrt
    import winreg
else:
    import select
    import termios


DEFAULT_LAN_PORT = 47291
DISCOVERY_PORT = 47292
DISCOVERY_PROBE = b"GAMBIT_DISCOVER_V1"


def is_link_local_ip(ip):
    """Return True if IPv4 address is APIPA/link-local (169.254.x.x, typical of USB4/Thunderbolt P2P)."""
    return str(ip or "").startswith("169.254.")


def is_private_wifi_ip(ip):
    """Return True if IPv4 is a typical Wi-Fi / LAN / Mobile Hotspot address (192.168.*, 10.*, 172.16-31.*)."""
    s = str(ip or "")
    if s.startswith("192.168.") or s.startswith("10."):
        return True
    if s.startswith("172."):
        try:
            second = int(s.split(".")[1])
            return 16 <= second <= 31
        except (IndexError, ValueError):
            return False
    return False


def get_local_ip_addresses():
    """Return likely IPv4 addresses sorted with primary Wi-Fi/Hotspot IPs first, then link-local."""
    ips = []

    def _add(ip):
        if ip and "." in ip and not ip.startswith("127.") and ip not in ips:
            ips.append(ip)

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.connect(("192.0.2.1", 80))
            _add(sock.getsockname()[0])
        finally:
            sock.close()
    except Exception:
        pass

    def _resolve_hostname_ips():
        try:
            host = socket.gethostname()
            for info in socket.getaddrinfo(host, None, socket.AF_INET):
                _add(info[4][0])
        except Exception:
            pass
        try:
            host = socket.gethostname()
            for ip in socket.gethostbyname_ex(host)[2]:
                _add(ip)
        except Exception:
            pass

    dns_thread = threading.Thread(target=_resolve_hostname_ips, daemon=True)
    dns_thread.start()
    dns_thread.join(timeout=0.35)

    if not ips:
        return ["127.0.0.1"]

    def _rank(ip):
        if ip.startswith("192.168."):
            return (0, ips.index(ip))
        if ip.startswith("10."):
            return (1, ips.index(ip))
        if is_private_wifi_ip(ip):
            return (2, ips.index(ip))
        if is_link_local_ip(ip):
            return (3, ips.index(ip))
        return (4, ips.index(ip))

    return sorted(ips, key=_rank)


def _broadcast_targets(local_ips=None):
    targets = {"255.255.255.255", "169.254.255.255"}
    ips = local_ips if local_ips is not None else get_local_ip_addresses()
    for ip in ips:
        parts = ip.split(".")
        if len(parts) == 4:
            targets.add(f"{parts[0]}.{parts[1]}.{parts[2]}.255")
    return list(targets)


def discover_lan_hosts(timeout=1.1, discovery_port=DISCOVERY_PORT):
    """Broadcast UDP discovery probes across default and per-adapter Wi-Fi/Hotspot/Cable interfaces."""
    found = {}
    sockets = []
    main_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sockets.append(main_sock)

    try:
        local_ips = get_local_ip_addresses()
        main_sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        main_sock.setblocking(False)
        targets = _broadcast_targets(local_ips) + ["127.0.0.1"]

        # Also bind per-interface sender sockets so Hotspot/Wi-Fi adapters emit probes even if VPN/Ethernet is primary
        for local_ip in local_ips:
            if local_ip == "127.0.0.1":
                continue
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                s.bind((local_ip, 0))
                s.setblocking(False)
                sockets.append(s)
            except OSError:
                pass

        for s in sockets:
            for target in targets:
                try:
                    s.sendto(DISCOVERY_PROBE, (target, int(discovery_port)))
                except OSError:
                    pass

        deadline = time.monotonic() + float(timeout)
        while time.monotonic() < deadline:
            remaining = max(0.02, deadline - time.monotonic())
            try:
                if os.name == "nt":
                    # Wait gently then drain non-blocking sockets
                    import select as _sel
                    readable, _, _ = _sel.select(sockets, [], [], min(0.15, remaining))
                else:
                    readable, _, _ = select.select(sockets, [], [], min(0.15, remaining))
            except Exception:
                readable = sockets

            for s in readable:
                while True:
                    try:
                        data, addr = s.recvfrom(2048)
                    except (BlockingIOError, OSError):
                        break
                    try:
                        info = json.loads(data.decode("utf-8", errors="replace"))
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(info, dict) or info.get("app") != "GambitChess":
                        continue
                    tcp_port = int(info.get("port", DEFAULT_LAN_PORT))
                    sender_ip = addr[0]
                    key = (sender_ip, tcp_port)
                    found[key] = {
                        "host_name": str(info.get("host") or sender_ip),
                        "ip": sender_ip,
                        "port": tcp_port,
                        "link_local": is_link_local_ip(sender_ip),
                        "chess960": bool(info.get("chess960", False)),
                        "kind": str(info.get("kind") or "tcp"),
                        "rooms": list(info.get("rooms")) if isinstance(info.get("rooms"), list) else [],
                    }
    finally:
        for s in sockets:
            try:
                s.close()
            except OSError:
                pass

    return sorted(
        found.values(),
        key=lambda item: (not item["link_local"], item["host_name"], item["ip"]),
    )


def parse_lan_address(text, default_port=DEFAULT_LAN_PORT):
    """Parse 'host[:port]' or IPv4/hostname strings into (host, port)."""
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


def list_serial_ports():
    """List available serial / USB-C UART bridge ports on Windows, macOS, or Linux."""
    ports = []
    if os.name == "nt":
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM"
            ) as key:
                idx = 0
                while True:
                    try:
                        _, val, _ = winreg.EnumValue(key, idx)
                        if isinstance(val, str) and val not in ports:
                            ports.append(val)
                        idx += 1
                    except OSError:
                        break
        except OSError:
            pass
    elif sys.platform == "darwin":
        for pat in ("/dev/cu.usb*", "/dev/cu.SLAB*", "/dev/cu.wchusb*", "/dev/cu.*"):
            for match in sorted(glob.glob(pat)):
                if "Bluetooth" not in match and match not in ports:
                    ports.append(match)
    else:
        for pat in ("/dev/ttyUSB*", "/dev/ttyACM*", "/dev/ttyS*"):
            for match in sorted(glob.glob(pat)):
                if match not in ports:
                    ports.append(match)
    return sorted(ports)


class LANSession:
    """Bidirectional newline-delimited JSON TCP session with UDP discovery support."""

    def __init__(self, on_message=None, on_connect=None, on_disconnect=None):
        self.on_message = on_message
        self.on_connect = on_connect
        self.on_disconnect = on_disconnect
        self._server_sock = None
        self._peer_sock = None
        self._discovery_sock = None
        self._send_lock = threading.Lock()
        self._closed = False
        self.is_host = False
        self.bound_port = None
        self.peer_address = None
        self._discovery_meta = {}

    @property
    def connected(self):
        return (self._peer_sock is not None) and (not self._closed)

    def start_host(
        self,
        port=DEFAULT_LAN_PORT,
        bind_ip="0.0.0.0",
        enable_discovery=True,
        discovery_port=DISCOVERY_PORT,
        chess960=False,
    ):
        """Bind TCP server socket, answer UDP discovery probes, and accept a peer."""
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
        self._discovery_meta = {
            "app": "GambitChess",
            "host": socket.gethostname(),
            "port": self.bound_port,
            "chess960": bool(chess960),
        }

        if enable_discovery:
            self._start_discovery_responder(discovery_port)

        threading.Thread(target=self._accept_loop, daemon=True).start()
        return self.bound_port

    def _start_discovery_responder(self, discovery_port):
        try:
            dsock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            dsock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            dsock.bind(("", int(discovery_port)))
            dsock.settimeout(0.5)
            self._discovery_sock = dsock
        except OSError:
            self._discovery_sock = None
            return

        def _loop():
            reply = json.dumps(self._discovery_meta, separators=(",", ":")).encode("utf-8")
            while not self._closed and self._server_sock is not None and self._discovery_sock is not None:
                try:
                    data, addr = self._discovery_sock.recvfrom(1024)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if data.strip() == DISCOVERY_PROBE:
                    try:
                        self._discovery_sock.sendto(reply, addr)
                    except OSError:
                        pass

        threading.Thread(target=_loop, daemon=True).start()

    def _stop_discovery(self):
        dsock = self._discovery_sock
        self._discovery_sock = None
        if dsock is not None:
            try:
                dsock.close()
            except OSError:
                pass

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
            self._stop_discovery()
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
        """Close active discovery, server, and peer sockets safely."""
        self._closed = True
        self._stop_discovery()
        for sock in (self._peer_sock, self._server_sock):
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
        self._peer_sock = None
        self._server_sock = None
        self.peer_address = None


if os.name == "nt":
    class _DCB(ctypes.Structure):
        _fields_ = [
            ("DCBlength", wintypes.DWORD),
            ("BaudRate", wintypes.DWORD),
            ("fBits", wintypes.DWORD),
            ("wReserved", wintypes.WORD),
            ("XonLim", wintypes.WORD),
            ("XoffLim", wintypes.WORD),
            ("ByteSize", ctypes.c_ubyte),
            ("Parity", ctypes.c_ubyte),
            ("StopBits", ctypes.c_ubyte),
            ("XonChar", ctypes.c_char),
            ("XoffChar", ctypes.c_char),
            ("ErrorChar", ctypes.c_char),
            ("EofChar", ctypes.c_char),
            ("EvtChar", ctypes.c_char),
            ("wReserved1", wintypes.WORD),
        ]

    class _COMMTIMEOUTS(ctypes.Structure):
        _fields_ = [
            ("ReadIntervalTimeout", wintypes.DWORD),
            ("ReadTotalTimeoutMultiplier", wintypes.DWORD),
            ("ReadTotalTimeoutConstant", wintypes.DWORD),
            ("WriteTotalTimeoutMultiplier", wintypes.DWORD),
            ("WriteTotalTimeoutConstant", wintypes.DWORD),
        ]


class SerialSession:
    """Stdlib USB-C Serial / UART (COM port or /dev/tty*) JSON session matching LANSession."""

    def __init__(self, on_message=None, on_connect=None, on_disconnect=None):
        self.on_message = on_message
        self.on_connect = on_connect
        self.on_disconnect = on_disconnect
        self._send_lock = threading.Lock()
        self._closed = False
        self._connected = False
        self._handle = None
        self._fd = None
        self._recv_thread = None
        self._read_fn = None
        self._write_fn = None
        self._close_fn = None
        self.is_host = False
        self.peer_address = None

    @property
    def connected(self):
        return self._connected and (not self._closed)

    def open_port(self, port_name, baudrate=115200, is_host=False):
        """Open a hardware COM / TTY serial bridge port using pure OS APIs."""
        self.close()
        self._closed = False
        self.is_host = bool(is_host)
        port_name = str(port_name or "").strip()
        if not port_name:
            raise ValueError("Serial port name is required.")

        if os.name == "nt":
            k32 = ctypes.windll.kernel32
            dev_path = port_name if port_name.startswith("\\\\.\\") else f"\\\\.\\{port_name}"
            INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
            h = k32.CreateFileW(dev_path, 0x80000000 | 0x40000000, 0, None, 3, 0, None)
            if h == INVALID_HANDLE_VALUE or not h:
                raise OSError(f"Cannot open serial port {port_name}")

            dcb = _DCB()
            dcb.DCBlength = ctypes.sizeof(_DCB)
            if not k32.GetCommState(h, ctypes.byref(dcb)):
                k32.CloseHandle(h)
                raise OSError(f"GetCommState failed for {port_name}")
            dcb.BaudRate = int(baudrate)
            dcb.ByteSize = 8
            dcb.Parity = 0
            dcb.StopBits = 0
            if not k32.SetCommState(h, ctypes.byref(dcb)):
                k32.CloseHandle(h)
                raise OSError(f"SetCommState failed for {port_name}")

            timeouts = _COMMTIMEOUTS(50, 0, 150, 0, 1000)
            k32.SetCommTimeouts(h, ctypes.byref(timeouts))
            self._handle = h

            def _win_read():
                buf = ctypes.create_string_buffer(2048)
                n_read = wintypes.DWORD(0)
                ok = k32.ReadFile(h, buf, 2048, ctypes.byref(n_read), None)
                if not ok:
                    raise OSError("Serial ReadFile error")
                return None if n_read.value == 0 else buf.raw[: n_read.value]

            def _win_write(data):
                n_written = wintypes.DWORD(0)
                buf = ctypes.create_string_buffer(data, len(data))
                if not k32.WriteFile(h, buf, len(data), ctypes.byref(n_written), None):
                    raise OSError("Serial WriteFile error")

            def _win_close():
                if self._handle is not None:
                    k32.CloseHandle(self._handle)
                    self._handle = None

            self._read_fn = _win_read
            self._write_fn = _win_write
            self._close_fn = _win_close
        else:
            fd = os.open(port_name, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            try:
                attrs = termios.tcgetattr(fd)
                baud_const = getattr(termios, f"B{int(baudrate)}", termios.B115200)
                attrs[0] &= ~(termios.IGNBRK | termios.BRKINT | termios.PARMRK | termios.ISTRIP | termios.INLCR | termios.IGNCR | termios.ICRNL | termios.IXON)
                attrs[1] &= ~termios.OPOST
                attrs[2] &= ~(termios.CSIZE | termios.PARENB)
                attrs[2] |= termios.CS8 | termios.CREAD | termios.CLOCAL
                attrs[3] &= ~(termios.ECHO | termios.ECHONL | termios.ICANON | termios.ISIG | termios.IEXTEN)
                attrs[4] = baud_const
                attrs[5] = baud_const
                termios.tcsetattr(fd, termios.TCSANOW, attrs)
            except Exception:
                os.close(fd)
                raise

            self._fd = fd

            def _posix_read():
                rlist, _, _ = select.select([fd], [], [], 0.25)
                if not rlist:
                    return None
                return os.read(fd, 2048)

            def _posix_write(data):
                view = memoryview(data)
                while view:
                    wrote = os.write(fd, view)
                    view = view[wrote:]

            def _posix_close():
                if self._fd is not None:
                    os.close(self._fd)
                    self._fd = None

            self._read_fn = _posix_read
            self._write_fn = _posix_write
            self._close_fn = _posix_close

        self._connected = True
        self.peer_address = f"Serial:{port_name}"
        if self.on_connect:
            self.on_connect(self.peer_address)
        self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._recv_thread.start()
        return port_name

    def open_pipe_fds(self, read_fd, write_fd, is_host=False, label="Pipe"):
        """Attach raw non-blocking file descriptors safely across Windows and POSIX."""
        self.close()
        self._closed = False
        self.is_host = bool(is_host)

        if os.name == "nt":
            k32 = ctypes.windll.kernel32
            pipe_h = msvcrt.get_osfhandle(read_fd)

            def _p_read():
                avail = wintypes.DWORD(0)
                ok = k32.PeekNamedPipe(pipe_h, None, 0, None, ctypes.byref(avail), None)
                if not ok:
                    return b""
                if avail.value == 0:
                    time.sleep(0.02)
                    return None
                return os.read(read_fd, min(4096, avail.value))
        else:
            def _p_read():
                rlist, _, _ = select.select([read_fd], [], [], 0.05)
                if not rlist:
                    return None
                return os.read(read_fd, 4096)

        def _p_write(data):
            os.write(write_fd, data)

        def _p_close():
            for d in (write_fd, read_fd):
                try:
                    os.close(d)
                except OSError:
                    pass

        self._read_fn = _p_read
        self._write_fn = _p_write
        self._close_fn = _p_close
        self._connected = True
        self.peer_address = label
        if self.on_connect:
            self.on_connect(self.peer_address)
        self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._recv_thread.start()

    def _recv_loop(self):
        buffer = b""
        reason = "Serial closed"
        while not self._closed:
            try:
                chunk = self._read_fn()
            except OSError as exc:
                reason = str(exc) or "Serial disconnected"
                break
            if chunk is None:
                continue
            if chunk == b"":
                reason = "Peer disconnected"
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
        self._connected = False
        if not was_closed and self.on_disconnect:
            self.on_disconnect(reason)

    def send(self, msg_type, **fields):
        """Send a JSON packet over the serial link."""
        if not self.connected or self._write_fn is None:
            return False
        payload = {"type": msg_type, **fields}
        raw = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")
        with self._send_lock:
            try:
                self._write_fn(raw)
                return True
            except OSError:
                return False

    def close(self):
        """Stop reader thread safely before closing underlying serial/pipe handles."""
        self._closed = True
        self._connected = False
        thr = self._recv_thread
        self._recv_thread = None
        if thr is not None and thr.is_alive() and thr is not threading.current_thread():
            thr.join(timeout=0.5)
        fn = self._close_fn
        self._close_fn = None
        if fn is not None:
            try:
                fn()
            except OSError:
                pass
        self._read_fn = None
        self._write_fn = None
        self.peer_address = None


def normalize_server_url(raw_url):
    """Normalize a Wi-Fi / online room relay base URL cleanly."""
    url = str(raw_url or "").strip().rstrip("/")
    if not url:
        return ""
    if "://" not in url:
        url = f"http://{url}"
    return url


def _http_json(url, method="GET", payload=None, timeout=5.0):
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=float(timeout)) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_http_rooms(base_url, timeout=4.0):
    """Fetch active Cross-Device / Online rooms from a mobile_server.py relay."""
    base = normalize_server_url(base_url)
    if not base:
        return []
    data = _http_json(f"{base}/api/room/list", method="GET", timeout=timeout)
    rooms = data.get("rooms")
    return list(rooms) if isinstance(rooms, list) else []


def discover_room_relays(timeout=0.75, discovery_port=DISCOVERY_PORT):
    """Discover Android Hotspot servers and PC mobile_server relays on the local Wi-Fi/Hotspot."""
    relays = {}

    for peer in discover_lan_hosts(timeout=timeout, discovery_port=discovery_port):
        if peer.get("kind") in ("mobile", "pc_mobile_relay"):
            url = f"http://{peer['ip']}:{peer['port']}"
            relays[url] = {"url": url, "host": peer.get("host_name") or peer["ip"], "kind": peer["kind"]}

    local_ips = set(get_local_ip_addresses())
    gw_candidates = ["192.168.43.1", "192.168.137.1"]
    for ip in local_ips:
        parts = ip.split(".")
        if len(parts) == 4 and parts[0] != "127":
            cand = f"{parts[0]}.{parts[1]}.{parts[2]}.1"
            if cand not in local_ips and cand not in gw_candidates:
                gw_candidates.append(cand)

    for gw in gw_candidates:
        if gw in local_ips:
            continue
        url = f"http://{gw}:8080"
        if url in relays:
            continue
        try:
            health = _http_json(f"{url}/api/health", method="GET", timeout=0.35)
            if isinstance(health, dict) and health.get("app") == "GambitChess":
                relays[url] = {
                    "url": url,
                    "host": str(health.get("device") or gw),
                    "kind": str(health.get("kind") or "hotspot"),
                }
        except Exception:
            pass

    return list(relays.values())


class HttpRoomSession:
    """HTTP room-relay peer session for Desktop <-> Mobile and Online Room Code 1v1."""

    def __init__(self, on_message=None, on_connect=None, on_disconnect=None, on_latency=None):
        self.on_message = on_message
        self.on_connect = on_connect
        self.on_disconnect = on_disconnect
        self.on_latency = on_latency
        self.is_host = False
        self.base_url = ""
        self.room_code = ""
        self.peer_address = None
        self.peer_name = "Opponent"
        self.local_name = "Player"
        self._role = "HOST"
        self._closed = False
        self._connected = False
        self._poll_thread = None
        self._seen_moves = 0
        self._seen_events = 0
        self._pending_local_moves = 0
        self._send_lock = threading.Lock()

    @property
    def connected(self):
        return self._connected and (not self._closed)

    def start_host(
        self,
        base_url,
        host_color="WHITE",
        host_name="Host",
        time_control="Untimed",
        initial_fen=None,
        chess960=False,
    ):
        self.close()
        self._closed = False
        self.is_host = True
        self._role = "HOST"
        self.local_name = str(host_name or "Host")[:24]
        self.base_url = normalize_server_url(base_url)
        res = _http_json(
            f"{self.base_url}/api/room/create",
            method="POST",
            payload={
                "hostColor": host_color,
                "hostName": self.local_name,
                "timeControl": time_control,
                "chess960": bool(chess960),
                "fen": initial_fen,
            },
        )
        self.room_code = res["code"]
        self._seen_moves = 0
        self._seen_events = 0
        self._pending_local_moves = 0
        self._poll_thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._poll_thread.start()
        return res

    def join(self, base_url, room_code, guest_name="Guest"):
        self.close()
        self._closed = False
        self.is_host = False
        self._role = "GUEST"
        self.local_name = str(guest_name or "Guest")[:24]
        self.base_url = normalize_server_url(base_url)
        code = str(room_code or "").strip().upper()
        res = _http_json(
            f"{self.base_url}/api/room/join",
            method="POST",
            payload={"code": code, "guestName": self.local_name},
        )
        self.room_code = res["code"]
        self.peer_name = res.get("hostName") or "Host"
        self.peer_address = f"Room {self.room_code} ({self.peer_name})"
        self._connected = True

        moves = res.get("moves") or []
        events = res.get("events") or []
        self._seen_moves = len(moves)
        self._seen_events = len(events)

        if self.on_connect:
            self.on_connect(self.peer_address)
        if self.on_message:
            self.on_message({
                "type": "HELLO",
                "host_color": res.get("hostColor", "WHITE"),
                "peer_name": self.peer_name,
                "time_control": res.get("timeControl", "Untimed"),
                "initial_fen": res.get("initialFen") or res.get("fen"),
                "chess960": bool(res.get("chess960", False)),
                "replay_moves": [m.get("uci") for m in moves if m.get("uci")],
            })

        self._poll_thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._poll_thread.start()
        return res

    def _poll_loop(self):
        fail_streak = 0
        q_code = urllib.parse.quote(self.room_code)
        while not self._closed and self.room_code:
            t0 = time.monotonic()
            try:
                st = _http_json(f"{self.base_url}/api/room/state?code={q_code}", method="GET", timeout=4.0)
                fail_streak = 0
                rtt_ms = max(1, int(round((time.monotonic() - t0) * 1000)))
                if self.on_latency:
                    self.on_latency(rtt_ms)
            except Exception as exc:
                fail_streak += 1
                if fail_streak >= 8 and not self._closed:
                    self._connected = False
                    if self.on_disconnect:
                        self.on_disconnect(f"Room relay unreachable ({exc})")
                    break
                time.sleep(0.8)
                continue

            if self.is_host and not self._connected and st.get("guestJoined"):
                self.peer_name = st.get("guestName") or "Mobile/Peer"
                self.peer_address = f"Room {self.room_code} ({self.peer_name})"
                self._connected = True
                if self.on_connect:
                    self.on_connect(self.peer_address)

            moves = st.get("moves") or []
            if len(moves) > self._seen_moves:
                for mv in moves[self._seen_moves:]:
                    if self._pending_local_moves > 0:
                        self._pending_local_moves -= 1
                        continue
                    uci = mv.get("uci")
                    if uci and self.on_message:
                        payload = {"type": "MOVE", "uci": uci}
                        if "wClock" in mv and "bClock" in mv:
                            payload["w_clock"] = mv["wClock"]
                            payload["b_clock"] = mv["bClock"]
                        self.on_message(payload)
                self._seen_moves = len(moves)
            elif len(moves) < self._seen_moves:
                self._seen_moves = len(moves)

            events = st.get("events") or []
            if len(events) > self._seen_events:
                for ev in events[self._seen_events:]:
                    if ev.get("sender") == self._role:
                        continue
                    if ev.get("type") == "TAKEBACK_ACC" and self._seen_moves > 0:
                        self._seen_moves = max(0, self._seen_moves - 1)
                    if ev.get("type") == "REMATCH_ACC":
                        self._seen_moves = 0
                    if self.on_message:
                        self.on_message(ev)
                self._seen_events = len(events)

            time.sleep(0.65)

    def send(self, msg_type, **fields):
        if self._closed or not self.room_code:
            return False
        if msg_type in ("HELLO", "HELLO_REQ", "PING", "PONG"):
            return True
        with self._send_lock:
            try:
                if msg_type == "MOVE":
                    self._pending_local_moves += 1
                    payload = {"code": self.room_code, "uci": fields.get("uci", "")}
                    if "w_clock" in fields and "b_clock" in fields:
                        payload["wClock"] = fields["w_clock"]
                        payload["bClock"] = fields["b_clock"]
                    _http_json(f"{self.base_url}/api/room/move", method="POST", payload=payload)
                    return True

                if msg_type == "TAKEBACK_ACC" and self._seen_moves > 0:
                    self._seen_moves = max(0, self._seen_moves - 1)
                if msg_type == "REMATCH_ACC":
                    self._seen_moves = 0

                payload = {
                    "code": self.room_code,
                    "sender": self._role,
                    "type": msg_type,
                    **fields,
                }
                _http_json(f"{self.base_url}/api/room/event", method="POST", payload=payload)
                return True
            except Exception:
                if msg_type == "MOVE" and self._pending_local_moves > 0:
                    self._pending_local_moves -= 1
                return False

    def close(self):
        self._closed = True
        self._connected = False
        self.room_code = ""
        self.peer_address = None
        thr = self._poll_thread
        self._poll_thread = None
        if thr is not None and thr.is_alive() and thr is not threading.current_thread():
            thr.join(timeout=0.5)
