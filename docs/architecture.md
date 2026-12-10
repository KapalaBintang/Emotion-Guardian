# System Architecture

Emotion Guardian separates **conversational generation** (handled by an LLM via OpenRouter) from **system actions and safety enforcement** (handled by deterministic Python rules in `DecisionEngine` and `MQTTService`).

---

## High-Level Component Architecture

```mermaid
flowchart LR
    Mic(["Host Microphone<br/>(or Mock Audio)"]) --> API["FastAPI<br/>POST /api/v1/interact"]
    API --> AI["AIService<br/>Pipeline Orchestrator"]

    subgraph Pipeline["Request / Response AI Pipeline"]
        AI --> ED["EndpointDetector<br/>VoiceStream + Silero VAD"]
        ED --> STT["WhisperService<br/>faster-whisper"]
        STT --> EE["HeuristicEmotionEngine<br/>(BaseEmotionEngine)"]
        EE --> DE["DecisionEngine<br/>Deterministic Rules"]
        DE -->|"Level 1–4"| LLM["OpenRouterService<br/>(LLMProvider)"]
        DE -->|"Level 5: block_llm"| Refusal["Deterministic Refusal<br/>(LLM Bypassed)"]
    end

    AI <-->|"Active conversation,<br/>20-turn history, logging"| DB[(PostgreSQL 16)]
    AI -->|"Unified DeviceActionCommand"| MQTT["MQTTService / aiomqtt"]
    MQTT <-->|"emotion_guardian/device/#"| Broker[(Eclipse Mosquitto)]
    Broker -->|"emotion_guardian/device/action"| ESP32["ESP32 ActionEngine<br/>TFT • LED • Servo • DFPlayer"]

    UI["Next.js 16 Dashboard"] -->|"Poll /health & /dashboard/*<br/>Trigger /interact"| API
```

---

## End-to-End Interaction Sequence

The sequence diagram below traces one complete request through the active runtime path (`POST /api/v1/interact` → `AIService.process_interaction()`).

```mermaid
sequenceDiagram
    actor User
    participant UI as Next.js Dashboard / Client
    participant API as FastAPI (/api/v1/interact)
    participant AI as AIService
    participant Audio as EndpointDetector + Whisper
    participant Emotion as HeuristicEmotionEngine
    participant Rules as DecisionEngine
    participant DB as PostgreSQL (MemoryService)
    participant LLM as OpenRouterService
    participant MQTT as MQTTService -> Mosquitto
    participant ESP as ESP32 ActionEngine

    User->>UI: Click "Speak" (or CLI voice loop)
    UI->>API: POST /api/v1/interact {duration, user_id}
    API->>AI: process_interaction(duration, user_id, memory_service)
    AI->>DB: get_user_by_id(user_id) & get_active_conversation(user_id)
    AI->>Audio: record() into unique tempfile WAV (Silero VAD endpoint)

    alt No speech detected OR empty transcript
        AI-->>AI: Delete temp WAV in finally block
        AI-->>API: PipelineResult(speech_detected=false / transcript="")
        API-->>UI: 200 OK (short-circuited; DB not written)
    else Speech transcribed
        Audio-->>AI: TranscriptionResult(text, language)
        AI->>Emotion: analyze(temp_wav, transcript, duration)
        Emotion-->>AI: EmotionResult(emotion, level 1..5, confidence)
        AI->>Rules: evaluate(anger_level)
        Rules-->>AI: DecisionResult(warning_level, system_action, system_message)

        opt anger_level >= 4
            AI->>MQTT: notify_high_anger(level)
            MQTT->>ESP: emotion_guardian/device/action (early warning)
        end

        alt Level 5: decision.system_action == "block_llm"
            Note over AI,LLM: LLM is completely bypassed — deterministic refusal
            AI->>DB: log_interaction(emotion_event, user memory, refusal memory)
            AI->>MQTT: publish_action(anger, level=5, refusal message)
            MQTT->>ESP: emotion_guardian/device/action (rapid_flash_red, danger, track 5)
        else Levels 1–4: decision.system_action == "proceed_to_llm"
            AI->>DB: get_conversation_history(conversation_id, limit=20)
            AI->>MQTT: notify_processing() (LED yellow, "Thinking...")
            MQTT->>ESP: emotion_guardian/device/action
            AI->>LLM: chat(transcript, emotion, level, decision, history)
            LLM-->>AI: LLMResponse(response, tokens, latency_ms)
            AI->>DB: log_interaction(emotion_event, user memory, ai memory)
            AI->>MQTT: publish_action(emotion, level, ai_response)
            MQTT->>ESP: emotion_guardian/device/action (TFT + LED + Servo + DFPlayer)
        end

        AI-->>AI: Guarantee delete of temp WAV in finally block
        AI-->>API: PipelineResult
        API-->>UI: 200 OK {status: "success", data: PipelineResult}
    end

    loop Every 3.5 seconds
        UI->>API: GET /health, /dashboard/stats, /dashboard/history, /dashboard/device
        API-->>UI: Live metrics, transcripts, MQTT status, mock_mode flag
    end
```

---

## Core Design Boundaries

1. **Layered FastAPI Backend (`backend/app/`)**:
   - **Routes (`app/api/routes/`)**: Validate HTTP inputs/outputs only; delegate work to injected services.
   - **Services (`app/services/`)**: `AIService` orchestrates the pipeline, `DecisionEngine` enforces deterministic rules, `MemoryService` manages conversation transactions, and `MQTTService` translates domain states into hardware commands.
   - **Repositories (`app/repositories/`)**: Encapsulate async SQLAlchemy 2.0 queries (`UserRepository`, `ConversationRepository`, `MemoryRepository`, `EmotionEventRepository`).
2. **Pluggable AI Interfaces**:
   - `BaseEmotionEngine` (`app/emotion/base.py`): Abstract base class currently implemented by `HeuristicEmotionEngine`. A learned Speech Emotion Recognition (SER) model can implement `analyze(audio_path, transcript, duration)` and swap in without modifying `AIService`.
   - `LLMProvider` (`app/llm/base.py`): Structural `Protocol` implemented by both `OpenRouterService` and offline `MockLLMService`.
3. **Fault Isolation**:
   - `MQTTService._safe_publish()` catches broker/publish exceptions so an offline Mosquitto broker or disconnected ESP32 never breaks HTTP requests.
   - Temporary audio files are allocated per-request via `tempfile.NamedTemporaryFile(prefix="emotion_guardian_", suffix=".wav")` and deleted inside a `finally` block regardless of success, short-circuit, or exception.
4. **Offline Mock Mode**:
   - When `AUDIO_INPUT_MODE=mock` or `LLM_PROVIDER=mock`, `app/api/dependencies.py` uses lazy imports to avoid loading `torch` or `faster-whisper`, logs a startup warning, exposes `"mock_mode": true` on `GET /health`, and displays a **MOCK MODE** badge in the dashboard navbar.

---

## Experimental Event-Driven Pipeline (Not Wired into `main.py`)

`backend/app/experimental/` contains a standalone prototype (`StreamPipeline`, `EventBus`, `StreamRecorder`, `ConversationStateManager`, and `simulate_stream.py`) designed for continuous background listening with user barge-in/interrupt cancellation (`MQTTService.notify_interrupt()`). It is verified by unit simulation tests (`tests/unit/test_experimental_stream_pipeline.py`) but is **not** wired into the production FastAPI server.
