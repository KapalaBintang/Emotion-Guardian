# Overall System Architecture

Emotion Guardian relies on a highly modular architecture where the AI Pipeline orchestrates the flow of data, but individual components remain fully decoupled.

```mermaid
graph TD
    User([User Voice]) --> API[FastAPI Route: /api/v1/interact]
    API --> AIService[AI Service Orchestrator]
    
    subgraph AI Pipeline
        AIService --> |1| VAD[Silero VAD]
        AIService --> |2| Whisper[Whisper STT]
        AIService --> |3| EmotionEngine[Heuristic Emotion Engine]
        AIService --> |4| DecisionEngine[Decision Engine]
        AIService --> |5| LLM[OpenRouter/LangChain]
    end

    DecisionEngine -.->|Level >= 5| BlockLLM[Short-Circuit LLM]
    BlockLLM -.-> AIService

    AIService --> API
    API --> |Async Background| DB[(PostgreSQL)]
    API --> |Response| Client([Client/Hardware])
```

## Frontend
*Not yet implemented.* The frontend will eventually act as a dashboard to visualize historical anger levels, calm scores, and conversation logs retrieved from PostgreSQL.

## Backend
Built with **FastAPI**. It follows a standard Layered Architecture:
- **Routes**: `app/api/routes/` - Handles HTTP logic only.
- **Services**: `app/services/` - Contains business logic (AI Orchestration, Memory).
- **Repositories**: `app/repositories/` - Data access layer, isolating SQLAlchemy logic.
- **Models**: `app/models/` - SQLAlchemy table definitions.
- **Schemas**: `app/schemas/` - Pydantic validation models.

## Database
Uses **PostgreSQL** configured with async drivers (`asyncpg`). Migrations are managed by **Alembic**.

```mermaid
erDiagram
    USER ||--o{ CONVERSATION : "has"
    CONVERSATION ||--o{ MEMORY : "contains messages"
    CONVERSATION ||--o{ EMOTION_EVENT : "logs emotions"
    
    USER {
        uuid id
        string username
        datetime created_at
    }
    CONVERSATION {
        uuid id
        uuid user_id
        boolean is_active
        datetime created_at
    }
    MEMORY {
        uuid id
        uuid conversation_id
        string role
        string content
        datetime created_at
    }
    EMOTION_EVENT {
        uuid id
        uuid conversation_id
        string emotion_label
        integer anger_level
        datetime created_at
    }
```

## Authentication
Currently unauthenticated. Users are tracked by providing a `username` string in the request payload. In the future, this will be expanded to JWT-based authentication for the dashboard.

## AI Pipeline
The AI Pipeline is managed by `app/services/ai.py` (`AIService`). 
1. **Audio**: Records for a specified duration and saves to a temporary WAV.
2. **VAD**: Checks if speech is present. If false, pipeline terminates early to save compute.
3. **Whisper**: Transcribes audio to text.
4. **Emotion Engine**: Calculates a heuristic score (1-5) based on volume, speed, punctuation, and explicit keywords.
5. **Decision Engine**: 
   - Levels 1-2: Normal interaction.
   - Levels 3-4: Appends a system warning to the LLM prompt.
   - Level 5: Triggers a `block_llm` system action. The LLM is skipped entirely, and a deterministic warning message is generated.
6. **LLM**: If not blocked, the LLM generates a response based on the transcript, emotion context, and decision rules.

## MQTT & ESP32 (Future)
The system is designed to seamlessly integrate with an IoT edge device. The backend will eventually publish states to an MQTT broker.

```mermaid
sequenceDiagram
    participant ESP32
    participant MQTT Broker
    participant FastAPI
    
    ESP32->>FastAPI: POST /api/v1/interact (Audio)
    FastAPI-->>ESP32: JSON Response (Response, Level)
    FastAPI->>MQTT Broker: Publish topic `device/led` (Color based on Level)
    MQTT Broker->>ESP32: Receive LED state
    ESP32->>ESP32: Change WS2812 Color
```

## Folder Structure
Refer to `AGENTS.md` for the exact file and folder structure.

## Deployment Flow
- Managed locally via `.venv` and `uv` package manager.
- Environment variables are sourced from `.env`.
- Database runs locally on standard port 5432.
- (Future) Will be containerized using Docker and `docker-compose` for easy production rollout.
