# Backend Architecture

The backend is a **Python 3.12+** **FastAPI** service managed with `uv` (`backend/pyproject.toml`). It follows a layered design with explicit dependency injection so AI models, database sessions, and MQTT clients can be tested or swapped independently.

## Module Layout (`backend/app/`)

| Package | Responsibility |
|---|---|
| `app/api/routes/` | HTTP endpoints only (`health.py`, `interaction.py`, `dashboard.py`). Validates payloads via Pydantic and delegates to services. |
| `app/api/dependencies.py` | Dependency factories (`get_ai_service`, `get_memory_service`). Lazy-imports `torch`/`faster-whisper`/`OpenRouterService` only when real modes are enabled; injects lightweight mocks when `AUDIO_INPUT_MODE=mock` or `LLM_PROVIDER=mock`. |
| `app/core/` | Typed `pydantic-settings` configuration (`config.py`) and async SQLAlchemy engine/session factory (`database.py`). |
| `app/audio/` | Host microphone capture (`stream.py`, `buffer.py`, `state.py`, `vad.py`, `endpoint.py`), `faster-whisper` (`whisper.py`), and offline audio mocks (`mock.py`). |
| `app/emotion/` | Abstract `BaseEmotionEngine` contract (`base.py`) and rule-based `HeuristicEmotionEngine` (`engine.py`). |
| `app/llm/` | Structural `LLMProvider` protocol (`base.py`), `OpenRouterService` (`openrouter.py`), `MockLLMService` (`mock.py`), and `ConversationContextBuilder` (`context.py`). |
| `app/prompts/` | Versioned plain-text prompt templates (`v1/system_prompt.txt`, `v1/user_context.txt`) loaded via `loader.py` (`PROMPT_VERSION`). See [backend/app/prompts/README.md](../backend/app/prompts/README.md). |
| `app/services/` | Core business logic: `AIService` (`ai.py`), `DecisionEngine` (`decision.py`), `MemoryService` (`memory.py`), `MQTTService` (`mqtt_service.py`). |
| `app/mqtt/` | Async `aiomqtt` client singleton (`client.py`), `Publisher` (`publisher.py`), `Subscriber` (`subscriber.py`), topic enum (`topics.py`), and Pydantic command/event models (`models.py`). |
| `app/models/` & `app/repositories/` | SQLAlchemy 2.0 ORM models (`User`, `Conversation`, `Memory`, `EmotionEvent`) and generic async repository pattern (`BaseRepository`). |
| `app/schemas/` | Pydantic v2 request, response, and internal pipeline contracts. |
| `app/utils/` | Root logging setup (`logger.py`, supports `LOG_FORMAT=text` and `LOG_FORMAT=json`). |
| `app/experimental/` | Standalone event-driven `StreamPipeline` prototype (not wired into `main.py`). |

## Testing & Quality Gates

- **Unit & integration tests**: `cd backend && uv run pytest -v` (mocks all external I/O — no mic, GPU, database, broker, or API key needed; enforces `fail_under = 80` coverage in `pyproject.toml`).
- **Linting & formatting**: `uvx ruff check app main.py tests ../evals`
- **Static type checking**: `uvx --with pydantic --with pydantic-settings --with fastapi --with sqlalchemy --with httpx --with tenacity mypy app main.py`
- **CI**: Automated via [.github/workflows/ci.yml](../.github/workflows/ci.yml) on pushes and pull requests to `main`.
