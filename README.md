# Process Monitoring Agent with Django Backend

## Architecture Overview
- Agent (EXE/Python): Collects Windows process info with psutil, sends to Django API.
- Django Backend (DRF + SQLite): Stores process snapshots and serves data for UI.
- Frontend (HTML/JS): Displays hierarchical process tree, stats, and live updates.

Workflow:
```
Agent (psutil) -> POST /process_data/ (API key) -> DB -> GET /process_data/ -> UI
```

## Database Schema (Backend)
| Table Name | Column Name  | Data Type | Description                        |
|------------|--------------|-----------|------------------------------------|
| Processes  | id           | INTEGER   | Primary key (auto-increment)       |
|            | process_name | VARCHAR   | Process name                        |
|            | pid          | INTEGER   | Process ID                          |
|            | cpu_usage    | FLOAT     | CPU usage (%)                       |
|            | memory_usage | FLOAT     | Memory usage (MB)                   |
|            | parent_pid   | INTEGER   | Parent process ID (nullable)        |
|            | timestamp    | DATETIME  | Data collection timestamp (TZ-aware)|
|            | hostname     | VARCHAR   | Machine hostname                    |

Model: `app.models.Process` (Django stores in table `app_process`). External API uses `pid` while model field is `p_id` mapped to DB column `pid`.

## Backend Setup
1) Create and activate virtualenv
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```
2) Install dependencies
```powershell
pip install django djangorestframework psutil requests
```
3) Configure environment (optional for dev)
```powershell
$env:AGENT_API_KEY = 'dev-agent-api-key'
```
4) Run migrations and start server
```powershell
python project/manage.py makemigrations
python project/manage.py migrate
python project/manage.py runserver
```
5) Open UI: `http://localhost:8000/`

## API Specifications
- Authentication for POST: header `X-API-KEY: <key>` must match `settings.AGENT_API_KEY`.
- Content type: `application/json`.

### POST /process_data/
Send a snapshot from the agent.

Request body (preferred structure):
```json
{
  "hostname": "MACHINE-1",
  "timestamp": "2025-01-01T10:00:00Z",
  "processes": [
    {
      "process_name": "python.exe",
      "pid": 123,
      "cpu_usage": 2.5,
      "memory_usage": 45.1,
      "parent_pid": 1
    }
  ]
}
```
Response (201):
```json
{"inserted": 1}
```

Also supported: an array of process objects as the root payload (with each item having its own `timestamp` and `hostname`).

### GET /process_data/?hostname=HOST
Returns the latest snapshot for the specified hostname; if `hostname` is omitted, returns the latest snapshot across any host.

Response (200):
```json
{
  "hostname": "MACHINE-1",
  "timestamp": "2025-01-01T10:00:00Z",
  "processes": [
    { "id": 1, "process_name": "python.exe", "pid": 123, "cpu_usage": 2.5, "memory_usage": 45.1, "parent_pid": 1, "timestamp": "2025-01-01T10:00:00Z", "hostname": "MACHINE-1" }
  ]
}
```

## Frontend (UI)
- Served at `/`.
- Displays hierarchical process tree (roots are processes with no parent or parent not present in the snapshot).
- Shows latest timestamp and hostname.
- Client-side search filter.
- Polls every 5 seconds.
- Simple bar charts (top CPU and memory by PID) drawn on `<canvas>`.

Files:
- Templates: `project/templates/index.html`
- Static assets: `project/static/styles.css`, `project/static/app.js`

## Agent Development
Path: `project/agent/agent.py`

- Collects processes using `psutil.process_iter` with fields: pid, ppid, name, cpu_percent, memory_info.
- Posts JSON snapshot to the backend.
- Environment variables:
  - `API_URL` (default `http://localhost:8000/process_data/`)
  - `AGENT_API_KEY` (must match backend)
  - `INTERVAL_SECONDS` (default `5`)

Run locally:
```powershell
pip install psutil requests
python project/agent/agent.py
```

Build EXE with PyInstaller (optional):
```powershell
pip install pyinstaller
pyinstaller --onefile project/agent/agent.py
```
The EXE can then be deployed to Windows machines. Set environment variables (or embed config) to point at your backend and provide the API key.

## Testing
- Agent: Run the agent locally while the server is running and verify data ingestion (201 response).
- Backend: Use curl/Postman to POST and GET from `/process_data/`.
- Frontend: Visit `/`, verify tree, stats, and polling updates.

## Assumptions
- Each POST represents a full snapshot at a timestamp for a host.
- UI always shows the latest snapshot per selected host (or global latest).
- Simple API key-based auth is sufficient for the agent.

## Bonus (Optional)
- Real-time updates via WebSockets (Django Channels) instead of polling.
- Historical views with time-range queries and paging.
- Server-side filtering/search and CSV export.
- Richer charts via Chart.js.
