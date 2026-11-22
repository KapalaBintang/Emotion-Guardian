# Living Task List

This document organizes past, current, and future tasks across the project. 

## 🟢 Completed (Phase 0 - 11)
- [x] **Project Setup**: FastAPI, `uv`, `.env`, logging setup.
- [x] **Audio System**: Implement `AudioRecorder` and Silero VAD.
- [x] **Speech Recognition**: Integrate `faster-whisper` for STT.
- [x] **Emotion Engine**: Implement `HeuristicEmotionEngine` (volume, speed, punctuation, keywords, graduated Levels 1-5).
- [x] **LLM Integration**: Implement OpenRouter Service (migrated from Gemini).
- [x] **AI Pipeline**: Orchestrate STT -> Emotion -> LLM.
- [x] **FastAPI Routing**: Implement `/api/v1/interact` route.
- [x] **Decision Engine**: Rule-based override of LLM based on anger level.
- [x] **Database & Migrations**: Setup PostgreSQL with SQLAlchemy and Alembic.
- [x] **Memory Persistance**: Log EmotionEvents and Memory threads on each `/interact`.
- [x] **MQTT Backend Layer**: `MQTTClient`, `Publisher`, `Subscriber`, `MQTTService` facade.
- [x] **Firmware MQTT Integration**: `MQTTClient` (C++), `ActionEngine`, `HeartbeatService`.
- [x] **Web Dashboard (Frontend)**: Next.js 16 (App Router) + TypeScript + Tailwind CSS v4 + shadcn/ui + Recharts (Live Anger Monitor, Voice Controller, ESP32 Device Twin, Analytics, and Interaction Stream).
- [x] **Backend Dashboard APIs**: Added `/api/v1/dashboard/stats`, `/api/v1/dashboard/history`, `/api/v1/dashboard/device`, and CORS support.
- [x] **Backend ↔ Firmware Flow Bugfixes**:
  - [x] Fixed backend subscribe namespace (`guardian/device/#` → `emotion_guardian/device/#`)
  - [x] Fixed topic name mismatch (`device/events` → `device/event`)
  - [x] Swapped `MQTTManager` for `MQTTClient` in `main.cpp` (structured JSON LWT/status)
  - [x] Aligned `HeartbeatEvent` schema with firmware payload (`uptime_ms`, `free_heap`, etc.)
  - [x] Removed deprecated `guardian/*` per-device topics and dead publisher methods

## 🟡 In Progress (Sprint 12 / Week 2 Planning)
- [ ] Refactor integration tests to accommodate the DB connection logic on the `/interact` route.
- [ ] Containerize the application using `Dockerfile` and `docker-compose.yml`.

## 🔴 Blocked
- *None currently.*

## 🔵 Future & Enhancements

### Low Priority
- [x] Create a web dashboard (Frontend) for users to review their anger history.
- [ ] Add JWT authentication.

### High Priority (Hardware Integration - Week 2)
- [ ] Setup local MQTT Broker (e.g., Mosquitto).
- [ ] Write ESP32 C++ client code to capture audio and POST to backend.
- [ ] Integrate WS2812 LED feedback based on anger level.
- [ ] Integrate physical punishment mechanisms (e.g., Servo).

### Technical Debt & Improvements
- [ ] Replace simple Conversation/Memory schema with full `LangGraph` implementation for dynamic conversation state routing and deep memory context.
- [ ] Fine-tune the Emotion Engine weights for more accurate heuristic classification.
- [ ] Remove or consolidate dead `CommandHandler` / `MQTTManager` classes from firmware (no longer used in `main.cpp`).

## 🐞 Bugs
- *None known at this time. Pipeline coverage is at ~93%.*
