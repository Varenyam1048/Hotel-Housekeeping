# Hotel Housekeeping

A small, phone-first hotel housekeeping application. This first phase contains the project configuration, a FastAPI health endpoint, and a React page that displays the API connection state.

## Prerequisites

- Python 3.11 or newer
- Node.js 20.19 or newer

Gemini is optional in this phase. The backend starts without `GEMINI_API_KEY`.

## Windows (PowerShell)

Open PowerShell in the repository root.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

The API is available at <http://localhost:8000>. Leave this terminal running.

### Frontend

Open a second PowerShell window in the repository root.

```powershell
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>.

### Checks

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest
python -m ruff check .

cd ..\frontend
npm run lint
npm run typecheck
npm run build
```

## macOS/Linux

Open a terminal in the repository root.

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --reload
```

The API is available at <http://localhost:8000>. Leave this terminal running.

### Frontend

Open a second terminal in the repository root.

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>.

### Checks

```bash
cd backend
source .venv/bin/activate
python -m pytest
python -m ruff check .

cd ../frontend
npm run lint
npm run typecheck
npm run build
```

## Configuration

Backend settings are read from environment variables or `backend/.env`. Start by copying `backend/.env.example`; never commit the resulting `.env` file. `CORS_ORIGINS` accepts a comma-separated list when more than one frontend origin is needed.

During local development, Vite proxies `/api` requests to `http://localhost:8000`.

## Try the Gemini parser manually

The automated tests use fakes and never call Gemini. To run the eight sample messages against
Gemini yourself, set your key only in the current terminal and run the script from `backend`.

PowerShell:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
$env:GEMINI_API_KEY="your-key"
python scripts\try_ai.py
```

macOS/Linux:

```bash
cd backend
source .venv/bin/activate
export GEMINI_API_KEY="your-key"
python scripts/try_ai.py
```

## Supporting dependency notes

- `uvicorn` runs the FastAPI application locally.
- `httpx` is required by FastAPI's test client.
- `tzdata` supplies IANA timezone data on Windows for `HOTEL_TIMEZONE`.
- `@tailwindcss/vite` is Tailwind's official Vite integration.
- The ESLint plugins and TypeScript type packages provide linting and type information for the required frontend stack.
