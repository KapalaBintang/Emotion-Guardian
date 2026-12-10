# Emotion Guardian

Real-time AI-powered IoT assistant that listens to speech, scores emotional escalation (Levels 1–5), enforces deterministic safety/action rules, generates supportive LLM guidance, and mirrors state onto an ESP32 desktop companion and Next.js dashboard.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB.svg?logo=python&logoColor=white)](backend/pyproject.toml)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688.svg?logo=fastapi&logoColor=white)](backend/main.py)
[![Next.js 16](https://img.shields.io/badge/Next.js-16-000000.svg?logo=next.js&logoColor=white)](frontend/package.json)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED.svg?logo=docker&logoColor=white)](docker-compose.yml)

<!-- TODO (Phase 3): Add GitHub Actions CI status badge once the workflow is added and passing. -->

---

## Demo

> **Media coming soon**: Screenshots, animated GIFs, and a short walkthrough video will be added before the `v0.1.0` release.

<!--
Uncomment after recording and placing assets under docs/assets/:

| Preview | Description |
|---|---|
| ![Dashboard Overview](docs/assets/dashboard-overview.png) | Next.js dashboard showing Calm Score, Anger Timeline, Level Distribution, Live Anger Orb, Voice Companion, and ESP32 Live Deck |
| ![End-to-End Voice Flow](docs/assets/demo-voice-flow.gif) | Triggering a voice interaction (Levels 1–5), watching the deterministic Level 5 LLM block, and seeing MQTT updates reflected in real time |
| ![ESP32 Hardware Companion](docs/assets/esp32-hardware.gif) | ESP32 with 1.3" ST7789 TFT face/message display, WS2812B LEDs, servo reaction, and DFPlayer audio playback responding to MQTT commands |

- **Short walkthrough video**: [Watch 90s demo](<VIDEO_URL>)
-->

---

## Why This Project

Frustration during coding, gaming, or high-stress work escalates fast — often before you notice your own tone rising. Emotion Guardian explores how to combine local voice processing, heuristic anger-escalation scoring, an LLM conversational companion, and physical IoT feedback into a low-latency desktop assistant. Its core architectural thesis is **AI orchestrates the conversation, while deterministic code governs system actions and hardware safety** — the LLM can advise and de-escalate, but it never decides system-level overrides or physical actuator triggers.

---

## Current Status & Limitations

Being upfront about what works today versus what is still planned:

- **Audio capture runs on the backend host microphone**: `POST /api/v1/interact` and `backend/run_voice_loop.py` capture audio from the host machine's microphone via `sounddevice` (`VoiceStream` + Silero VAD). **ESP32 I2S microphone capture (INMP441) and browser audio upload are not implemented yet.**
- **Request/response execution is the active path**: Production traffic runs through `POST /api/v1/interact` (`AIService`). An event-driven continuous pipeline (`backend/app/experimental/stream_pipeline.py` + `EventBus`) exists as an experimental prototype and is **not wired into `main.py`**.
- **Rule-based emotion scoring, not an ML classifier**: `HeuristicEmotionEngine` scores anger (1–5) using acoustic RMS volume, speaking rate (WPM), punctuation/casing, and an Indonesian/English lexicon — behind a pluggable `BaseEmotionEngine` interface so learned Speech Emotion Recognition (SER) models can be swapped in and benchmarked later.
- **Upcoming engineering items (tracked in [ROADMAP.md](ROADMAP.md))**: ESP32 I2S microphone capture, API authentication, and benchmarking learned SER models against the heuristic engine.

---

## Key Features

- **Streaming Endpoint Detection**: Captures audio chunks from the host microphone with Silero VAD (`snakers4/silero-vad`) and a finite state machine (`RecordingStateMachine`) to stop recording once the speaker pauses.
- **Local Speech-to-Text**: Transcribes utterances locally via `faster-whisper` with configurable model size, compute type, thread count, and optional language setting.
- **Pluggable Emotion Scoring (`BaseEmotionEngine`)**: Default `HeuristicEmotionEngine` combines volume RMS, speaking speed (WPM), exclamation/ALL-CAPS signals, and multilingual (Indonesian + English) keywords/profanity with Whisper phonetic artifact normalization into a 1–5 anger scale.
- **Deterministic Decision Engine**: `DecisionEngine` maps anger levels to structured `DecisionResult` actions — adding escalating warning context at Levels 3–4 and **bypassing the LLM completely (`block_llm`)** with a deterministic refusal at Level 5.
- **Context-Aware LLM Responses**: Uses LangChain (`ChatOpenAI`) routed through OpenRouter with short-term conversation history from PostgreSQL, boilerplate/canned-response filtering, and plain-text sanitization for speech/display output.
- **PostgreSQL Persistence & Analytics**: Async SQLAlchemy 2.0 + `asyncpg` + Alembic migrations storing `users`, `conversations`, `memories`, and `emotion_events`, exposed via `/api/v1/dashboard/{stats,history,device}`.
- **Bidirectional MQTT & ESP32 Hardware Execution**: `MQTTService` publishes a single unified `DeviceActionCommand` payload to `emotion_guardian/device/action`; the ESP32 `ActionEngine` drives an ST7789 240×240 TFT display, WS2812B LEDs, servo motor, and DFPlayer Mini audio tracks (`0001.mp3`–`0005.mp3`).
- **Real-Time Next.js 16 Dashboard**: Displays Calm Score, Anger Timeline, Level Distribution charts (Recharts), a live Anger Gauge, Voice Companion trigger, ESP32 chassis twin, searchable transcript feed, and a client-side Level 1–5 preview simulator.

---

## Architecture

```mermaid
flowchart LR
    Mic([Host Microphone / Voice UI]) --> API["FastAPI<br/>POST /api/v1/interact"]
    API --> AI["AIService<br/>Orchestrator"]

    subgraph Pipeline["Request/Response AI Pipeline"]
        AI --> ED["EndpointDetector<br/>VoiceStream + Silero VAD"]
        ED --> STT["WhisperService<br/>faster-whisper"]
        STT --> EE["HeuristicEmotionEngine<br/>BaseEmotionEngine (1–5)"]
        EE --> DE["DecisionEngine<br/>Deterministic Rules"]
        DE -->|"Level 1–4"| LLM["OpenRouterService<br/>LangChain ChatOpenAI"]
        DE -->|"Level 5: block_llm"| Refusal["Deterministic Refusal<br/>(LLM Bypassed)"]
    end

    AI <-->|"Read history / Log events"| DB[(PostgreSQL)]
    AI -->|"Unified DeviceActionCommand"| MQTT["MQTTService / aiomqtt"]
    MQTT <-->|"emotion_guardian/device/#"| Broker[(Eclipse Mosquitto)]
    Broker -->|"action payload"| ESP32["ESP32 ActionEngine<br/>TFT • LED • Servo • DFPlayer"]

    UI["Next.js 16 Dashboard"] -->|"Poll /dashboard/* & POST /interact"| API
```

### How One Interaction Flows

1. A client (Next.js Voice Companion, Swagger UI, or `run_voice_loop.py`) invokes `AIService.process_interaction()` (via `POST /api/v1/interact`).
2. `EndpointDetector` streams 512-sample chunks from the host microphone (`VoiceStream`), runs Silero VAD per chunk, buffers speech until the configured silence threshold (`SILENCE_THRESHOLD_MS`) or max length, and writes a temporary WAV file (always cleaned up in a `finally` block). If no speech or an empty transcript is detected, the pipeline short-circuits early.
3. `WhisperService` transcribes the WAV file locally using `faster-whisper`.
4. `HeuristicEmotionEngine` evaluates audio RMS, WPM, punctuation/casing, and keyword severity to produce `(emotion, anger_level 1–5, confidence)`.
5. `DecisionEngine` deterministically decides the action:
   - **Levels 1–2**: Normal LLM interaction (Level 1 tags `positive_reinforcement`).
   - **Level 3**: Proceeds to LLM with `warning_level=1`.
   - **Level 4**: Sends an immediate high-anger MQTT warning to the ESP32 before calling the LLM with `warning_level=2`.
   - **Level 5**: Short-circuits (`block_llm`), skips the LLM API call, logs the deterministic refusal to PostgreSQL, and publishes the Level 5 hardware command over MQTT.
6. For Levels 1–4, `MemoryService` loads up to 20 recent `Memory` turns, `MQTTService.notify_processing()` sets the device to a "Thinking..." state, and `OpenRouterService` generates the response.
7. `MemoryService.log_interaction()` commits the `EmotionEvent`, user `Memory`, and AI `Memory` to PostgreSQL, and `MQTTService.publish_action()` dispatches the final unified command to the ESP32.

> **Experimental event-driven mode**: `backend/app/experimental/stream_pipeline.py` implements an `EventBus`-based continuous listening pipeline with user barge-in/interrupt cancellation (`ConversationStateManager`). It is isolated under `app/experimental/` and not wired into `main.py`.

---

## Engineering Decisions

| Decision | Why (Backed by Implementation) |
|---|---|
| **Deterministic `DecisionEngine` outside the LLM** | LLMs are non-deterministic and susceptible to prompt injection or inconsistent leniency. By intercepting the pipeline between `HeuristicEmotionEngine` and `OpenRouterService` (`app/services/decision.py`), Level 5 refusals (`block_llm`) and hardware escalation triggers (`anger_level >= 4`) are guaranteed by pure Python rules rather than model compliance. |
| **Heuristic emotion engine behind `BaseEmotionEngine`** | `HeuristicEmotionEngine` (`app/emotion/engine.py`) provides fast, transparent, zero-GPU scoring from RMS volume, WPM, punctuation, and lexicon weights. Defining the abstract `BaseEmotionEngine` contract (`app/emotion/base.py`) allows dropping in a learned Speech Emotion Recognition (SER) model later without changing `AIService`. |
| **Provider-agnostic LLM protocol (`LLMProvider`) + OpenRouter** | `AIService` depends on the structural `LLMProvider` protocol (`app/llm/base.py`) rather than a vendor SDK. Routing through OpenRouter via `langchain-openai` allows swapping models via `OPENROUTER_MODEL` without code changes. |
| **Unified MQTT action payload & fault isolation** | Instead of scattering per-peripheral MQTT calls inside AI code, `AIService` calls semantic methods on `MQTTService` (`app/services/mqtt_service.py`), which emits one `DeviceActionCommand` JSON payload to `emotion_guardian/device/action`. `_safe_publish()` catches broker errors so an offline broker or ESP32 never crashes the HTTP API. |
| **PostgreSQL conversation memory + anti-repetition filtering** | Conversations, messages (`memories`), and `emotion_events` are stored in PostgreSQL via async SQLAlchemy repositories (`app/repositories/`). Before calling the LLM, `ConversationContextBuilder` (`app/llm/context.py`) injects the last 20 turns while filtering stale/duplicate boilerplate phrases so the model does not get stuck repeating canned responses. |
| **LLM error handling, retries & observability** | `OpenRouterService` uses an `httpx.AsyncClient` with explicit timeouts (`LLM_TIMEOUT_S=10.0`, `LLM_CONNECT_TIMEOUT_S=2.0`), retries transient network/5xx errors (`LLMTransientError`) up to 3 times via `tenacity` with exponential backoff, and fails fast on 429 rate limits (`LLMRateLimitError` → HTTP `503`) and 4xx client errors (`LLMError` → HTTP `500`). Each request logs latency breakdowns, token usage, and optional estimated USD cost when `LLM_PRICE_PER_1K_INPUT`/`LLM_PRICE_PER_1K_OUTPUT` are configured. |

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Backend API** | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `uv` |
| **Audio & AI Pipeline** | `sounddevice`, `soundfile`, Silero VAD (`torch`), `faster-whisper`, LangChain (`langchain-openai`), OpenRouter, `tenacity` |
| **Database** | PostgreSQL 16, SQLAlchemy 2.0 (async), `asyncpg`, Alembic |
| **IoT Messaging** | Eclipse Mosquitto (MQTT), `aiomqtt` (backend), `PubSubClient` + `ArduinoJson` v7 (ESP32) |
| **ESP32 Firmware** | C++ / Arduino via PlatformIO (`espressif32`), `TFT_eSPI` (ST7789 240×240), `FastLED` (WS2812B), `ESP32Servo`, `DFRobotDFPlayerMini` |
| **Frontend Dashboard** | Next.js 16 (App Router), React 19, TypeScript 5, Tailwind CSS 4, Recharts, shadcn/ui, Lucide |
| **Infrastructure** | Docker, Docker Compose, Makefile |

---

## Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) & Docker Compose
- Node.js 20+ (to run the Next.js dashboard)
- Optional: [OpenRouter API key](https://openrouter.ai/) & Python 3.12+ / [`uv`](https://docs.astral.sh/uv/) (only needed for live microphone + live LLM mode; Docker quick start defaults to offline **MOCK MODE**)

### 1. Fast Demo with Docker Compose (No Microphone or API Key Needed)

```bash
git clone https://github.com/KapalaBintang/Emotion-Guardian.git
cd Emotion-Guardian

# Copy the Docker env template (defaults to LLM_PROVIDER=mock and AUDIO_INPUT_MODE=mock)
cp backend/.env.docker.example backend/.env.docker

# Start emotion_guardian_api, postgres, and mosquitto
make up
# or: docker compose up -d
```

Verify the services:
- **Health check (shows `mock_mode` status)**: `http://localhost:8000/health`
- **Interactive OpenAPI docs**: `http://localhost:8000/docs`
- **PostgreSQL**: `localhost:5432` (default user `DEFAULT_USER_ID` is auto-seeded on startup)
- **Mosquitto MQTT**: `localhost:1883`

Try an end-to-end mock interaction immediately (exercises real `HeuristicEmotionEngine`, `DecisionEngine`, PostgreSQL persistence, and MQTT publish without loading `torch` or `faster-whisper`):

```bash
curl -X POST http://localhost:8000/api/v1/interact \
  -H "Content-Type: application/json" \
  -d '{"duration": 3, "transcript": "This build keeps failing and I am annoyed!"}'
```

> **Note on Mock Mode**: `LLM_PROVIDER=mock` and `AUDIO_INPUT_MODE=mock` are **for demos and automated testing only**. When active, the backend logs a startup warning, exposes `"mock_mode": true` on `GET /health`, and displays a **MOCK MODE** badge in the dashboard navbar. To use real OpenRouter responses inside Docker, set `LLM_PROVIDER=openrouter` and `OPENROUTER_API_KEY` in `backend/.env.docker`. For live microphone capture via `sounddevice`, run the FastAPI backend locally on your host (below).

### 2. Local Backend Development (Recommended for Live Microphone)

```bash
# Start only Postgres and Mosquitto in Docker
docker compose up -d postgres mosquitto

# Configure and run the FastAPI backend locally
cp backend/.env.example backend/.env
# Edit backend/.env with your OPENROUTER_API_KEY

cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn main:app --reload
```

For continuous hands-free terminal interaction (auto-creates a user row if empty):

```bash
cd backend
uv run python run_voice_loop.py
```

### 3. Run the Next.js Dashboard

```bash
cp frontend/.env.example frontend/.env.local
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. You can preview all 5 anger levels immediately using the built-in **Level 1–5 simulator bar** even without a microphone or ESP32 connected.

### 4. Flash the ESP32 Firmware (Optional)

```bash
cp firmware/src/config/secrets.h.example firmware/src/config/secrets.h
# Edit firmware/src/config/secrets.h with your WiFi SSID/password and MQTT broker IP

cd firmware
pio run -e esp32dev --target upload
pio device monitor
```

See [firmware/README.md](firmware/README.md) and [docs/firmware.md](docs/firmware.md) for wiring, `secrets.h` setup, and DFPlayer SD card track naming (`0001.mp3`–`0005.mp3`).

---

## Configuration Reference

### Backend (`backend/.env` / `backend/.env.docker`)

All backend settings are typed via `pydantic-settings` in [backend/app/core/config.py](backend/app/core/config.py):

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `openrouter` | `openrouter` or `mock` (offline demo/testing mode — no API key required) |
| `AUDIO_INPUT_MODE` | `microphone` | `microphone` or `mock` (synthetic audio/transcripts — skips loading `torch`/`faster-whisper`) |
| `PROMPT_VERSION` | `v1` | Prompt template subdirectory under `backend/app/prompts/` |
| `DATABASE_URL` | `postgresql+asyncpg://postgres:postgres@localhost:5432/emotion_guardian` | Async PostgreSQL connection string |
| `DEFAULT_USER_ID` | `00000000-0000-0000-0000-000000000001` | Auto-seeded UUID used when `user_id` is omitted in `POST /api/v1/interact` |
| `DEFAULT_USER_NAME` | `default` | Display name for the auto-seeded default user |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated allowed CORS origins (or `*` for open local dev) |
| `OPENROUTER_API_KEY` | `""` | OpenRouter API key (required when `LLM_PROVIDER=openrouter`) |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter OpenAI-compatible base URL |
| `OPENROUTER_MODEL` | `google/gemini-2.5-flash` | OpenRouter model identifier |
| `LLM_TEMPERATURE` | `0.7` | LLM sampling temperature |
| `LLM_MAX_TOKENS` | `60` | Maximum completion tokens (template sets `150`) |
| `LLM_TIMEOUT_S` | `10.0` | Total HTTP request timeout (seconds) for OpenRouter calls |
| `LLM_CONNECT_TIMEOUT_S` | `2.0` | Connection timeout (seconds) for OpenRouter calls |
| `LLM_PRICE_PER_1K_INPUT` | `None` | Optional input token price (USD / 1K tokens) for per-request cost logging |
| `LLM_PRICE_PER_1K_OUTPUT` | `None` | Optional output token price (USD / 1K tokens) for per-request cost logging |
| `WHISPER_MODEL` | `tiny` | `faster-whisper` model size (`tiny`, `base`, `small`, etc.; template sets `base`) |
| `WHISPER_DEVICE` | `cpu` | Inference device (`cpu` or `cuda`) |
| `WHISPER_COMPUTE_TYPE` | `int8` | CTranslate2 quantization type (`int8`, `float16`, `float32`) |
| `WHISPER_LANGUAGE` | `None` (auto-detect) | Optional ISO language code (e.g. `id`, `en`). Auto-detect can be unreliable on short utterances; lexicon and prompts currently target Indonesian and English |
| `WHISPER_CPU_THREADS` | `4` | CPU threads allocated to `faster-whisper` |
| `WHISPER_NUM_WORKERS` | `2` | Worker count for `faster-whisper` |
| `SAMPLE_RATE` | `16000` | Microphone capture sample rate (Hz) |
| `AUDIO_CHANNELS` | `1` | Audio channels (mono) |
| `SPEECH_THRESHOLD` | `0.5` | Silero VAD speech probability threshold (`0.0`–`1.0`) |
| `SILENCE_THRESHOLD_MS` | `1000` | Trailing silence duration (ms) to trigger speech endpoint |
| `NO_SPEECH_TIMEOUT_MS` | `5000` | Timeout (ms) when waiting for initial speech |
| `MAX_RECORDING_LENGTH_S` | `30` | Maximum single-utterance capture length (seconds) |
| `AUDIO_CHUNK_SIZE_SAMPLES` | `512` | Frame size passed to Silero VAD |
| `MQTT_HOST` | `localhost` | MQTT broker hostname or IP |
| `MQTT_PORT` | `1883` | MQTT broker port |
| `MQTT_USERNAME` | `None` | Optional MQTT broker username |
| `MQTT_PASSWORD` | `None` | Optional MQTT broker password |
| `MQTT_KEEPALIVE` | `60` | MQTT keepalive interval (seconds) |
| `MQTT_TLS` | `false` | Enable TLS for MQTT connections |
| `MQTT_CLIENT_ID` | `emotion_guardian_backend` | Prefix for unique backend MQTT client IDs |
| `MQTT_QOS` | `1` | Default MQTT QoS level |
| `MQTT_RETAIN` | `false` | Default MQTT retain flag |
| `LOG_LEVEL` | `INFO` | Python logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `LOG_FORMAT` | `text` | Log output format (`text` or `json` for structured JSON lines) |
| `ENABLE_STREAM_MODE` | `false` | Experimental `StreamPipeline` config flag (not wired into `main.py`) |

### Frontend (`frontend/.env.local`)

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | FastAPI backend base URL |
| `NEXT_PUBLIC_DEFAULT_USER_ID` | `00000000-0000-0000-0000-000000000001` | User UUID sent by the Voice Companion button |
| `NEXT_PUBLIC_MQTT_BROKER_HOST` | `localhost` | Fallback broker host displayed when the backend is unreachable |

---

## Testing & Evaluation

All backend tests mock external I/O (microphone, Silero VAD, Whisper, OpenRouter, PostgreSQL, MQTT) so they run offline with no API key or hardware required:

```bash
cd backend
uv run pytest -v
uvx ruff check app main.py tests ../evals
```

To run the offline heuristic emotion-escalation evaluation harness (and optional `--live-llm` response safety checks), see [evals/README.md](evals/README.md):

```bash
cd backend
uv run python ../evals/run_eval.py
```

---

## Project Structure

```text
.
├── backend/
│   ├── alembic/                 # PostgreSQL schema migrations
│   ├── app/
│   │   ├── api/routes/          # FastAPI routes (health, interaction, dashboard)
│   │   ├── audio/               # VoiceStream, AudioBuffer, Silero VAD, EndpointDetector, Whisper
│   │   ├── core/                # Pydantic Settings & async SQLAlchemy engine
│   │   ├── emotion/             # BaseEmotionEngine interface & HeuristicEmotionEngine
│   │   ├── experimental/        # Experimental EventBus, StreamPipeline, StreamRecorder, StateManager
│   │   ├── llm/                 # LLMProvider protocol, OpenRouterService, ConversationContextBuilder
│   │   ├── models/              # SQLAlchemy ORM models (User, Conversation, Memory, EmotionEvent)
│   │   ├── mqtt/                # Async MQTTClient, Publisher, Subscriber, topics & Pydantic models
│   │   ├── prompts/             # Versioned system prompt definitions
│   │   ├── repositories/        # Async database repository layer
│   │   ├── schemas/             # Pydantic request/response/domain schemas
│   │   ├── services/            # AIService, DecisionEngine, MemoryService, MQTTService
│   │   └── utils/               # Logging configuration
│   ├── tests/                   # Unit & integration tests
│   ├── Dockerfile               # Backend container image
│   ├── main.py                  # FastAPI entrypoint
│   ├── pyproject.toml           # Python dependencies & pytest config
│   └── run_voice_loop.py        # Continuous hands-free CLI voice loop
├── docs/                        # Technical documentation & archived internal notes
├── firmware/                    # ESP32 PlatformIO project (TFT, LED, Servo, DFPlayer, MQTT)
├── frontend/                    # Next.js 16 real-time web dashboard
├── mosquitto/config/            # Eclipse Mosquitto broker configuration
├── docker-compose.yml           # Backend + PostgreSQL 16 + Mosquitto stack
├── Makefile                     # Convenience commands (up, down, logs, restart, rebuild)
├── ROADMAP.md                   # Public roadmap
├── CONTRIBUTING.md              # Contribution guidelines
└── SECURITY.md                  # Security policy & self-hosting notes
```

---

## Limitations & Responsible Use

- **Not a medical or mental-health device**: Emotion Guardian is an experimental engineering and IoT personal-productivity project. It is **not** a clinical tool, therapist, crisis intervention service, or substitute for professional mental-health support.
- **Voice data & privacy**: Audio captured during an interaction is written to a temporary WAV file on the backend host and deleted in a `finally` block after processing. However, **text transcripts, AI responses, and anger-level events are persisted in PostgreSQL**, and transcripts (plus up to 20 recent conversation turns) are sent to OpenRouter when the anger level is 1–4. Do not speak sensitive personal, financial, or confidential data near the active microphone.
- **Known detection failure modes** (documented with observed smoke-test examples in [docs/evaluation.md#known-failure-modes](docs/evaluation.md#known-failure-modes)):
  - Because `HeuristicEmotionEngine` relies on RMS volume, WPM, punctuation, and a keyword lexicon, it **under-detects quiet or sarcastic anger** (`eval-023`, `eval-024`) and can **over-escalate loud profanity into Level 5** (`eval-016`–`eval-019`), triggering a premature deterministic `block_llm` refusal instead of Level 4 de-escalation.
  - The current keyword lexicon and system prompt are tuned primarily for **Indonesian and English**; performance in other languages is untested.
- **Local-network security posture**: The API has no authentication layer yet, and the default Mosquitto config enables `allow_anonymous true` without TLS. `docker-compose.yml` binds PostgreSQL and Mosquitto to `127.0.0.1` by default — see [docs/deployment.md](docs/deployment.md) and [SECURITY.md](SECURITY.md) before exposing MQTT to a LAN.

---

## Documentation

- [System Architecture & Sequence Diagram](docs/architecture.md)
- [API Reference](docs/api.md)
- [AI Pipeline Details](docs/ai.md)
- [Backend Architecture](docs/backend.md)
- [Database Schema & Migrations](docs/database.md)
- [Frontend Dashboard](docs/frontend.md)
- [ESP32 Firmware & Hardware Guide](docs/firmware.md)
- [Deployment & LAN MQTT Security](docs/deployment.md)
- [Evaluation Methodology & Known Failure Modes](docs/evaluation.md)
- [Architecture Decision Records (ADRs)](docs/decisions.md)
- [Prompt Management](backend/app/prompts/README.md)

---

## Roadmap, Contributing & License

- **Roadmap**: See [ROADMAP.md](ROADMAP.md) for current progress and upcoming milestones (including benchmarking learned SER models against the heuristic engine and ESP32 I2S mic streaming).
- **Contributing**: Contributions are welcome — please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md).
- **License**: Released under the [MIT License](LICENSE).
