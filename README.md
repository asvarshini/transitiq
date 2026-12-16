# TRANSITIQ – Intelligent, Inclusive and Personalized Public Transport Journey Planner

One Journey. Every Language. Inclusive Mobility for Everyone.

TRANSITIQ is a Karnataka-focused journey planner built with a **FastAPI** backend and a **React + Vite** frontend. It plans multimodal journeys (bus, city bus, metro, train, walking), ranks alternatives with several criteria, supports accessibility preferences, 13 languages, voice input/output where the browser supports it, a travel assistant, community reports, notifications, an admin dashboard and GTFS static import.

> **Data honesty:** Transport routes, fares, schedules and accessibility labels come from a hand-built **demo sample dataset**. They are not live or official operator data. Every route shows its data source and the app never shows live vehicle positions. The admin dashboard shows real database statistics.

## Project structure

```
D:\pu
├─ backend\              FastAPI app, SQLite database, tests
│  ├─ app\               config, models, routers, services, demo dataset
│  ├─ tests\             pytest API tests
│  ├─ requirements.txt
│  └─ .env.example       environment variable reference
├─ frontend\             React + Vite app
│  ├─ src\components\    planner, map, route cards, navbar, voice, a11y panel
│  ├─ src\pages\         home, assistant, community, auth, profile, admin
│  ├─ src\contexts\      settings, auth, toast
│  ├─ src\locales\       built translation files for 13 languages
│  ├─ locales-src\       translation override files (source of truth)
│  ├─ scripts\           locale build/check and key extraction tools
│  └─ tests\             node:test unit tests for utilities
└─ .venv\                Python virtual environment
```

## Requirements

- Windows with PowerShell
- Python 3.11+ (this project was tested with Python 3.13)
- Node.js 18+ and npm (tested with Node 24)

## Run the backend (Windows PowerShell)

```powershell
cd D:\pu\backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

First start creates `backend\transitiq.db`, seeds the demo transport data, alerts, sample reports and two accounts.

To recreate the environment from scratch:

```powershell
cd D:\pu\backend
python -m venv ..\.venv
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Backend URLs:

- API: http://127.0.0.1:8000
- Swagger docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health

## Run the frontend (Windows PowerShell)

Open a second PowerShell window:

```powershell
cd D:\pu\frontend
npm install
npm run dev
```

Frontend URL: http://127.0.0.1:5173

The dev server proxies `/api` and `/uploads` to `http://127.0.0.1:8000`.

Production build and preview:

```powershell
cd D:\pu\frontend
npm run build
npm run preview
```

Preview URL: http://127.0.0.1:4173

## Demo accounts

| Role   | Email                | Password   |
|--------|----------------------|------------|
| Admin  | admin@transitiq.in   | Admin@123  |
| User   | demo@transitiq.in    | Demo@123   |

These are local demo defaults. Before any public deployment change `ADMIN_PASSWORD`, `DEMO_USER_PASSWORD` and `JWT_SECRET` in the backend environment (see `backend\.env.example`). The app also works in guest mode for planning journeys.

## Environment variables

The backend reads variables from the process environment. `backend\.env.example` lists every variable with defaults. Example in PowerShell:

```powershell
cd D:\pu\backend
$env:JWT_SECRET = "use-a-long-random-secret-here"
$env:GEOCODING_ONLINE = "true"
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Important variables:

- `JWT_SECRET` – signing secret for login tokens
- `DATABASE_URL` – defaults to SQLite `backend\transitiq.db`; PostgreSQL is configurable
- `CORS_ORIGINS` – allowed frontend origins
- `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `DEMO_USER_EMAIL`, `DEMO_USER_PASSWORD` – seeded accounts
- `GEOCODING_ONLINE`, `NOMINATIM_URL`, `NOMINATIM_USER_AGENT` – online place search
- `UPLOAD_DIR`, `MAX_UPLOAD_BYTES` – report photo storage (JPEG/PNG/WebP, 2 MB)
- `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` – optional assistant rephrasing; keep on the backend only
- `SEED_DEMO_DATA` – seed the labelled demo dataset on first start

## Tests and checks

Backend (pytest):

```powershell
cd D:\pu\backend
..\.venv\Scripts\python.exe -m pytest tests -q
```

Frontend build, locale check and unit tests:

```powershell
cd D:\pu\frontend
npm run check:locales
npm run test:unit
npm run build
```

## Languages

The interface supports 13 languages: English, Kannada, Hindi, Tamil, Telugu, Malayalam, Marathi, Bengali, Urdu (right-to-left), Gujarati, Punjabi, Odia and Assamese.

- English, Kannada and Hindi have full UI translations (399/399 keys).
- The other 10 languages translate the core navigation, planner, route, assistant, community, auth and accessibility strings (137/399 keys). Untranslated keys fall back to English, and the language selector marks partial languages with a percentage.
- Translation sources live in `frontend\locales-src\`. After editing them run `node scripts/build-locales.mjs` to regenerate `src\locales\`.
- UI translation does not translate route step text returned by the backend in English.

## Data and limitations

- Journey routes, fares, times and accessibility labels are demo sample data.
- Accessibility status is shown as verified accessible, verified inaccessible, user reported or unverified. Unverified stops never count as accessible for the strict filter.
- Delay estimates are transparent rule-based estimates, not live predictions. No live vehicle positions are shown.
- Community reports start as user reported and unverified until a moderator verifies them.
- Geocoding uses a local Karnataka gazetteer first and OpenStreetMap Nominatim when online; when offline it falls back to the gazetteer.
- GTFS static zip import works for stops, routes, trips and stop_times; calendar files are optional. GTFS-Realtime is not implemented.
- Offline support caches saved journeys, the last journey plan and favourites in the browser. Live data is not available offline. Notifications work while the app is open in a browser tab; background push is not implemented.
- The AI assistant is rule-based and does not invent schedules or fares. It can optionally rephrase replies through an LLM when `LLM_API_KEY` is set on the backend.
- Voice input and text-to-speech depend on browser support and installed voices.

## Deployment notes

1. Set secure values for `JWT_SECRET`, `ADMIN_PASSWORD`, `DEMO_USER_PASSWORD` and `CORS_ORIGINS` on the backend host.
2. Run the backend with a production server, for example:
   `uvicorn app.main:app --host 0.0.0.0 --port 8000` behind a reverse proxy.
3. Build the frontend with `npm run build`. Serve `frontend\dist` from any static host and proxy `/api` and `/uploads` to the backend (the Vite preview proxy shows the expected routes). Alternatively, set a reverse proxy that serves the frontend and forwards `/api` and `/uploads`.
4. For PostgreSQL install a driver such as `psycopg2-binary` and set `DATABASE_URL`. The app creates its tables automatically on start.
5. Real transport data can be loaded by an admin through the GTFS import in the admin dashboard. Review GTFS accessibility fields before treating imported stops as accessible.
