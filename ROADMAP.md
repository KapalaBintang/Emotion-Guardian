# Roadmap

This roadmap reflects the current state of Emotion Guardian and planned work. Items marked completed are implemented in this repository today; planned items represent future direction.

## Completed

- **Core Voice & AI Backend (FastAPI)**
  - Streaming microphone endpoint detection on the backend host (`VoiceStream` + Silero VAD + `RecordingStateMachine`).
  - Speech-to-text transcription via `faster-whisper`.
  - Heuristic anger-level scoring (Levels 1–5) combining audio RMS volume, speaking rate (WPM), punctuation/casing, and multilingual keyword/profanity lexicons.
  - Deterministic `DecisionEngine` separating rule enforcement from LLM generation (Levels 1–4 guide LLM tone; Level 5 bypasses the LLM with a refusal message).
  - OpenRouter LLM integration via LangChain (`langchain-openai`) with conversation context windowing.
- **Persistence & Analytics (PostgreSQL)**
  - Async SQLAlchemy 2.0 models (`users`, `conversations`, `memories`, `emotion_events`), repository layer, and Alembic migrations.
  - Dashboard analytics endpoints (`/api/v1/dashboard/stats`, `/history`, `/device`).
- **IoT Hardware & MQTT Integration (ESP32 + Mosquitto)**
  - Async MQTT client, publisher, and subscriber with unified `DeviceActionCommand` payloads (`emotion_guardian/device/action`).
  - ESP32 PlatformIO firmware (`ActionEngine`) driving ST7789 240×240 TFT display, WS2812B LEDs, servo motor, and DFPlayer Mini audio playback.
- **Web Dashboard (Next.js 16)**
  - Live anger level monitor, voice interaction trigger, ESP32 visual twin, Recharts analytics, searchable conversation stream, and Level 1–5 visual simulator.
- **Containerization**
  - Docker Compose setup for FastAPI backend, PostgreSQL 16, and Eclipse Mosquitto.

## In Progress / Next Up

- **Engineering Quality & Reproducibility**
  - Fix OpenRouter async retry/HTTP client handling and bring unit/integration tests in sync with async services.
  - Add offline/mock audio and LLM modes + automatic default user seeding so reviewers can run the full stack via Docker without a microphone or API key.
  - Add GitHub Actions CI (ruff, mypy, pytest, Docker build) and pre-commit hooks.
  - Add an evaluation harness for heuristic emotion-escalation accuracy and LLM safety/formatting checks.
- **Firmware Polish**
  - Implement true non-blocking `blink_red` and `rapid_flash_red` LED animations in `RGBLed` (currently falls back to solid red).
  - Wire `HeartbeatService` into active `main.cpp` so the ESP32 publishes periodic health telemetry.

## Future

- **Edge Audio Capture**: Stream audio directly from an ESP32 INMP441 I2S microphone (or browser WebAudio upload) instead of capturing from the backend host microphone.
- **Continuous Event-Driven Pipeline**: Promote the experimental `StreamPipeline` (interrupt handling + barge-in support) into production wiring.
- **Security Hardening**: Add JWT/API-key authentication for the API and dashboard, plus MQTT username/password and TLS configuration guides for non-local deployments.
- **Learned Speech Emotion Recognition**: Benchmark lightweight acoustic SER models (e.g., wav2vec2/HuBERT fine-tunes) against the current heuristic engine to detect quiet or sarcastic frustration.
- **Rich Conversational Memory**: Explore graph-based or semantic (`pgvector`) long-term trigger tracking across sessions.
