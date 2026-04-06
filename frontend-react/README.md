# GaiaGuard Telangana — React admin UI

## Setup

```powershell
cd frontend-react
npm install
```

Copy `.env.example` to `.env` and set `VITE_API_URL` and `VITE_ADMIN_TOKEN` to match the Flask API (`ADMIN_API_TOKEN`).

## Run (development)

```powershell
npm run dev
```

Open `http://127.0.0.1:5173`. Start the Flask backend on port 5000 first.

## Build

```powershell
npm run build
npm run preview
```
