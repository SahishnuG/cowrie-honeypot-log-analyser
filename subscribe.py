import json
import paho.mqtt.client as mqtt
import time
from dotenv import load_dotenv
import os
load_dotenv()
# HiveMQ Cloud Broker Info
MQTT_BROKER = os.environ.get("MQTT_BROKER", "0.s1.eu.hivemq.cloud")
MQTT_PORT = 8883  # SSL/TLS port
MQTT_TOPIC = "logs/daily/user123"  # Same topic as publisher

# Subscriber credentials
MQTT_USERNAME = "sahishnu"  # Subscriber username
MQTT_PASSWORD = "Password"  # Subscriber password

# Callback when a message is received
def on_message(client, userdata, msg):
    print(f"\n📦 Received message on {msg.topic}:")
    try:
        #log_data = json.loads(msg.payload)
        log_file = open("cowrie.json", "a") #append
        log_file.write("\n")
        log_file.write(msg.payload.decode())
        log_file.close()
        print(f"Message: {msg.payload.decode()}")
    except Exception as e:
        print(f"Error decoding message: {e}")

# Callback when successfully connected to the broker
def on_connect(client, userdata, flags, rc):
    print(f"Connected to broker with result code {rc}")
    if rc == 0:
        print("Successfully connected to the broker!")
        client.subscribe(MQTT_TOPIC)
    else:
        print("Failed to connect, return code:", rc)

# MQTT Client Setup
client = mqtt.Client()
client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)  # Use subscriber credentials
client.tls_set()  # Set up SSL/TLS encryption

client.on_connect = on_connect  # Set the on_connect callback
client.on_message = on_message  # Set the on_message callback

client.connect(MQTT_BROKER, MQTT_PORT, 60)

# Start listening to the topic
print(f"📡 Listening on {MQTT_TOPIC} from {MQTT_BROKER}")

startTime = time.time()
runTime = 60*60
while True:
  client.loop()
  currentTime = time.time()
  if (currentTime - startTime) > runTime:
    break