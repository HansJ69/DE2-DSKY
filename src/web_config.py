"""
web_config.py — Konfigurace Wi-Fi a weboveho serveru pro Apollo DSKY.
"""

WIFI_SSID = "rpi_test123"
WIFI_PASSWORD = "12345678"
WIFI_CONNECT_TIMEOUT_S = 15     # Max doba cekani na pripojeni pri startu (s)

HTTP_PORT = 80
INDEX_HTML_PATH = "index.html"
CHUNK_SIZE = 1024               # Velikost bloku pri odesilani HTML (setri RAM)