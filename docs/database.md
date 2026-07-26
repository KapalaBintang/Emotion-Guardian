# Database Architecture

The backend utilizes **PostgreSQL** for reliable storage, accessed asynchronously via the `asyncpg` driver and `SQLAlchemy 2.0`. Migrations are managed by **Alembic**.

## Entity Relationship Model

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : "starts"
    CONVERSATIONS ||--o{ MEMORIES : "has"
    CONVERSATIONS ||--o{ EMOTION_EVENTS : "logs"
    
    USERS {
        UUID id PK
        VARCHAR username
        DATETIME created_at
    }
    
    CONVERSATIONS {
        UUID id PK
        UUID user_id FK
        BOOLEAN is_active
        DATETIME created_at
        DATETIME updated_at
    }
    
    MEMORIES {
        UUID id PK
        UUID conversation_id FK
        VARCHAR role "e.g., 'user', 'ai'"
        TEXT content
        DATETIME created_at
    }
    
    EMOTION_EVENTS {
        UUID id PK
        UUID conversation_id FK
        VARCHAR emotion_label
        INTEGER anger_level
        DATETIME created_at
    }
```

## Tables Details

### `users`
Tracks unique users of the system. Currently, users are identified purely by their provided `username`.
- `id` (UUID, Primary Key)
- `username` (String, Unique, Indexed)
- `created_at` (DateTime)

### `conversations`
Represents a continuous interaction thread. A user can only have one `is_active=True` conversation at a time.
- `id` (UUID, Primary Key)
- `user_id` (UUID, Foreign Key -> `users.id`)
- `is_active` (Boolean, Default: True)
- `created_at` (DateTime)
- `updated_at` (DateTime)

### `memories`
Stores the actual back-and-forth transcript between the user and the AI.
- `id` (UUID, Primary Key)
- `conversation_id` (UUID, Foreign Key -> `conversations.id`)
- `role` (String, e.g., "user" or "ai")
- `content` (Text, the transcribed text or generated response)
- `created_at` (DateTime)

### `emotion_events`
Chronological log of detected emotion scores, primarily used for tracking anger escalation over time.
- `id` (UUID, Primary Key)
- `conversation_id` (UUID, Foreign Key -> `conversations.id`)
- `emotion_label` (String, e.g., "anger", "neutral")
- `anger_level` (Integer, 1-5)
- `created_at` (DateTime)

## Migrations (Alembic)

To create a new migration after updating a SQLAlchemy model in `app/models/`:

```bash
alembic revision --autogenerate -m "description_of_change"
```

To apply migrations to the database:

```bash
alembic upgrade head
```

## Repository Pattern

Data access is strictly contained within the `app/repositories/` directory. All repositories inherit from a `BaseRepository` that provides standard generic async CRUD operations (`get_by_id`, `create`, `update`, `delete`). Business logic (e.g., finding the active conversation or creating a user if they don't exist) sits one layer above in `MemoryService`.
