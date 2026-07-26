# Backend Architecture

The backend is built in **Python 3.12+** using **FastAPI**. It enforces strict separation of concerns through Layered Architecture and Dependency Injection.

## Folder Structure Deep Dive

### `app/api/`
- **`routes/`**: Endpoint definitions (e.g., `interaction.py`). Responsible *only* for HTTP request validation, invoking services, and returning formatted JSON responses. No business logic belongs here.
- **`dependencies.py`**: FastAPI dependency injection factories. Provides properly instantiated services (like `AIService` and `MemoryService`) to the routes, preventing tight coupling.

### `app/services/`
Contains the core business logic.
- **`ai.py` (`AIService`)**: The central orchestrator. It manages the pipeline: Audio → STT → Emotion Engine → Decision Engine → LLM. It operates synchronously for real-time processing.
- **`memory.py` (`MemoryService`)**: High-level wrapper over the Database Repositories. It handles logic like "Get or Create User", "Find Active Conversation", and "Log Interaction" (which writes both Memories and EmotionEvents in one transaction).
- **`decision.py` (`DecisionEngine`)**: Deterministic rules engine. Based on the anger level (1-5), it decides whether the LLM is allowed to generate a response, whether a strict warning must be appended to the LLM prompt, or whether the system must block the LLM entirely and issue a hardcoded punishment.

### `app/repositories/`
- **`base.py` (`BaseRepository`)**: A Generic class utilizing SQLAlchemy `AsyncSession` to provide fundamental CRUD operations (`get_by_id`, `create`, `update`, `delete`).
- Specific implementations (e.g., `UserRepository`) inherit from `BaseRepository` and add domain-specific queries (e.g., `get_by_username`).

### `app/models/`
SQLAlchemy 2.0 declarative base models. These represent the exact structure of the PostgreSQL tables.

### `app/schemas/`
Pydantic V2 models. These validate HTTP inputs and outputs, ensuring the API boundaries are strongly typed and self-documenting in Swagger UI.

## Testing Strategy

- **Pytest**: Used as the standard test runner.
- **Fixtures**: Heavy use of `pytest.fixture` and `unittest.mock.MagicMock` / `AsyncMock` to isolate layers during unit testing.
- **Coverage**: The goal is >80% coverage. Currently hovering around 93%. Tests ensure deterministic paths (like the `DecisionEngine` blocking the LLM) are heavily verified.
