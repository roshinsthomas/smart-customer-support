# Frontend notes

- Pages in `src/pages/`; shared UI (badges, SLA tag, ticket table, `usePolling`) in `src/components.jsx`.
- Staff routes: `/dashboard`, `/my-tickets`; customer routes: `/requests`, `/new`; both: `/tickets/:id`.
- Priority colours: URGENT red (pulsing, red row border), HIGH orange, MEDIUM yellow, LOW grey.
  Classes `level-*`, `row-*`, `sla-breached`, `tag stale` in `src/index.css`.
- Backend is reached via the Vite proxy (`/api` → `http://127.0.0.1:8000`); set `VITE_API_URL` to override.
- Verify changes with `npm run build` and `npm run lint`.
