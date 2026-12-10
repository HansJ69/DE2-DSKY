"""
dsky_web.py — Neblokujici HTTP/1.1 Keep-Alive server pro webovy panel Apollo DSKY.
"""

import os
import time
import json
import socket
import select
import network
import web_config as wcfg


class DSKYWebServer:
    """Neblokujici webovy server napojeny primo na DSKY_HAL."""

    _MAX_CLIENTS = 4
    _CLIENT_IDLE_TIMEOUT_MS = 15000
    _ERR_FLAGS = getattr(select, "POLLHUP", 0) | getattr(select, "POLLERR", 0)

    def __init__(self, hal):
        self.hal = hal
        self._wlan = network.WLAN(network.STA_IF)
        self._server_sock = None
        self._poller = select.poll()
        self._clients = {}
        self.ip = None

        self._connect_wifi()
        if self.ip is not None:
            self._start_server()

    def _connect_wifi(self):
        self._wlan.active(True)
        try:
            self._wlan.config(pm=0xA11140)
        except Exception:
            pass

        if not self._wlan.isconnected():
            print("[WEB] Pripojuji k Wi-Fi:", wcfg.WIFI_SSID)
            self._wlan.connect(wcfg.WIFI_SSID, wcfg.WIFI_PASSWORD)

            deadline = time.ticks_add(time.ticks_ms(), wcfg.WIFI_CONNECT_TIMEOUT_S * 1000)
            while not self._wlan.isconnected():
                if time.ticks_diff(time.ticks_ms(), deadline) >= 0:
                    print("[WEB] Timeout pripojeni k Wi-Fi, DSKY pobezi offline.")
                    return
                time.sleep_ms(200)

        self.ip = self._wlan.ifconfig()[0]
        print("[WEB] Pripojeno! Otevri v prohlizeci: http://{}/".format(self.ip))

    def _start_server(self):
        addr = socket.getaddrinfo("0.0.0.0", wcfg.HTTP_PORT)[0][-1]
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(addr)
        s.listen(6)
        s.setblocking(False)
        self._server_sock = s
        self._poller.register(s, select.POLLIN)

    def _close_client(self, sock):
        if sock in self._clients:
            del self._clients[sock]
        try:
            self._poller.unregister(sock)
        except Exception:
            pass
        try:
            sock.close()
        except OSError:
            pass

    def _accept_new_clients(self, now_ms):
        if self._server_sock is None:
            return
        while True:
            try:
                client, _ = self._server_sock.accept()
            except OSError:
                break

            if len(self._clients) >= self._MAX_CLIENTS:
                oldest_sock = min(self._clients, key=lambda s: self._clients[s]["ts"])
                self._close_client(oldest_sock)

            client.setblocking(False)
            self._clients[client] = {"buf": bytearray(), "ts": now_ms}
            self._poller.register(client, select.POLLIN)

    def update(self):
        """Neblokujici obsluha prichozich HTTP pozadavku (volat v main loop)."""
        if self._server_sock is None:
            return

        now_ms = time.ticks_ms()
        events = self._poller.poll(0)

        for sock, ev in events:
            if sock is self._server_sock:
                self._accept_new_clients(now_ms)
            elif sock in self._clients:
                if self._ERR_FLAGS and (ev & self._ERR_FLAGS):
                    self._close_client(sock)
                elif ev & select.POLLIN:
                    self._read_client(sock, now_ms)

        for sock in list(self._clients.keys()):
            if time.ticks_diff(now_ms, self._clients[sock]["ts"]) > self._CLIENT_IDLE_TIMEOUT_MS:
                self._close_client(sock)

    def _read_client(self, sock, now_ms):
        entry = self._clients.get(sock)
        if entry is None:
            return

        try:
            data = sock.recv(512)
        except OSError:
            return

        if not data:
            self._close_client(sock)
            return

        entry["ts"] = now_ms
        buf = entry["buf"]
        buf.extend(data)

        while True:
            sep = buf.find(b"\r\n\r\n")
            if sep == -1:
                if len(buf) > 2048:
                    self._close_client(sock)
                break

            raw_header = bytes(buf[:sep])
            buf = buf[sep + 4:]
            entry["buf"] = buf

            if not self._dispatch_request(sock, raw_header):
                self._close_client(sock)
                break

    def _dispatch_request(self, sock, raw_header):
        try:
            first_line = raw_header.split(b"\r\n", 1)[0].decode("utf-8", "ignore")
            parts = first_line.split(" ")
            if len(parts) < 2:
                return False

            method, full_path = parts[0], parts[1]

            if method == "GET" and (full_path == "/" or full_path == "/index.html"):
                return self._send_file(sock, wcfg.INDEX_HTML_PATH, "text/html; charset=utf-8")
            elif method == "GET" and full_path == "/api/state":
                payload = json.dumps(self.hal.get_panel_state())
                return self._send_response(sock, "200 OK", "application/json", payload, keep_alive=True)
            elif full_path.startswith("/api/key?k="):
                key = self._url_decode(full_path.split("k=", 1)[1].split("&", 1)[0])
                if key:
                    self.hal.inject_key(key, pressed=True)
                    return self._send_response(sock, "200 OK", "application/json", '{"ok":true}', keep_alive=True)
                return self._send_response(sock, "400 Bad Request", "application/json", '{"ok":false}', keep_alive=True)
            else:
                return self._send_response(sock, "404 Not Found", "text/plain", "Not Found", keep_alive=True)
        except Exception:
            return False

    @staticmethod
    def _url_decode(s):
        return s.replace("%20", " ").replace("%2B", "+").replace("%2b", "+")

    def _send_response(self, sock, status, content_type, body, keep_alive=True):
        body_bytes = body.encode("utf-8") if isinstance(body, str) else body
        conn = "keep-alive" if keep_alive else "close"
        header = (
            "HTTP/1.1 {}\r\n"
            "Content-Type: {}\r\n"
            "Content-Length: {}\r\n"
            "Cache-Control: no-store\r\n"
            "Connection: {}\r\n\r\n"
        ).format(status, content_type, len(body_bytes), conn).encode("utf-8")

        try:
            sock.settimeout(0.2)
            sock.sendall(header + body_bytes)
            sock.setblocking(False)
            return keep_alive
        except OSError:
            return False

    def _send_file(self, sock, filepath, content_type):
        try:
            size = os.stat(filepath)[6]
            header = (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: {}\r\n"
                "Content-Length: {}\r\n"
                "Connection: keep-alive\r\n\r\n"
            ).format(content_type, size).encode("utf-8")

            sock.settimeout(0.5)
            sock.sendall(header)
            with open(filepath, "rb") as f:
                while True:
                    chunk = f.read(wcfg.CHUNK_SIZE)
                    if not chunk:
                        break
                    sock.sendall(chunk)
            sock.setblocking(False)
            return True
        except OSError:
            return False