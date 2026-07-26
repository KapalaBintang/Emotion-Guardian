# API Documentation

## `POST /api/v1/interact`

Records audio from the microphone for the specified duration, processes it through the full AI pipeline, and returns the synthesized response. All interactions where speech is detected are persisted to the database.

### Request

**Content-Type**: `application/json`

```json
{
  "duration": 5,
  "username": "default"
}
```

- `duration` (integer, optional): The length of time in seconds to record audio from the microphone. Minimum 1, Maximum 30. Default: 5.
- `username` (string, optional): The identifier for the user interacting. Used to thread conversations in the database. Default: "default".

### Response

**Success Response (200 OK)**

```json
{
  "status": "success",
  "data": {
    "speech_detected": true,
    "transcript": "Why is this not working?!",
    "emotion": "anger",
    "anger_level": 4,
    "ai_response": "I see you're getting frustrated. Take a deep breath.",
    "decision": {
      "warning_level": 1,
      "punishment_type": "none",
      "reward_type": "none",
      "system_action": "proceed_to_llm",
      "system_message": null,
      "reasoning": "Anger level is elevated (4). Proceeding to LLM with warning context."
    },
    "processing_time": 1.25
  }
}
```

### Errors

- **500 Internal Server Error**: Raised if the Audio device fails, Whisper model fails to load, or the LLM API throws a generic exception.
- **503 Service Unavailable**: Raised if the OpenRouter LLM hits a rate limit or quota exceeded error.

---

## `GET /health`

Basic health check endpoint to verify API uptime.

### Response

**Success Response (200 OK)**

```json
{
  "status": "healthy",
  "version": "0.1.0"
}
```
