import requests
import time
import random
import json
from datetime import datetime

API_URL = "http://localhost:8000"

def create_dummy_machine():
    # Try to create a machine, ignore if exists
    machine_data = {
        "name": "CNC-001",
        "serial_number": "SN-998877",
        "location": "Floor 1",
        "type": "CNC",
        "connection_config": {"ip": "192.168.1.100"},
        "metadata_info": {"make": "Haas", "model": "VF-2"}
    }
    try:
        res = requests.post(f"{API_URL}/machines/", json=machine_data)
        if res.status_code == 200:
            print("Created machine CNC-001")
            return res.json()["id"]
        elif res.status_code == 400:
            # Fetch existing to get ID
            res = requests.get(f"{API_URL}/machines/")
            machines = res.json()
            for m in machines:
                if m["serial_number"] == "SN-998877":
                    print("Found existing machine CNC-001")
                    return m["id"]
    except Exception as e:
        print(f"Error connecting to API: {e}")
        return None

def simulate_machine(machine_id):
    print(f"Starting simulation for Machine ID: {machine_id}")
    while True:
        # Simulate some CNC data
        data = {
            "spindle_speed": 5000 + random.randint(-100, 100),
            "feed_rate": 1200 + random.randint(-50, 50),
            "temperature": 45 + random.uniform(-2, 5),
            "tool_life": 85 - (time.time() % 100) / 100 # Slowly decreasing
        }
        
        payload = {
            "machine_id": machine_id,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }
        
        try:
            res = requests.post(f"{API_URL}/ingest/", json=payload)
            if res.status_code == 200:
                print(f"Sent: {data}")
            else:
                print(f"Failed: {res.text}")
        except Exception as e:
            print(f"Error sending data: {e}")
            
        time.sleep(1) # 1Hz frequency

if __name__ == "__main__":
    mid = create_dummy_machine()
    if mid:
        simulate_machine(mid)
