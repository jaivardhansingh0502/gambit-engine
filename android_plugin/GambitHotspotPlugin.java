package com.gambitchess.app;

import android.content.Context;
import android.net.DhcpInfo;
import android.net.wifi.WifiManager;

import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import org.json.JSONObject;

import java.io.InputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Scanner;
import java.util.Set;

/**
 * Capacitor plugin exposing embedded Android Hotspot Server & Peer Auto-Scan
 * to the Gambit Chess mobile web UI.
 */
@CapacitorPlugin(name = "GambitHotspot")
public class GambitHotspotPlugin extends Plugin {
    private static AndroidRoomServer sharedServer;

    private synchronized AndroidRoomServer getServer() {
        if (sharedServer == null) {
            sharedServer = new AndroidRoomServer(getContext());
        }
        return sharedServer;
    }

    @PluginMethod
    public void startServer(PluginCall call) {
        int preferred = call.getInt("port", AndroidRoomServer.DEFAULT_PORT);
        try {
            int port = getServer().start(preferred);
            List<String> ips = AndroidRoomServer.getLocalIpv4Addresses();
            JSObject res = new JSObject();
            res.put("port", port);
            res.put("ips", new JSArray(ips));
            res.put("primaryUrl", ips.isEmpty() ? ("http://127.0.0.1:" + port) : ("http://" + ips.get(0) + ":" + port));
            call.resolve(res);
        } catch (Exception e) {
            call.reject("Failed to start hotspot server: " + e.getMessage());
        }
    }

    @PluginMethod
    public void stopServer(PluginCall call) {
        if (sharedServer != null) {
            sharedServer.stop();
        }
        call.resolve(new JSObject().put("stopped", true));
    }

    @PluginMethod
    public void getLocalIps(PluginCall call) {
        List<String> ips = AndroidRoomServer.getLocalIpv4Addresses();
        JSObject res = new JSObject();
        res.put("ips", new JSArray(ips));
        res.put("running", sharedServer != null && sharedServer.isRunning());
        res.put("port", sharedServer != null ? sharedServer.getPort() : 0);
        call.resolve(res);
    }

    @PluginMethod
    public void scanHosts(PluginCall call) {
        int timeoutMs = call.getInt("timeoutMs", 950);
        new Thread(() -> {
            Map<String, JSONObject> found = new LinkedHashMap<>();
            List<String> localIps = AndroidRoomServer.getLocalIpv4Addresses();

            // 1. UDP broadcast discovery across local subnets & 255.255.255.255
            try (DatagramSocket ds = new DatagramSocket()) {
                ds.setBroadcast(true);
                ds.setSoTimeout(200);
                byte[] probe = AndroidRoomServer.DISCOVERY_PROBE.getBytes(StandardCharsets.UTF_8);
                Set<String> bcastTargets = new LinkedHashSet<>();
                bcastTargets.add("255.255.255.255");
                bcastTargets.add("192.168.43.255");
                for (String lip : localIps) {
                    String[] p = lip.split("\\.");
                    if (p.length == 4) bcastTargets.add(p[0] + "." + p[1] + "." + p[2] + ".255");
                }
                for (String t : bcastTargets) {
                    try {
                        ds.send(new DatagramPacket(probe, probe.length, InetAddress.getByName(t), AndroidRoomServer.DISCOVERY_PORT));
                    } catch (Exception ignored) {}
                }

                long deadline = System.currentTimeMillis() + Math.max(300, timeoutMs);
                byte[] buf = new byte[2048];
                while (System.currentTimeMillis() < deadline) {
                    try {
                        DatagramPacket pkt = new DatagramPacket(buf, buf.length);
                        ds.receive(pkt);
                        String txt = new String(pkt.getData(), 0, pkt.getLength(), StandardCharsets.UTF_8);
                        JSONObject info = new JSONObject(txt);
                        if ("GambitChess".equals(info.optString("app"))) {
                            String kind = info.optString("kind", "");
                            if (!"mobile".equals(kind) && !"pc_mobile_relay".equals(kind)) {
                                continue;
                            }
                            String senderIp = pkt.getAddress().getHostAddress();
                            int port = info.optInt("port", 8080);
                            String url = "http://" + senderIp + ":" + port;
                            JSONObject entry = new JSONObject();
                            entry.put("url", url);
                            entry.put("ip", senderIp);
                            entry.put("port", port);
                            entry.put("host", info.optString("host", senderIp));
                            entry.put("kind", info.optString("kind", "lan"));
                            found.put(url, entry);
                        }
                    } catch (SocketTimeoutException ignored) {
                    } catch (Exception e) {
                        break;
                    }
                }
            } catch (Exception ignored) {}

            // 2. Direct HTTP gateway / hotspot AP probe fallback (Android hotspot APs often isolate UDP broadcast)
            Set<String> gatewayCandidates = new LinkedHashSet<>();
            gatewayCandidates.add("192.168.43.1");
            gatewayCandidates.add("192.168.137.1");
            try {
                WifiManager wm = (WifiManager) getContext().getApplicationContext().getSystemService(Context.WIFI_SERVICE);
                if (wm != null) {
                    DhcpInfo dhcp = wm.getDhcpInfo();
                    if (dhcp != null && dhcp.gateway != 0) {
                        int gw = dhcp.gateway;
                        String gwIp = (gw & 0xFF) + "." + ((gw >> 8) & 0xFF) + "." + ((gw >> 16) & 0xFF) + "." + ((gw >> 24) & 0xFF);
                        gatewayCandidates.add(gwIp);
                    }
                }
            } catch (Exception ignored) {}

            for (String lip : localIps) {
                String[] p = lip.split("\\.");
                if (p.length == 4) gatewayCandidates.add(p[0] + "." + p[1] + "." + p[2] + ".1");
            }

            for (String gwIp : gatewayCandidates) {
                if (localIps.contains(gwIp)) continue;
                String url = "http://" + gwIp + ":" + AndroidRoomServer.DEFAULT_PORT;
                if (found.containsKey(url)) continue;
                try {
                    HttpURLConnection conn = (HttpURLConnection) new URL(url + "/api/health").openConnection();
                    conn.setConnectTimeout(350);
                    conn.setReadTimeout(350);
                    if (conn.getResponseCode() == 200) {
                        try (InputStream is = conn.getInputStream(); Scanner sc = new Scanner(is, "UTF-8").useDelimiter("\\A")) {
                            JSONObject health = new JSONObject(sc.hasNext() ? sc.next() : "{}");
                            if ("GambitChess".equals(health.optString("app"))) {
                                JSONObject entry = new JSONObject();
                                entry.put("url", url);
                                entry.put("ip", gwIp);
                                entry.put("port", AndroidRoomServer.DEFAULT_PORT);
                                entry.put("host", health.optString("device", gwIp));
                                entry.put("kind", health.optString("kind", "hotspot"));
                                found.put(url, entry);
                            }
                        }
                    }
                    conn.disconnect();
                } catch (Exception ignored) {}
            }

            List<JSONObject> list = new ArrayList<>(found.values());
            JSObject out = new JSObject();
            out.put("hosts", new JSArray(list));
            call.resolve(out);
        }, "GambitScanHosts").start();
    }
}
