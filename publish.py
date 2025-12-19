import json
from dotenv import load_dotenv
import os
import paho.mqtt.client as mqtt


# HiveMQ Cloud Broker Info
load_dotenv()
MQTT_BROKER = os.environ.get("MQTT_BROKER", "0.s1.eu.hivemq.cloud")
MQTT_PORT = 8883  # SSL/TLS port
MQTT_TOPIC = "logs/daily/user123"  # Same topic as publisher

# Subscriber credentials
MQTT_USERNAME = "hitanshi"  # Subscriber username
MQTT_PASSWORD = ""  # Subscriber password

# Publisher MQTT Client Setup
def get_cowrie_logs(file_path):
    try:
        with open(file_path, "r") as f:
            logs = [json.loads(line) for line in f.readlines()]  # Each line is a log entry
        return logs
    except Exception as e:
        print(f"Error reading log file: {e}")
        return []

def on_connect(client, userdata, flags, rc):
    print(f"Connected with result code {rc}")
    # Publish logs after successful connection
    publish_logs(client)

def publish_logs(client):
    logs = get_cowrie_logs("cowrie.json")
    if not logs:
        print("No logs to send.")
        return

    for log in logs:
        # Format log data (can include other fields based on event type)
        payload = json.dumps(log)
        result = client.publish(MQTT_TOPIC, payload)
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"✅ Published log: {log}")
        else:
            print(f"❌ Failed to publish log: {log}")

    client.disconnect()

def start_publishing():
    # Set up MQTT client
    client = mqtt.Client()
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.tls_set()  # Use TLS/SSL

    # Assign the on_connect callback
    client.on_connect = on_connect

    # Connect to the broker
    client.connect(MQTT_BROKER, MQTT_PORT, 60)

    # Start the MQTT loop to keep the connection alive
    client.loop_forever()

if __name__ == "__main__":
    start_publishing()
