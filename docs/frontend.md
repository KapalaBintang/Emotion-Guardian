# Frontend Architecture

The web dashboard lives in `frontend/` and is built with **Next.js 16 (App Router)**, **React 19**, **TypeScript 5**, **Tailwind CSS 4**, **Recharts**, and **shadcn/ui** components.

## Components & Capabilities

All dashboard views are composed in [frontend/app/page.tsx](../frontend/app/page.tsx) and communicate strictly with the FastAPI REST API via [frontend/lib/api.ts](../frontend/lib/api.ts):

| Component | Purpose |
|---|---|
| `Navbar` ([Navbar.tsx](../frontend/components/Navbar.tsx)) | Displays current anger level pill, backend API status, ESP32 MQTT connection status, and a visible amber **`MOCK MODE`** badge whenever `GET /health` reports `mock_mode: true`. |
| `AnalyticsSection` ([AnalyticsSection.tsx](../frontend/components/AnalyticsSection.tsx)) | Renders Calm Score (`%` of Level 1–2 interactions), total interaction count, average anger level, Recharts Anger Timeline area chart, and Level 1–5 frequency distribution bar chart. |
| `AngerGauge` ([AngerGauge.tsx](../frontend/components/AngerGauge.tsx)) | Reactive visual orb showing the current anger level (1–5), `⚡ ACTIVE` vs `⛔ LLM HALTED` decision state, and an expandable de-escalation tip + `DecisionEngine` reasoning panel. |
| `VoiceController` ([VoiceController.tsx](../frontend/components/VoiceController.tsx)) | Triggers `POST /api/v1/interact` with selectable recording duration (`3s`, `5s`, `10s`) and shows last pipeline processing latency. |
| `DeviceMirror` ([DeviceMirror.tsx](../frontend/components/DeviceMirror.tsx)) | Visual digital twin of the 1.3" ST7789 240×240 TFT face, scrolling transcript ticker, LED glow state, DFPlayer MP3 track (`0001.mp3`–`0005.mp3`), servo state, and MQTT broker host. |
| `InteractionFeed` ([InteractionFeed.tsx](../frontend/components/InteractionFeed.tsx)) | Searchable, filterable (`All` / `Anger LV 3–5` / `Calm LV 1–2`) conversation history journal. |
| Quick Simulator Bar (`page.tsx`) | Client-side Level 1–5 preview buttons to inspect visual states without calling the backend. |

## API Polling & Environment Configuration

- `page.tsx` polls `GET /health`, `GET /api/v1/dashboard/stats`, `GET /api/v1/dashboard/history?limit=30`, and `GET /api/v1/dashboard/device` every **3.5 seconds** so interactions triggered from `backend/run_voice_loop.py` appear automatically.
- Copy `frontend/.env.example` to `frontend/.env.local` to configure:
  - `NEXT_PUBLIC_API_URL` (default: `http://localhost:8000`)
  - `NEXT_PUBLIC_DEFAULT_USER_ID` (default: `00000000-0000-0000-0000-000000000001`)
  - `NEXT_PUBLIC_MQTT_BROKER_HOST` (fallback display label when backend is unreachable; default: `localhost`)

## Running Locally

```bash
cd frontend
npm install
npm run dev       # http://localhost:3000
npm run lint      # ESLint
npx tsc --noEmit  # TypeScript check
npm run build     # Production build (requires network for Google Fonts Geist/Geist Mono)
```
