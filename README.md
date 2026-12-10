<div align="center">

# 🌬️ WindIntel GIS

### Find the signal in the landscape.

An interactive GIS screening tool for exploring wind-energy site conditions across **Maharashtra and Karnataka**.

[![React](https://img.shields.io/badge/React-19-149eca?logo=react&logoColor=white)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-8-646cff?logo=vite&logoColor=white)](https://vite.dev/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white)](https://www.python.org/)

[🚀 Open the live app](https://wind-intel-gis-1.onrender.com) ·
[📖 API documentation](https://wind-intel-gis.onrender.com/docs) ·
[💚 API health](https://wind-intel-gis.onrender.com/health)

</div>

---

## What is WindIntel?

WindIntel GIS lets you select a candidate location on an interactive map and review a first-pass view of its wind, terrain, land cover, and nearby mapped constraints.

It brings together local raster and vector datasets with GIS services from **MRSAC** and **Karnataka KGIS**. The goal is to support early exploration—not to replace field surveys, engineering studies, or official clearances.

## What you can explore

| Layer | What it shows |
|---|---|
| 💨 Wind | Wind-speed estimate at 100 m |
| ⛰️ Terrain | Elevation and slope |
| 🌱 Land cover | ESA WorldCover land-cover class |
| 🌳 Forest | Mapped forest information |
| 💧 Water and rivers | Mapped waterbodies and river features |
| ✈️ Airports | Nearby mapped airport features |
| 🚆 Railways | Nearby mapped railway lines |
| 🛣️ Highways | Nearby mapped highway features |
| 📍 Location context | State and district information |

## How it works

```mermaid
flowchart LR
    U[Choose a point on the map] --> F[React + Vite frontend]
    F --> B[FastAPI analysis API]
    B --> R[Local GIS rasters and boundaries]
    F --> G[MRSAC and KGIS public GIS services]
    R --> S[Screening summary]
    G --> S
```

In production, the browser queries the public MRSAC/KGIS GIS services directly. The backend handles local raster analysis, terrain requests, administrative boundaries, and the screening response.

## Run locally

### Requirements

- Python 3.12 recommended
- Node.js 20.19+ or 22.12+
- Git and Git LFS

### 1. Clone the repository and fetch GIS data

```powershell
git lfs install
git clone https://github.com/DhawalThombare37/Wind-Intel-GIS.git
cd Wind-Intel-GIS
git lfs pull
```

The raster datasets are tracked with Git LFS. Install Git LFS before cloning so the actual data files are downloaded.

### 2. Configure and run the backend

Create a `.env` file in the repository root:

```env
OPENTOPOGRAPHY_API_KEY=your_key_here
```

Install the Python dependencies and start the API:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
py -3.12 -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

The `.env` file is ignored by Git. Keep API keys out of source code and never put them in a `VITE_` variable.

### 3. Run the frontend

Open another PowerShell terminal:

```powershell
cd D:\path\to\Wind-Intel-GIS\frontend
npm ci
$env:VITE_API_URL = "http://127.0.0.1:8000"
npm run dev -- --host 127.0.0.1
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173).

### Useful local URLs

- Frontend: `http://127.0.0.1:5173`
- API health: `http://127.0.0.1:8000/health`
- Interactive API docs: `http://127.0.0.1:8000/docs`

## Deploy on Render

The app uses two Render services connected to the same GitHub repository.

### Backend — Web Service

- **Root directory:** repository root
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
- **Environment variable:** `OPENTOPOGRAPHY_API_KEY` — set this in Render’s service settings

### Frontend — Static Site

- **Root directory:** `frontend`
- **Build command:** `npm ci && npm run build`
- **Publish directory:** `dist`
- **Environment variable:** `VITE_API_URL` — the backend’s Render URL, with no trailing slash

If you change the frontend’s deployed domain, update the allowed CORS origin in `backend/main.py` and redeploy the backend.

## Data and services

WindIntel uses a combination of local data and external GIS services:

- Global Wind Atlas wind raster
- OpenTopography COP30 elevation data
- ESA WorldCover 2021 land-cover rasters
- Local Indian state and district boundary GeoJSON
- Local protected-area GeoJSON
- MRSAC and Karnataka KGIS map services for environmental and infrastructure screening

External service availability, coverage, and response time can vary. GIS results should be treated as indicative and independently verified.

## Project structure

```text
backend/       FastAPI API and GIS screening logic
data/
  processed/   State and district boundaries
  raw/         Wind, terrain, land-cover, and constraint data
frontend/
  src/         React application and map interface
requirements.txt
```

## Development checks

```powershell
# From the repository root
py -3.12 -m py_compile backend\main.py

# From frontend\
npm run lint
npm run build
```

## Important note

WindIntel GIS is an **early-stage screening tool**. A map result is not a legal determination, environmental approval, grid-connection assessment, or engineering recommendation. Verify candidate sites with current authoritative data, qualified professionals, and the relevant authorities.
