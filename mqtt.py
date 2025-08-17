import json
import adafruit_requests
import os
from display import display_image
import gc 



class MQTTClientHandler:
    def __init__(self, logger, topic, socket_pool, requests_session, main_group, display):
        self.logger = logger
        self.topic = topic
        self.socket_pool = socket_pool
        self.requests = requests_session
        self.main_group = main_group
        self.display = display
        self.image = 'playstation.bmp'
        self.last_cached_filename = None


    # Callback when the client connects to the broker
    def on_connect(self, client, userdata, flags, rc): # NOSONAR
        self.logger.info('Connected to MQTT Broker!')
        self.logger.info(f'Subscribing to topic: {self.topic}')
        client.subscribe(self.topic)

    # Callback when the client disconnects
    def on_disconnect(self, client, userdata, rc): # NOSONAR
        self.logger.info('Disconnected from MQTT Broker!')

    # Callback when a subscription is acknowledged by the broker
    def on_subscribe(self, client, userdata, topic, granted_qos): # NOSONAR
        self.logger.info(f'Subscribed to {topic} with QoS {granted_qos}')

    # Callback when a message is received
    def on_message(self, client, topic, message): # NOSONAR
        self.logger.info(f'Received message from topic "{topic}": {message}')

        try:
            message_json = json.loads(message)

            new_image_url = message_json.get("title_image")
            # Ensure title_id is treated as a string for filename
            new_title_id = str(message_json.get("title_id")) if message_json.get("title_id") is not None else None
            new_filename = f'{new_title_id}.bmp' if new_title_id else None

            if not new_image_url or not new_filename:
                self.logger.warning("Message missing image URL or title ID. Or PS5 is in standby/off.")
                with open('playstation.bmp', "rb") as image_file:
                    # Read the entire content of the file into a bytes object
                    image_bytes = image_file.read()
                self.current_image_bytes = image_bytes
                display_image(self.current_image_bytes, self.main_group, self.display, self.logger)
                self.last_cached_filename == 'placeholder'
                return

            # Compare with the instance's last_cached_filename
            if self.last_cached_filename == new_filename:
                self.logger.info(f"Cached image '{self.last_cached_filename}' is up to date. No download needed.")
                return

            self.logger.info(f"New image '{new_filename}' detected. Requesting conversion...")
            self.logger.info(f"Sending request for original URL: '{new_image_url}'")

            request_body_data = {
                "url": new_image_url
            }
            request_url = 'http://192.168.0.127/convert-image'

            try:
                # Make the POST request to the microservice
                microservice_response = self.requests.post(request_url, json=request_body_data)
                if not 200 <= microservice_response.status_code < 300:
                    self.logger.error(f"Microservice request failed with status: {microservice_response.status_code}")
                    self.logger.error(f"Microservice response text: {microservice_response.text}")
                    microservice_response.close() # Close response to free memory
                    return

                microservice_response_json = microservice_response.json()
                microservice_response.close()
                converted_image_url = microservice_response_json.get("convertedUrl")

                if not converted_image_url:
                    self.logger.warning("Microservice response did not contain 'convertedUrl'.")
                    return

                self.logger.info(f"Microservice returned converted URL: {converted_image_url}")

                # --- Download the Converted Image ---
                full_local_path = f"converted_images/{new_filename}"


                download_response = self.requests.get(converted_image_url, stream=True)
                if not 200 <= download_response.status_code < 300:
                    self.logger.error(f"Image download failed with status: {download_response.status_code}")
                    self.logger.error(f"Image download response text: {download_response.text}")
                    download_response.close() # Close response to free memory
                    return

                # Get the image content as bytes (into RAM)
                image_bytes = download_response.content
                download_response.close() # Close response to free memory

                self.logger.info(f"Image '{new_filename}' downloaded into RAM ({len(image_bytes)} bytes).")

                # Update the instance's state
                self.last_cached_filename = new_filename
                self.current_image_bytes = image_bytes # Store the bytes in RAM

                # Pass the bytes directly to your display function
                # Assuming display_image is a globally accessible function,
                # or an attribute of the handler if it needs to be more tightly coupled.
                # It's imported at the top, so it should be available.
                display_image(self.current_image_bytes, self.main_group, self.display, self.logger)
                return

            except Exception as e: # Catch all exceptions for network/file ops in CircuitPython
                self.logger.error(f"Network/File error: {e}")
                # Consider specific error handling for memory errors on microcontrollers
                gc.collect() # Try to force garbage collection after error
                self.logger.info("Memory usage after error:", gc.mem_free())

        except Exception as e:
            self.logger.error(f"An unexpected error occurred in on_message (outer block): {e}")
            gc.collect()
