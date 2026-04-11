# FinVerse AI — Setup Guide

> Phase 1 · Real LLM + Real Search · Python 3.10.11 · FastAPI · React + Vite · Zustand

---

## Prerequisites

| Tool | Version | Check |
|------|---------|-------|
| Python | 3.10.11 | `python --version` |
| Node.js | ≥ 18.x | `node --version` |
| npm | ≥ 9.x | `npm --version` |
| Git | any | `git --version` |

### API Keys Required (Phase 1)

| Service | Purpose | Get Free Key |
|---------|---------|-------------|
| **Groq** | Primary LLM (Llama 3.3 70B) | [console.groq.com](https://console.groq.com) |
| **Google Gemini** | LLM fallback | [aistudio.google.com](https://aistudio.google.com) |
| **Tavily** | Real web search | [app.tavily.com](https://app.tavily.com) |

All three have generous free tiers — no credit card required.

---

## Repository Structure

```
FinVerse-AI/
├── backend/               # FastAPI + LangGraph agent pipeline
│   ├── main.py
│   ├── .env               # Environment config (already created)
│   ├── requirements.txt
│   ├── core/              # config, logger, constants
│   ├── api/               # routes + websocket endpoint
│   ├── agents/            # orchestrator, state, nodes
│   ├── streaming/         # emitter, event_types
│   ├── services/          # agent_service
│   ├── tools/             # fallback, browser, search placeholders
│   ├── utils/             # helpers, retry, storage
│   └── data/              # users.json, transactions.json, logs.json
└── frontend/              # React + Vite + Zustand
    ├── index.html
    ├── vite.config.js
    ├── package.json
    └── src/
        ├── App.jsx
        ├── index.css
        ├── hooks/          # useWebSocket.js
        ├── store/          # streamStore.js (Zustand)
        ├── components/     # StreamEvent, StreamLog, QueryInput, Sidebar
        └── pages/          # DashboardPage
```

---

## Backend Setup

### 1 — Create a Virtual Environment

```powershell
cd backend
python -m venv venv
```

> **Windows — if PowerShell script execution is blocked:**
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```
> Then re-run `.\venv\Scripts\Activate.ps1`.
> Alternatively, skip activation and call the venv Python directly (see step 3).

### 2 — Activate the Virtual Environment

```powershell
# PowerShell
.\venv\Scripts\Activate.ps1

# CMD
venv\Scripts\activate.bat
```

### 3 — Install Dependencies

```powershell
# With venv activated
pip install -r requirements.txt

# OR without activation (use venv Python directly)
venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Installed packages:**

| Package | Version | Role |
|---------|---------|------|
| `fastapi` | 0.115.12 | Web framework |
| `uvicorn[standard]` | 0.34.0 | ASGI server |
| `websockets` | 14.2 | WebSocket transport |
| `pydantic` | 2.11.3 | Data validation |
| `pydantic-settings` | 2.8.1 | Settings from `.env` |
| `langgraph` | 0.3.31 | Agent graph framework |
| `langchain-core` | 0.3.55 | LangGraph dependency |
| `aiofiles` | 24.1.0 | Async file I/O |
| `httpx` | 0.28.1 | Async HTTP client |
| `python-dotenv` | 1.1.0 | `.env` loader |

### 4 — Configure Environment

The `.env` file is already created at `backend/.env`. Defaults work for local development.

```env
APP_NAME=FinVerse AI
APP_VERSION=0.1.0
DEBUG=true
HOST=0.0.0.0
PORT=8000
ALLOWED_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]

# Fill these in for Phase 1 tool integrations
TAVILY_API_KEY=
OPENAI_API_KEY=

# Agent behaviour
AGENT_STEP_DELAY=0.8    # seconds between streaming steps
AGENT_MAX_RETRIES=3
```

> **Note:** `AGENT_STEP_DELAY` controls how fast the dummy agent streams events.
> Increase it (e.g. `1.5`) for a slower, more dramatic effect.

### 5 — Start the Backend Server

```powershell
# With venv activated
python main.py

# Without activation
venv\Scripts\python.exe main.py
```

**Expected output:**

```
2026-04-11 22:30:00 | INFO     | __main__ | ════════════════════════════
2026-04-11 22:30:00 | INFO     | __main__ |   FinVerse AI v0.1.0  — starting up
2026-04-11 22:30:00 | INFO     | __main__ | ════════════════════════════
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**Available endpoints:**

| Method | URL | Description |
|--------|-----|-------------|
| `GET` | `http://localhost:8000/api/health` | Health check |
| `POST` | `http://localhost:8000/api/query` | REST query (non-streaming) |
| `WS` | `ws://localhost:8000/ws/stream` | Real-time streaming |
| `GET` | `http://localhost:8000/docs` | Swagger UI |
| `GET` | `http://localhost:8000/redoc` | ReDoc UI |

---

## Frontend Setup

### 1 — Install Dependencies

```powershell
cd frontend
npm install
```

**Installed packages:**

| Package | Version | Role |
|---------|---------|------|
| `react` | ^18.3.1 | UI library |
| `react-dom` | ^18.3.1 | DOM renderer |
| `zustand` | ^5.0.3 | State management |
| `vite` | ^6.2.2 | Build tool / dev server |
| `@vitejs/plugin-react` | ^4.3.4 | React fast refresh |

### 2 — Start the Dev Server

```powershell
npm run dev
```

**Expected output:**

```
  VITE v6.2.2  ready in 300 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: http://192.168.x.x:5173/
```

Open **http://localhost:5173** in your browser.

---

## Running Both Services

Open **two separate terminals** and run:

```powershell
# Terminal 1 — Backend
cd FinVerse-AI\backend
venv\Scripts\python.exe main.py

# Terminal 2 — Frontend
cd FinVerse-AI\frontend
npm run dev
```

---

## Verify Everything Works

### 1. Check backend is alive

```powershell
curl http://localhost:8000/api/health
```

Expected response:
```json
{
  "status": "ok",
  "app_name": "FinVerse AI",
  "version": "0.1.0",
  "uptime_seconds": 3.14,
  "timestamp": "2026-04-11T17:00:00+00:00"
}
```

### 2. Open the frontend

Navigate to `http://localhost:5173`. You should see:

- Header with **FinVerse AI** branding and a **CONNECTED** badge (green)
- Query input with suggested queries
- Empty stream log with a prompt to submit a query
- Right sidebar showing stats and agent steps

### 3. Submit a query

Click one of the suggested queries or type your own, then click **Analyse →** (or press `Ctrl+Enter`).

You should see the agent stream events in real-time:

```
🧠  THINKING    [planning]    Breaking down your query into sub-questions…
⚡  ACTION      [planning]    Plan ready: 1) Retrieve… 2) Identify… 3) Synthesise…
🧠  THINKING    [searching]   Scanning market data feeds for relevant signals…
⚡  ACTION      [searching]   Retrieved 5 relevant records.
🧠  THINKING    [processing]  Normalising raw search results into structured schema…
⚡  ACTION      [processing]  Processing complete. Key signals extracted.
🧠  THINKING    [final]       Composing final response with evidence citations…
✅  RESULT      [final]       Based on analysis of 5 financial records…
🎯  COMPLETE                  FinVerse AI analysis complete.
```

---

## Common Issues

### PowerShell script execution blocked

```
.\venv\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled
```

**Fix:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```
Or skip activation entirely and use `venv\Scripts\python.exe` directly.

---

### Port already in use

```
ERROR:    [Errno 10048] error while attempting to bind on address ('0.0.0.0', 8000)
```

**Fix:** Change `PORT=8001` in `backend/.env`, then update `WS_URL` in  
`frontend/src/hooks/useWebSocket.js`:
```js
const WS_URL = 'ws://localhost:8001/ws/stream'
```

---

### Frontend shows DISCONNECTED

- Confirm the backend is running on port `8000`
- Check browser console for WebSocket errors
- Verify `ALLOWED_ORIGINS` in `.env` includes `http://localhost:5173`
- The frontend auto-reconnects with exponential backoff — wait ~5 seconds

---

### `ModuleNotFoundError` on backend start

```
ModuleNotFoundError: No module named 'fastapi'
```

**Fix:** You're running the wrong Python. Use the venv Python explicitly:
```powershell
venv\Scripts\python.exe main.py
```

---

## Data Files

Located in `backend/data/` — automatically created on first startup if missing.

| File | Contents |
|------|----------|
| `users.json` | Seed user records (2 users) |
| `transactions.json` | Seed transaction records (3 trades) |
| `logs.json` | Agent run logs — appended after each query |

---

## Phase 1 Upgrade Checklist

When you're ready to move beyond the dummy agent:

- [ ] Replace `agents/nodes/dummy_node.py` with a real LLM node (OpenAI / Gemini)
- [ ] Activate `tools/search/tavily.py` — set `TAVILY_API_KEY` in `.env`
- [ ] Implement `tools/browser/pinchtab.py` with the PinchTab SDK
- [ ] Add JWT authentication middleware
- [ ] Swap `utils/storage.py` for PostgreSQL (e.g. SQLAlchemy + asyncpg)
- [ ] Add multi-agent routing in `agents/orchestrator.py` via conditional edges
