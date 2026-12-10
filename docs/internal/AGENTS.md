# Project Overview

Emotion Guardian is an AI-powered IoT assistant designed to help users regulate anger in real-time. It actively listens to a user's voice, detects emotional escalation, and responds using a Large Language Model (OpenRouter/LangChain) with firm but supportive guidance. The system is built with a decoupled architecture where AI orchestrates the logic, and deterministic rule engines govern system actions (like punishments and warnings).

# Goals

The primary business goal is to provide a robust, production-ready AI backend capable of intercepting aggressive behavior and de-escalating it. Future iterations aim to integrate with IoT hardware (ESP32) for physical feedback (visual warnings via LEDs, audio via speakers) and implement gamified "calm score" tracking.

# Tech Stack

- **Frontend**: Not yet implemented (planned for Week 3+).
- **Backend**: FastAPI (Python 3.12+).
- **Database**: PostgreSQL (via asyncpg, SQLAlchemy 2.0, Alembic migrations).
- **AI**: 
  - LLM: OpenRouter via LangChain (`langchain-openai`).
  - STT (Speech-To-Text): faster-whisper.
  - VAD (Voice Activity Detection): Silero VAD.
- **IoT**: (Future) ESP32, MQTT Broker, Servos, WS2812 LEDs, DFPlayer.
- **Infrastructure**: `uv` (dependency management), Pytest (testing), Uvicorn (server). 

# Repository Structure

```
.
├── app/
│   ├── api/          # FastAPI routes, dependencies, error handling
│   ├── audio/        # AudioRecorder, Silero VAD, WhisperSTT 
│   ├── core/         # Settings (pydantic-settings), Database sessions
│   ├── emotion/      # Emotion Engines (Heuristic rules)
│   ├── llm/          # OpenRouterService, LangChain prompts
│   ├── models/       # SQLAlchemy models (User, Memory, etc.)
│   ├── repositories/ # DB Data access layer (Repository pattern)
│   ├── schemas/      # Pydantic models (Input/Output validation)
│   ├── services/     # Business logic (AIService, MemoryService, DecisionEngine)
│   └── utils/        # Logging, helpers
├── tests/            # Unit and Integration test suite (pytest)
├── alembic/          # Database migration scripts
├── docs/             # Technical documentation and ADRs
└── main.py           # FastAPI application entry point
```

# Coding Standards

- **Naming convention**: Python `snake_case` for variables/functions, `PascalCase` for classes.
- **Formatting**: Adhere to modern Python standards (e.g., Black/Ruff formatting).
- **Error handling**: Use custom exceptions in `app/*/exceptions.py`. Do NOT return generic 500s where specific HTTP errors (400, 429) make sense. Use the global exception handlers in `main.py`.
- **Logging**: Use Python `logging`. Do not log sensitive API keys or raw audio files permanently.
- **API design**: FastAPI with complete Pydantic response models, schemas, and OpenAPI documentation. No business logic in API routes.
- **Database rules**: Use SQLAlchemy 2.0 async style (`AsyncSession`). Follow the Repository Pattern for data access.

# Development Rules

- **Never break existing APIs.** The `/api/v1/interact` contract must remain stable for the future IoT ESP32 client.
- **Always keep backward compatibility.**
- **Never remove existing features without confirmation.**
- **Write clean modular code.** Follow SOLID principles and Dependency Injection (`Depends` in FastAPI).
- **Prefer reusable components.** 
- **Keep security in mind.**
- **Keep documentation updated.** Modify `docs/` and root `.md` files when architectural changes occur.

# AI Agent Workflow

Before implementing anything:

1. Read `PROJECT_CONTEXT.md`
2. Read `ARCHITECTURE.md`
3. Read current Sprint file (`SPRINT_11.md` or active)
4. Read `TODO.md`
5. Read `docs/*`
6. Then start coding.
