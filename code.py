import adafruit_logging as logging
import adafruit_minimqtt.adafruit_minimqtt as MQTT
import json
import os
import time
from display import init_display
from mqtt import MQTTClientHandler
from setup import init_requests

MQTT_SUBSCRIBE_TOPIC = os.getenv("SETTINGS_BROKER_TOPIC")

logger = logging.getLogger()
logger.setLevel(logging.INFO)


pool, requests_session = init_requests(logger)
matrix, display, main_group = init_display()

# Create an MQTT client instance
mqtt_client = MQTT.MQTT(
    broker=os.getenv("SETTINGS_BROKER_IP"),
    port=s.getenv("SETTINGS_BROKER_PORT"),
    socket_pool=pool,
    ssl_context=None, # No SSL for port 1883
)

# Create an instance of the handler class
handler = MQTTClientHandler(logger, MQTT_SUBSCRIBE_TOPIC, pool, requests_session, main_group, display)

# Set up the callback functions
mqtt_client.on_connect = handler.on_connect
mqtt_client.on_message = handler.on_message
mqtt_client.on_disconnect = handler.on_disconnect
mqtt_client.on_subscribe = handler.on_subscribe


logger.info('Attempting to connect to MQTT Broker...')
try:
    mqtt_client.connect()
except Exception as e:
    logger.error(f'Failed to connect to MQTT Broker: {e}')
    while True:
        time.sleep(1) # Block if MQTT connection fails initially

# Main loop to continuously check for MQTT messages
while True:
    try:
        mqtt_client.loop(timeout=1) # Check for messages every 1 seconds
    except (MQTT.MMQTTException, OSError) as e:
        logger.warning(f'MQTT error or connection lost: {e}')
        logger.warning('Attempting to reconnect...')
        try:
            mqtt_client.reconnect()
        except OSError as e:
            logger.error(f'Failed to reconnect to MQTT Broker: {e}')
            time.sleep(5) # Wait before next retry
    time.sleep(0.5) # Small delay to prevent busy-waiting