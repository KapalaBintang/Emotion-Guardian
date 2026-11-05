# Overall System Architecture

Emotion Guardian relies on a highly modular architecture where the AI Pipeline orchestrates the flow of data, but individual components remain fully decoupled.

```mermaid
graph TD
    User([User Voice]) --> API[FastAPI Route: /api/v1/interact]
    API --> AIService[AI Service Orchestrator]
    
    subgraph AI Pipeline
        AIService --> |1. Stream| Stream[VoiceStream]
        Stream --> |2. Chunks| Endpoint[EndpointDetector]
        Endpoint --> |3. VAD| VAD[Silero VAD]
        Endpoint --> |4. WAV| Whisper[Whisper STT]
        Whisper --> |5. Transcript| EmotionEngine[Heuristic Emotion Engine]
        EmotionEngine --> |6. Level| DecisionEngine[Decision Engine]
        DecisionEngine --> |7. Prompt| LLM[OpenRouter/LangChain]
    end

    DecisionEngine -.->|Level >= 5| BlockLLM[Short-Circuit LLM]
    BlockLLM -.-> AIService

    LLM --> MQTTService[MQTT Service]
    MQTTService --> MQTTClient[MQTT Client]
    MQTTClient <-->|Publish / Subscribe| Broker[(MQTT Broker)]
    Broker <-->|guardian/#| ESP32([ESP32 Device])

    AIService --> DB[(PostgreSQL)]
    AIService --> |Response| API
    API --> Client([HTTP Client])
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
1. **Audio & VAD (Streaming Endpoint Detection)**: 
   - Audio is streamed continuously in small chunks via `VoiceStream`.
   - `VoiceActivityDetector` (Silero) checks chunks for speech probabilities.
   - `EndpointDetector` uses a deterministic `RecordingStateMachine` to buffer audio until the user finishes speaking (silence timeout).
2. **Whisper**: Transcribes the buffered audio to text.
3. **Emotion Engine**: Calculates a heuristic score (1-5) based on volume, speed, punctuation, and explicit keywords.
4. **Decision Engine**: 
   - Levels 1-2: Normal interaction.
   - Levels 3-4: Appends a system warning to the LLM prompt.
   - Level 5: Triggers a `block_llm` system action. The LLM is skipped entirely, and a deterministic warning message is generated.
5. **LLM**: If not blocked, the LLM generates a response based on the transcript, emotion context, and decision rules.

## MQTT & ESP32 Integration (Sprint 14+)

The MQTT communication layer is fully implemented and debugged, enabling bidirectional communication with IoT hardware (ESP32).

### Architecture

```
app/
├── mqtt/
│   ├── __init__.py
│   ├── client.py        # Singleton MQTTClient (auto-reconnect, subscribes emotion_guardian/device/#)
│   ├── exceptions.py    # MQTTError, MQTTPublishError, …
│   ├── models.py        # Pydantic command & event models
│   ├── publisher.py     # Publisher abstraction (publish_action, publish_system)
│   ├── subscriber.py    # Async subscriber loop with message routing
│   └── topics.py        # MQTTTopic enum (centralised topic registry)
services/
│   └── mqtt_service.py  # MQTTService facade — the ONLY entry point for AI code
```

### Unified Command Flow

All hardware is driven by a **single unified `DeviceActionCommand`** payload published to one topic. The ESP32 `ActionEngine` reads `emotion`, `anger_level`, `message`, and the `hardware` block and dispatches to each driver.

```json
{
  "emotion": "anger",
  "anger_level": 4,
  "message": "Take a breath.",
  "hardware": {
    "led": "blink_red",
    "servo": "warning",
    "speaker": 3,
    "oled": true
  }
}
```

### Topic Hierarchy

| Topic | Direction | Purpose |
|---|---|---|
| `emotion_guardian/device/action` | Backend → ESP32 | Unified hardware command (LED + servo + speaker + OLED) |
| `emotion_guardian/device/system` | Backend → ESP32 | System commands (reboot, ping, deep_sleep) |
| `emotion_guardian/device/config` | Backend → ESP32 | Runtime config updates |
| `emotion_guardian/device/status` | ESP32 → Backend | Device online/offline (JSON) |
| `emotion_guardian/device/heartbeat` | ESP32 → Backend | Periodic keepalive (device_id, uptime_ms, free_heap) |
| `emotion_guardian/device/event` | ESP32 → Backend | Action ACK / hardware errors |
| `emotion_guardian/device/log` | ESP32 → Backend | ESP32 log messages |

### Publish Flow

```mermaid
sequenceDiagram
    participant AI as AIService
    participant MQTT as MQTTService
    participant Pub as Publisher
    participant Broker as MQTT Broker
    participant ESP as ESP32

    AI->>MQTT: notify_processing()
    MQTT->>Pub: publish_action(DeviceActionCommand(emotion="neutral", led="yellow"))
    Pub->>Broker: emotion_guardian/device/action
    Broker->>ESP: ActionEngine.execute() → LED yellow, OLED "Thinking..."

    AI->>MQTT: publish_action(emotion, anger_level, message)
    MQTT->>Pub: publish_action(DeviceActionCommand(...))
    Pub->>Broker: emotion_guardian/device/action
    Broker->>ESP: ActionEngine.execute() → LED + servo + speaker + OLED
```

### Subscribe Flow

```mermaid
sequenceDiagram
    participant ESP as ESP32
    participant Broker as MQTT Broker
    participant Sub as Subscriber
    participant Log as Logger

    ESP->>Broker: emotion_guardian/device/heartbeat {"device_id":"guardian-001","uptime_ms":12000,...}
    Broker->>Sub: deliver message
    Sub->>Log: [DEBUG] Heartbeat from guardian-001 | uptime=12000ms | heap=200000B

    ESP->>Broker: emotion_guardian/device/event {"component":"servo","error_code":42,"message":"Motor stall"}
    Broker->>Sub: deliver message
    Sub->>Log: [ERROR] Hardware error on servo: [42] Motor stall
```

### High-Anger Physical Response

When `anger_level >= 4`, `AIService` calls `mqtt.notify_high_anger()` **before** the LLM generates a response, giving the device time to signal the user:
- LED: `blink_red` (level 4) or `rapid_flash_red` (level 5)
- Servo: `warning` shake (level 3–4) or `danger` continuous shake (level 5)

### Adding Future Hardware

To add a new hardware component without modifying `AIService`:
1. Add a new `FooCommand` Pydantic model to `app/mqtt/models.py`.
2. Add a topic constant to `MQTTTopic` in `app/mqtt/topics.py`.
3. Add `publish_foo(command: FooCommand)` to `app/mqtt/publisher.py`.
4. Add a semantic method to `app/services/mqtt_service.py`.
5. `AIService` calls only the semantic method — zero changes required to the AI pipeline.

## Folder Structure
Refer to `AGENTS.md` for the exact file and folder structure.

## Deployment Flow
- Managed locally via `.venv` and `uv` package manager.
- Environment variables are sourced from `.env`.
- Database runs locally on standard port 5432.
- MQTT broker can be configured via `MQTT_HOST`, `MQTT_PORT` etc. in `.env` (defaults to `localhost:1883`).
- (Future) Will be containerized using Docker and `docker-compose` for easy production rollout.
