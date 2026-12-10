# API Reference

Interactive OpenAPI (Swagger UI) documentation is served automatically by FastAPI at `http://localhost:8000/docs` (and ReDoc at `http://localhost:8000/redoc`).

Base URL (local): `http://localhost:8000`

> **Authentication**: Endpoints do not currently enforce JWT or API-key authentication. Bind the stack to `localhost` or a trusted private network (see [SECURITY.md](../SECURITY.md)).

---

## `GET /health`

Health check endpoint that also reports whether offline demo/testing mock mode is active.

**Response (`200 OK`)**

```json
{
  "status": "ok",
  "mock_mode": true,
  "llm_provider": "mock",
  "audio_input_mode": "mock"
}
```

---

## `POST /api/v1/interact`

Captures speech from the backend host microphone via `EndpointDetector` + Silero VAD (or generates synthetic audio when `AUDIO_INPUT_MODE=mock`), runs transcription → heuristic emotion scoring → deterministic `DecisionEngine` → LLM (unless blocked at Level 5), persists the turn to PostgreSQL, and publishes a unified `DeviceActionCommand` over MQTT.

### Request Body (`application/json`)

```json
{
  "duration": 5,
  "user_id": "00000000-0000-0000-0000-000000000001",
  "transcript": "Optional mock utterance (only allowed when AUDIO_INPUT_MODE=mock)"
}
```

| Field | Type | Default | Constraints / Notes |
|---|---|---|---|
| `duration` | `integer` | `5` | `1 <= duration <= 30` (seconds) |
| `user_id` | `UUID` | `DEFAULT_USER_ID` | Auto-seeded on FastAPI startup; returns `404` if an unknown UUID is passed |
| `transcript` | `string \| null` | `null` | Max 500 chars. **Only permitted when `AUDIO_INPUT_MODE=mock`; rejected with `400 Bad Request` otherwise.** |

### Response (`200 OK`)

```json
{
  "status": "success",
  "data": {
    "speech_detected": true,
    "transcript": "This build keeps failing and I am annoyed!",
    "emotion": "anger",
    "anger_level": 3,
    "ai_response": "I hear the frustration. Let us check the first error line together.",
    "decision": {
      "warning_level": 1,
      "punishment_type": "none",
      "reward_type": "none",
      "system_action": "proceed_to_llm",
      "system_message": null,
      "reasoning": "Anger level 3 requires a mild warning."
    },
    "processing_time": 1.25
  }
}
```

When `anger_level == 5`, `decision.system_action` is `"block_llm"`, the LLM API is not called, and `ai_response` contains the deterministic `decision.system_message`.

### Error Responses

All domain errors return `{"detail": "<message>"}`:

| Status | Condition |
|---|---|
| `400 Bad Request` | `transcript` field supplied while `AUDIO_INPUT_MODE != "mock"` |
| `404 Not Found` | `user_id` does not exist in PostgreSQL `users` table |
| `422 Unprocessable Entity` | Pydantic validation failure (e.g., `duration` out of range or invalid UUID) |
| `500 Internal Server Error` | `AudioError`, `EmotionDetectionError`, `LLMError` / `LLMTransientError`, or unhandled server error |
| `503 Service Unavailable` | `LLMRateLimitError` (OpenRouter HTTP 429 / quota exceeded) |

---

## `GET /api/v1/dashboard/stats`

Aggregates the most recent 100 `emotion_events` into overall dashboard metrics.

**Response (`200 OK`)**

```json
{
  "total_interactions": 12,
  "calm_score": 75,
  "average_anger_level": 2.08,
  "level_counts": { "1": 6, "2": 3, "3": 2, "4": 1, "5": 0 },
  "recent_trend": [
    { "time": "14:20:05", "level": 1, "emotion": "neutral" }
  ]
}
```

- `calm_score`: Percentage (`0`–`100`) of interactions with `anger_level <= 2`.
- `recent_trend`: Up to 20 most recent events in chronological order.

---

## `GET /api/v1/dashboard/history?limit=30`

Returns paired user transcripts and AI responses joined to their corresponding `emotion_events` (matched by `conversation_id` within a 10-second timestamp window).

**Response (`200 OK`)**

```json
[
  {
    "id": "b1a7a5c0-...",
    "user_transcript": "This build keeps failing!",
    "ai_response": "Let us isolate the failing step first.",
    "emotion": "anger",
    "anger_level": 3,
    "timestamp": "2026-12-10T14:20:05.123456+00:00"
  }
]
```

---

## `GET /api/v1/dashboard/device`

Returns live MQTT broker connectivity and the latest recorded device anger level.

**Response (`200 OK`)**

```json
{
  "mqtt_connected": true,
  "broker_host": "mosquitto",
  "action_topic": "emotion_guardian/device/action",
  "last_device_level": 1
}
```
