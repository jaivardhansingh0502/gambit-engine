package com.gambitchess.app;

import android.content.Context;
import android.content.res.AssetManager;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Pure-Java embedded HTTP Room Relay + static asset server + UDP beacon for
 * direct Phone-to-Phone Wi-Fi / Mobile Hotspot play (no PC required).
 */
public class AndroidRoomServer {
    public static final int DEFAULT_PORT = 8080;
    public static final int DISCOVERY_PORT = 47292;
    public static final String DISCOVERY_PROBE = "GAMBIT_DISCOVER_V1";
    private static final String START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
    private static final String CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

    private static final class Room {
        String code;
        String hostColor;
        String guestColor;
        String hostName;
        String guestName = "";
        boolean guestJoined = false;
        String timeControl;
        boolean chess960;
        String initialFen;
        String fen;
        long updatedMs;
        final List<JSONObject> moves = new ArrayList<>();
        final List<JSONObject> events = new ArrayList<>();
    }

    private final Context appContext;
    private final Map<String, Room> rooms = new HashMap<>();
    private final SecureRandom rng = new SecureRandom();

    private volatile boolean running = false;
    private volatile int boundPort = 0;
    private ServerSocket serverSocket;
    private DatagramSocket discoverySocket;
    private ExecutorService pool;
    private Thread acceptThread;
    private Thread discoveryThread;

    public AndroidRoomServer(Context context) {
        this.appContext = context.getApplicationContext();
    }

    public synchronized int start(int preferredPort) throws IOException {
        if (running && serverSocket != null && !serverSocket.isClosed()) {
            return boundPort;
        }
        stop();

        ServerSocket ss;
        try {
            ss = new ServerSocket(preferredPort);
        } catch (IOException e) {
            ss = new ServerSocket(0);
        }
        ss.setSoTimeout(600);
        serverSocket = ss;
        boundPort = ss.getLocalPort();
        running = true;
        pool = Executors.newCachedThreadPool();

        acceptThread = new Thread(this::acceptLoop, "GambitHttpAccept");
        acceptThread.setDaemon(true);
        acceptThread.start();

        startDiscoveryResponder();
        return boundPort;
    }

    public synchronized void stop() {
        running = false;
        boundPort = 0;
        if (serverSocket != null) {
            try { serverSocket.close(); } catch (IOException ignored) {}
            serverSocket = null;
        }
        if (discoverySocket != null) {
            discoverySocket.close();
            discoverySocket = null;
        }
        if (pool != null) {
            pool.shutdownNow();
            pool = null;
        }
    }

    public boolean isRunning() {
        return running && serverSocket != null && !serverSocket.isClosed();
    }

    public int getPort() {
        return boundPort;
    }

    public static List<String> getLocalIpv4Addresses() {
        List<String> wifi = new ArrayList<>();
        List<String> other = new ArrayList<>();
        try {
            Enumeration<NetworkInterface> nics = NetworkInterface.getNetworkInterfaces();
            if (nics == null) return wifi;
            for (NetworkInterface nic : Collections.list(nics)) {
                if (!nic.isUp() || nic.isLoopback()) continue;
                String name = (nic.getName() + " " + nic.getDisplayName()).toLowerCase(Locale.US);
                boolean looksHotspot = name.contains("wlan") || name.contains("ap") || name.contains("wifi") || name.contains("rndis");
                for (InetAddress addr : Collections.list(nic.getInetAddresses())) {
                    if (!(addr instanceof Inet4Address) || addr.isLoopbackAddress()) continue;
                    String ip = addr.getHostAddress();
                    if (ip == null || ip.startsWith("127.")) continue;
                    if (looksHotspot || ip.startsWith("192.168.") || ip.startsWith("10.")) {
                        if (!wifi.contains(ip)) wifi.add(ip);
                    } else {
                        if (!other.contains(ip)) other.add(ip);
                    }
                }
            }
        } catch (Exception ignored) {}
        wifi.addAll(other);
        return wifi;
    }

    private void startDiscoveryResponder() {
        try {
            DatagramSocket ds = new DatagramSocket(DISCOVERY_PORT);
            ds.setBroadcast(true);
            ds.setSoTimeout(600);
            discoverySocket = ds;
            discoveryThread = new Thread(() -> {
                byte[] buf = new byte[1024];
                while (running && discoverySocket != null && !discoverySocket.isClosed()) {
                    try {
                        DatagramPacket pkt = new DatagramPacket(buf, buf.length);
                        discoverySocket.receive(pkt);
                        String msg = new String(pkt.getData(), 0, pkt.getLength(), StandardCharsets.UTF_8).trim();
                        if (DISCOVERY_PROBE.equals(msg)) {
                            JSONObject reply = new JSONObject();
                            reply.put("app", "GambitChess");
                            reply.put("kind", "mobile");
                            reply.put("host", android.os.Build.MODEL);
                            reply.put("port", boundPort);
                            reply.put("rooms", listRoomsJson());
                            byte[] out = reply.toString().getBytes(StandardCharsets.UTF_8);
                            discoverySocket.send(new DatagramPacket(out, out.length, pkt.getAddress(), pkt.getPort()));
                        }
                    } catch (SocketTimeoutException ignored) {
                    } catch (Exception e) {
                        break;
                    }
                }
            }, "GambitUdpBeacon");
            discoveryThread.setDaemon(true);
            discoveryThread.start();
        } catch (Exception ignored) {
            discoverySocket = null;
        }
    }

    private void acceptLoop() {
        while (running && serverSocket != null && !serverSocket.isClosed()) {
            try {
                Socket client = serverSocket.accept();
                ExecutorService p = pool;
                if (p != null && !p.isShutdown()) {
                    p.submit(() -> handleClient(client));
                } else {
                    client.close();
                }
            } catch (SocketTimeoutException ignored) {
            } catch (IOException e) {
                break;
            }
        }
    }

    private void handleClient(Socket sock) {
        try (Socket s = sock) {
            s.setSoTimeout(5000);
            InputStream in = s.getInputStream();
            OutputStream out = s.getOutputStream();

            String requestLine = readLine(in);
            if (requestLine == null || requestLine.isEmpty()) return;
            String[] parts = requestLine.split(" ");
            if (parts.length < 2) return;
            String method = parts[0].toUpperCase(Locale.US);
            String fullTarget = parts[1];

            int contentLength = 0;
            String hdr;
            while ((hdr = readLine(in)) != null && !hdr.isEmpty()) {
                int idx = hdr.indexOf(':');
                if (idx > 0) {
                    String k = hdr.substring(0, idx).trim().toLowerCase(Locale.US);
                    String v = hdr.substring(idx + 1).trim();
                    if ("content-length".equals(k)) {
                        try { contentLength = Integer.parseInt(v); } catch (NumberFormatException ignored) {}
                    }
                }
            }

            if ("OPTIONS".equals(method)) {
                sendBytes(out, 204, "text/plain", new byte[0]);
                return;
            }

            byte[] bodyBytes = new byte[0];
            if (contentLength > 0 && contentLength < 1024 * 1024) {
                bodyBytes = new byte[contentLength];
                int readTotal = 0;
                while (readTotal < contentLength) {
                    int r = in.read(bodyBytes, readTotal, contentLength - readTotal);
                    if (r < 0) break;
                    readTotal += r;
                }
            }

            String path = fullTarget;
            String query = "";
            int qIdx = fullTarget.indexOf('?');
            if (qIdx >= 0) {
                path = fullTarget.substring(0, qIdx);
                query = fullTarget.substring(qIdx + 1);
            }

            if (path.startsWith("/api/")) {
                handleApi(out, method, path, query, new String(bodyBytes, StandardCharsets.UTF_8));
            } else {
                serveStatic(out, path);
            }
        } catch (Exception ignored) {
        }
    }

    private void handleApi(OutputStream out, String method, String path, String query, String bodyStr) throws Exception {
        if ("GET".equals(method) && "/api/health".equals(path)) {
            JSONObject ok = new JSONObject();
            ok.put("ok", true);
            ok.put("app", "GambitChess");
            ok.put("kind", "mobile");
            ok.put("device", android.os.Build.MODEL);
            sendJson(out, 200, ok);
            return;
        }
        if ("GET".equals(method) && "/api/room/list".equals(path)) {
            JSONObject res = new JSONObject();
            res.put("rooms", listRoomsJson());
            sendJson(out, 200, res);
            return;
        }
        if ("GET".equals(method) && "/api/room/state".equals(path)) {
            String code = extractQueryParam(query, "code").toUpperCase(Locale.US);
            JSONObject snap = getRoomState(code);
            if (snap == null) {
                sendJson(out, 404, new JSONObject().put("error", "Room not found"));
            } else {
                sendJson(out, 200, snap);
            }
            return;
        }
        if ("POST".equals(method)) {
            JSONObject body = bodyStr.trim().isEmpty() ? new JSONObject() : new JSONObject(bodyStr);
            if ("/api/room/create".equals(path)) {
                sendJson(out, 200, createRoom(body));
                return;
            }
            if ("/api/room/join".equals(path)) {
                JSONObject snap = joinRoom(body);
                if (snap == null) sendJson(out, 404, new JSONObject().put("error", "Room not found"));
                else sendJson(out, 200, snap);
                return;
            }
            if ("/api/room/move".equals(path)) {
                int cnt = addMove(body);
                if (cnt < 0) sendJson(out, 404, new JSONObject().put("error", "Room not found"));
                else sendJson(out, 200, new JSONObject().put("ok", true).put("count", cnt));
                return;
            }
            if ("/api/room/event".equals(path)) {
                int seq = addEvent(body);
                if (seq < 0) sendJson(out, 404, new JSONObject().put("error", "Room not found"));
                else sendJson(out, 200, new JSONObject().put("ok", true).put("seq", seq));
                return;
            }
        }
        sendJson(out, 404, new JSONObject().put("error", "Unknown endpoint"));
    }

    private synchronized JSONObject createRoom(JSONObject body) throws Exception {
        pruneOldLocked();
        String want = body.optString("hostColor", "WHITE").toUpperCase(Locale.US);
        String hostColor = "RANDOM".equals(want) ? (rng.nextBoolean() ? "WHITE" : "BLACK") : want;
        if (!"BLACK".equals(hostColor)) hostColor = "WHITE";
        String guestColor = "WHITE".equals(hostColor) ? "BLACK" : "WHITE";

        String code = genCodeLocked();
        Room r = new Room();
        r.code = code;
        r.hostColor = hostColor;
        r.guestColor = guestColor;
        r.hostName = trimLen(body.optString("hostName", android.os.Build.MODEL), 24);
        r.timeControl = body.optString("timeControl", "Untimed");
        r.chess960 = body.optBoolean("chess960", false);
        String fen = body.optString("fen", START_FEN);
        if (fen.isEmpty()) fen = START_FEN;
        r.initialFen = fen;
        r.fen = fen;
        r.updatedMs = System.currentTimeMillis();
        rooms.put(code, r);

        return new JSONObject()
                .put("code", code)
                .put("hostColor", r.hostColor)
                .put("guestColor", r.guestColor)
                .put("hostName", r.hostName)
                .put("timeControl", r.timeControl)
                .put("chess960", r.chess960)
                .put("initialFen", r.initialFen)
                .put("fen", r.fen);
    }

    private synchronized JSONObject joinRoom(JSONObject body) throws Exception {
        String code = body.optString("code", "").trim().toUpperCase(Locale.US);
        Room r = rooms.get(code);
        if (r == null) return null;
        r.guestJoined = true;
        String gn = trimLen(body.optString("guestName", "Guest"), 24);
        if (!gn.isEmpty()) r.guestName = gn;
        r.updatedMs = System.currentTimeMillis();
        return snapshotLocked(r);
    }

    private synchronized JSONObject getRoomState(String code) throws Exception {
        Room r = rooms.get(code);
        return r == null ? null : snapshotLocked(r);
    }

    private synchronized JSONArray listRoomsJson() throws Exception {
        pruneOldLocked();
        JSONArray arr = new JSONArray();
        for (Room r : rooms.values()) {
            arr.put(new JSONObject()
                    .put("code", r.code)
                    .put("hostName", r.hostName)
                    .put("hostColor", r.hostColor)
                    .put("guestColor", r.guestColor)
                    .put("guestJoined", r.guestJoined)
                    .put("timeControl", r.timeControl)
                    .put("chess960", r.chess960)
                    .put("moveCount", r.moves.size()));
        }
        return arr;
    }

    private synchronized int addMove(JSONObject body) throws Exception {
        String code = body.optString("code", "").trim().toUpperCase(Locale.US);
        Room r = rooms.get(code);
        if (r == null) return -1;
        JSONObject mv = new JSONObject();
        mv.put("uci", body.optString("uci", ""));
        mv.put("fen", body.optString("fen", ""));
        mv.put("san", body.optString("san", ""));
        if (body.has("wClock") && body.has("bClock")) {
            mv.put("wClock", body.optDouble("wClock"));
            mv.put("bClock", body.optDouble("bClock"));
        }
        r.moves.add(mv);
        String fen = body.optString("fen", "");
        if (!fen.isEmpty()) r.fen = fen;
        r.updatedMs = System.currentTimeMillis();
        return r.moves.size();
    }

    private synchronized int addEvent(JSONObject body) throws Exception {
        String code = body.optString("code", "").trim().toUpperCase(Locale.US);
        Room r = rooms.get(code);
        if (r == null) return -1;
        r.updatedMs = System.currentTimeMillis();
        String type = body.optString("type", "");
        JSONObject ev = new JSONObject(body.toString());
        ev.remove("code");

        if ("TAKEBACK_ACC".equals(type) && !r.moves.isEmpty()) {
            r.moves.remove(r.moves.size() - 1);
            r.fen = r.moves.isEmpty()
                    ? r.initialFen
                    : r.moves.get(r.moves.size() - 1).optString("fen", r.initialFen);
        } else if ("REMATCH_ACC".equals(type)) {
            String tmp = r.hostColor;
            r.hostColor = r.guestColor;
            r.guestColor = tmp;
            String newFen = body.optString("initialFen", "");
            if (newFen.isEmpty()) newFen = r.initialFen;
            r.initialFen = newFen;
            r.fen = newFen;
            r.moves.clear();
            ev.put("hostColor", r.hostColor);
            ev.put("guestColor", r.guestColor);
            ev.put("initialFen", newFen);
            ev.put("timeControl", r.timeControl);
        }

        int seq = r.events.size() + 1;
        ev.put("seq", seq);
        r.events.add(ev);
        return seq;
    }

    private JSONObject snapshotLocked(Room r) throws Exception {
        return new JSONObject()
                .put("code", r.code)
                .put("hostColor", r.hostColor)
                .put("guestColor", r.guestColor)
                .put("hostName", r.hostName)
                .put("guestName", r.guestName)
                .put("guestJoined", r.guestJoined)
                .put("timeControl", r.timeControl)
                .put("chess960", r.chess960)
                .put("initialFen", r.initialFen)
                .put("fen", r.fen)
                .put("moves", new JSONArray(r.moves))
                .put("events", new JSONArray(r.events));
    }

    private void pruneOldLocked() {
        long cutoff = System.currentTimeMillis() - 4L * 3600L * 1000L;
        rooms.entrySet().removeIf(e -> e.getValue().updatedMs < cutoff);
    }

    private String genCodeLocked() {
        for (int attempt = 0; attempt < 40; attempt++) {
            StringBuilder sb = new StringBuilder(4);
            for (int i = 0; i < 4; i++) sb.append(CODE_CHARS.charAt(rng.nextInt(CODE_CHARS.length())));
            String code = sb.toString();
            if (!rooms.containsKey(code)) return code;
        }
        return "G" + (100 + rng.nextInt(899));
    }

    private void serveStatic(OutputStream out, String rawPath) throws IOException {
        String clean = rawPath;
        if ("/".equals(clean) || clean.isEmpty()) clean = "/index.html";
        if (clean.contains("..")) {
            sendBytes(out, 403, "text/plain", "Forbidden".getBytes(StandardCharsets.UTF_8));
            return;
        }
        String assetPath = "public" + clean;
        AssetManager am = appContext.getAssets();
        try (InputStream is = am.open(assetPath)) {
            byte[] data = readAllBytes(is);
            sendBytes(out, 200, mimeFor(clean), data);
        } catch (IOException notFound) {
            sendBytes(out, 404, "text/plain", "Not found".getBytes(StandardCharsets.UTF_8));
        }
    }

    private static String mimeFor(String path) {
        String p = path.toLowerCase(Locale.US);
        if (p.endsWith(".html")) return "text/html; charset=utf-8";
        if (p.endsWith(".js")) return "application/javascript; charset=utf-8";
        if (p.endsWith(".css")) return "text/css; charset=utf-8";
        if (p.endsWith(".json")) return "application/json; charset=utf-8";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".svg")) return "image/svg+xml";
        return "application/octet-stream";
    }

    private static byte[] readAllBytes(InputStream is) throws IOException {
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = is.read(buf)) >= 0) bos.write(buf, 0, n);
        return bos.toByteArray();
    }

    private static void sendJson(OutputStream out, int code, JSONObject obj) throws IOException {
        sendBytes(out, code, "application/json; charset=utf-8", obj.toString().getBytes(StandardCharsets.UTF_8));
    }

    private static void sendBytes(OutputStream out, int status, String contentType, byte[] data) throws IOException {
        String msg = status == 200 ? "OK" : (status == 204 ? "No Content" : (status == 404 ? "Not Found" : "Error"));
        String headers = "HTTP/1.1 " + status + " " + msg + "\r\n"
                + "Content-Type: " + contentType + "\r\n"
                + "Content-Length: " + data.length + "\r\n"
                + "Cache-Control: no-store\r\n"
                + "Access-Control-Allow-Origin: *\r\n"
                + "Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n"
                + "Access-Control-Allow-Headers: Content-Type\r\n"
                + "Connection: close\r\n\r\n";
        out.write(headers.getBytes(StandardCharsets.US_ASCII));
        if (data.length > 0) out.write(data);
        out.flush();
    }

    private static String readLine(InputStream in) throws IOException {
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        int prev = -1;
        int cur;
        while ((cur = in.read()) != -1) {
            if (cur == '\n') break;
            if (prev == '\r') bos.write('\r');
            if (cur != '\r') bos.write(cur);
            prev = cur;
        }
        if (cur == -1 && bos.size() == 0) return null;
        return bos.toString(StandardCharsets.US_ASCII.name());
    }

    private static String extractQueryParam(String query, String key) {
        if (query == null || query.isEmpty()) return "";
        for (String pair : query.split("&")) {
            int eq = pair.indexOf('=');
            if (eq > 0 && key.equals(pair.substring(0, eq))) {
                try {
                    return URLDecoder.decode(pair.substring(eq + 1), "UTF-8");
                } catch (Exception e) {
                    return pair.substring(eq + 1);
                }
            }
        }
        return "";
    }

    private static String trimLen(String s, int max) {
        if (s == null) return "";
        String t = s.trim();
        return t.length() <= max ? t : t.substring(0, max);
    }
}
