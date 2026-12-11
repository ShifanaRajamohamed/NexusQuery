# NexusQuery AI Frontend

React 19 + TypeScript + Vite + Tailwind CSS client for NexusQuery AI.

## Scripts

- `npm run dev` — Start Vite dev server on `http://localhost:5173` (proxies `/api` and `/health` to `http://localhost:8000`)
- `npm run typecheck` — Run strict TypeScript check (`tsc -b`)
- `npm run build` — Run TypeScript check and build production bundle into `dist/`
- `npm run preview` — Preview production build locally

## Environment

- `VITE_API_URL` (optional): Base URL for the backend API. Leave empty when using the Vite dev proxy or Nginx reverse proxy in Docker.
