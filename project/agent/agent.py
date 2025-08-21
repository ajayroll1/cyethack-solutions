import os
import time
import json
import socket
from datetime import datetime, timezone

import psutil
import requests


API_URL = os.getenv('API_URL', 'http://localhost:8000/process_data/')
API_KEY = os.getenv('AGENT_API_KEY', 'dev-agent-api-key')
INTERVAL_SECONDS = int(os.getenv('INTERVAL_SECONDS', '5'))


def collect_processes():
    hostname = socket.gethostname()
    timestamp = datetime.now(timezone.utc).isoformat()
    processes = []
    for proc in psutil.process_iter(['pid', 'ppid', 'name', 'cpu_percent', 'memory_info']):
        try:
            info = proc.info
            mem_mb = (info.get('memory_info').rss / (1024 * 1024)) if info.get('memory_info') else 0.0
            processes.append({
                'process_name': info.get('name') or 'unknown',
                'pid': info.get('pid'),
                'cpu_usage': float(info.get('cpu_percent') or 0.0),
                'memory_usage': float(mem_mb),
                'parent_pid': info.get('ppid'),
                'timestamp': timestamp,
                'hostname': hostname,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return hostname, timestamp, processes


def post_data(hostname, timestamp, processes):
    headers = {
        'Content-Type': 'application/json',
        'X-API-KEY': API_KEY,
    }
    payload = {
        'hostname': hostname,
        'timestamp': timestamp,
        'processes': processes,
    }
    resp = requests.post(API_URL, headers=headers, data=json.dumps(payload), timeout=10)
    resp.raise_for_status()
    return resp.json()


def main():
    while True:
        host, ts, procs = collect_processes()
        try:
            post_data(host, ts, procs)
        except Exception as exc:
            # Simple stderr print; replace with logging as needed
            print(f"Failed to post data: {exc}")
        time.sleep(INTERVAL_SECONDS)


if __name__ == '__main__':
    main()


