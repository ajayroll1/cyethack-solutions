import json
import time
from datetime import datetime, timezone

import requests


BASE = "http://127.0.0.1:8000"
URL = f"{BASE}/process_data/"
HEADERS = {"Content-Type": "application/json", "X-API-KEY": "dev-agent-api-key"}


def post_sample():
    ts = datetime.now(timezone.utc).isoformat()
    payload = {
        "hostname": "TEST-HOST",
        "timestamp": ts,
        "processes": [
            {"process_name": "python.exe", "pid": 4321, "cpu_usage": 1.2, "memory_usage": 50.0, "parent_pid": 123},
            {"process_name": "cmd.exe", "pid": 123, "cpu_usage": 0.2, "memory_usage": 10.5, "parent_pid": None}
        ],
    }
    r = requests.post(URL, headers=HEADERS, data=json.dumps(payload), timeout=10)
    print("POST status:", r.status_code)
    print("POST body:", r.text)


def get_latest():
    r = requests.get(URL + "?hostname=TEST-HOST", timeout=10)
    print("GET status:", r.status_code)
    print("GET body:", r.text[:500])


if __name__ == "__main__":
    # Give server a moment to boot if needed
    time.sleep(1.5)
    post_sample()
    time.sleep(0.5)
    get_latest()


