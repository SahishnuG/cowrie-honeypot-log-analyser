import json
import paho.mqtt.client as mqtt

# # HiveMQ Cloud Broker Info
# MQTT_BROKER = "956c885c91e44aa5aa4887252d14b70b.s1.eu.hivemq.cloud"
# MQTT_PORT = 8883  # SSL/TLS port
# MQTT_TOPIC = "logs/daily/user123"  # Change to your unique topic

# # Publisher credentials
# MQTT_USERNAME = "ishan"  # Publisher username
# MQTT_PASSWORD = "Ishan_0803_"  # Publisher password

# HiveMQ Cloud Broker Info
MQTT_BROKER = "0aa9d7f4cf1a4046b1a4a6fbb91b0f2d.s1.eu.hivemq.cloud"
MQTT_PORT = 8883  # SSL/TLS port
MQTT_TOPIC = "logs/daily/user123"  # Same topic as publisher

# Subscriber credentials
MQTT_USERNAME = "hitanshi"  # Subscriber username
MQTT_PASSWORD = "Hitanshi2025"  # Subscriber password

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
