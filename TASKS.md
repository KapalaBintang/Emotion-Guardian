# Emotion Guardian Development Tasks

## Phase 0 - Project Setup

Status: Pending

- [ ] Initialize Python project
- [ ] Setup virtual environment
- [ ] Setup uv package manager
- [ ] Create folder structure
- [ ] Create .env.example
- [ ] Setup FastAPI
- [ ] Setup logging

---

# Phase 1 - Audio System

## Audio Recorder

- [ ] Implement microphone recording
- [ ] Support WAV output
- [ ] Add configurable recording duration
- [ ] Add error handling

## Voice Activity Detection

- [ ] Install Silero VAD
- [ ] Detect speech segments
- [ ] Ignore silence
- [ ] Return speech confidence

Deliverable:

User can speak into microphone and system detects speech.

---

# Phase 2 - Speech Recognition

## Whisper Integration

- [ ] Install faster-whisper
- [ ] Create WhisperService
- [ ] Load whisper model
- [ ] Convert audio into text
- [ ] Handle transcription errors

Deliverable:

Audio:

```
I am angry
```

Output:

```
"I am angry"
```

---

# Phase 3 - Emotion Detection

## Basic Emotion Engine

- [ ] Create EmotionDetector class
- [ ] Analyze angry keywords
- [ ] Analyze punctuation
- [ ] Analyze speaking speed
- [ ] Analyze audio volume

Output:

```json
{
  "emotion": "anger",
  "confidence": 0.8,
  "level": 3
}
```

---

# Phase 4 - Gemini Integration

## LLM Service

- [ ] Setup Gemini API
- [ ] Create GeminiService
- [ ] Create system prompt
- [ ] Add response formatting
- [ ] Handle API errors

Rules:

- Maximum 2 sentences
- Calm tone
- Strict but caring
- No insults

---

# Phase 5 - AI Pipeline

## AI Service

- [ ] Create AIService
- [ ] Connect recorder
- [ ] Connect Whisper
- [ ] Connect Emotion Detector
- [ ] Connect Gemini
- [ ] Return final response

Pipeline:

```
Audio

↓

Text

↓

Emotion

↓

LLM

↓

Response

```

---

# Phase 6 - FastAPI

## API Endpoint

Create:

```
POST /api/analyze
```

Input:

Audio

Output:

```json
{
  "transcript": "",
  "emotion": "",
  "confidence": 0,
  "response": ""
}
```

Tasks:

- [ ] Create schemas
- [ ] Create router
- [ ] Add dependency injection
- [ ] Add error handling

---

# Phase 7 - Testing

## Unit Tests

- [ ] Test AudioRecorder
- [ ] Test WhisperService
- [ ] Test EmotionDetector
- [ ] Test GeminiService

## Integration Test

- [ ] Test complete pipeline

Expected:

Voice

↓

AI analysis

↓

Response

---

# Phase 8 - Documentation

- [ ] Update README
- [ ] Add installation guide
- [ ] Add architecture diagram
- [ ] Add API documentation

---

# Future Phase

## IoT Integration

- [ ] Setup MQTT
- [ ] Connect ESP32
- [ ] Control LED
- [ ] Control speaker
- [ ] Add OLED display

---

## Memory System

- [ ] Add PostgreSQL
- [ ] Store emotion history
- [ ] Add LangGraph
- [ ] Create user profile

---

## Punishment System

- [ ] Create punishment engine
- [ ] Add configurable rules
- [ ] Add reward system
- [ ] Add calm score

---

# Development Rules

Before implementing a feature:

1. Understand architecture.
2. Create service class.
3. Add tests.
4. Update documentation.

Never:

- Put business logic inside API routes.
- Let LLM control important actions.
- Hardcode API keys.
- Create unnecessary complexity.
