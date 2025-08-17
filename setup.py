import os
import wifi
import socketpool
import ssl
import adafruit_requests as requests
import time


WIFI_SSID = os.getenv("SETTINGS_WIFI_SSID")
WIFI_PASSWORD = os.getenv("SETTINGS_WIFI_PASSWORD")

def init_requests(logger):
    pool = socketpool.SocketPool(wifi.radio)

    try:
        logger.info('Connecting to WiFi...')
        wifi.radio.connect(WIFI_SSID, WIFI_PASSWORD)
        logger.info(f'Connected to WiFi! IP address: {wifi.radio.ipv4_address}')
    except Exception as e:
        logger.error(f'Error connecting to WiFi: {e}')
        while True:
            time.sleep(1)
    return pool, requests.Session(pool, ssl.create_default_context())