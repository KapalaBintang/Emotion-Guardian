# Database Architecture

Emotion Guardian uses **PostgreSQL 16** accessed asynchronously via `SQLAlchemy 2.0` and `asyncpg`. Schema migrations are managed by **Alembic** (`backend/alembic/`).

## Entity Relationship Model

Verified against ORM definitions in `backend/app/models/`:

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : "starts"
    CONVERSATIONS ||--o{ MEMORIES : "contains"
    CONVERSATIONS ||--o{ EMOTION_EVENTS : "logs"

    USERS {
        UUID id PK
        VARCHAR name
        TIMESTAMPTZ created_at
    }

    CONVERSATIONS {
        UUID id PK
        UUID user_id FK
        TIMESTAMPTZ start_time
        TIMESTAMPTZ end_time
        VARCHAR status
    }

    MEMORIES {
        UUID id PK
        UUID conversation_id FK
        VARCHAR role
        TEXT content
        TIMESTAMPTZ timestamp
        JSONB metadata_col
    }

    EMOTION_EVENTS {
        UUID id PK
        UUID conversation_id FK
        TIMESTAMPTZ timestamp
        VARCHAR emotion_label
        INTEGER anger_level
    }
```

## Table Details

- **`users`** (`app/models/user.py`): `id` (UUID PK), `name` (non-null string), `created_at` (timezone-aware UTC timestamp). On FastAPI startup, `main.py` idempotently seeds `DEFAULT_USER_ID` (`DEFAULT_USER_NAME`) via `MemoryService.ensure_user()`.
- **`conversations`** (`app/models/conversation.py`): `id` (UUID PK), `user_id` (FK → `users.id`, `ON DELETE CASCADE`), `start_time`, `end_time` (nullable), `status` (default `"active"`).
- **`memories`** (`app/models/memory.py`): `id` (UUID PK), `conversation_id` (FK → `conversations.id`, `ON DELETE CASCADE`), `role` (`"user"`, `"ai"`, or `"system"`), `content` (`Text`), `timestamp`, `metadata_col` (`JSONB`, nullable).
- **`emotion_events`** (`app/models/emotion_event.py`): `id` (UUID PK), `conversation_id` (FK → `conversations.id`, `ON DELETE CASCADE`), `timestamp`, `emotion_label`, `anger_level` (`1`–`5`).

## Migrations (Alembic)

`backend/entrypoint.sh` automatically runs `uv run alembic upgrade head` when starting the Docker API container. For local development:

```bash
cd backend
uv run alembic upgrade head

# After editing models in app/models/:
uv run alembic revision --autogenerate -m "describe change"
```

## Repository Layer

All SQLAlchemy queries live in `backend/app/repositories/` (`BaseRepository` + `UserRepository`, `ConversationRepository`, `MemoryRepository`, `EmotionEventRepository`). `MemoryService` (`backend/app/services/memory.py`) coordinates multi-table operations such as logging an `EmotionEvent`, user `Memory`, and AI `Memory` inside a single `session.commit()`.
