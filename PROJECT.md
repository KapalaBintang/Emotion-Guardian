# Emotion Guardian

## Overview

Emotion Guardian is an AI-powered IoT assistant that helps users regulate anger in real time.

The system listens to the user's voice, detects emotional state, determines whether the user is becoming angry, and responds using an LLM with a firm but supportive tone.

Future versions will integrate with IoT devices such as ESP32, speakers, LEDs, displays, and physical punishment/reward mechanisms.

This repository currently focuses only on **Week 1: AI Backend**.

---

# Goals

Build a production-quality backend that can:

1. Capture microphone audio.
2. Detect when someone is speaking.
3. Convert speech to text.
4. Detect anger level.
5. Generate an AI response.
6. Return structured JSON.
7. Expose everything through FastAPI.

This project should follow clean architecture and be easily extendable.

---

# Tech Stack

Language

- Python 3.12

Framework

- FastAPI

Speech Recognition

- Faster Whisper

Voice Activity Detection

- Silero VAD

LLM

- Google Gemini 2.5 Flash

Prompt Orchestration

- LangChain

Future

- LangGraph

Database

- SQLite (Week 1)

Testing

- Pytest

Dependency Management

- uv

---

# Folder Structure

app/

    api/
    audio/
    emotion/
    llm/
    prompts/
    schemas/
    services/
    models/
    utils/

main.py

tests/

requirements.txt

README.md

.env.example

---

# Features

## Feature 1

Speech Recording

Responsibilities

- Record microphone
- Save temporary audio
- Return WAV file

Class

AudioRecorder

Methods

record()

---

## Feature 2

Voice Activity Detection

Responsibilities

- Detect speech
- Ignore silence
- Return speech segments

Class

VoiceDetector

Methods

detect()

---

## Feature 3

Speech To Text

Responsibilities

- Convert audio into text
- Support multilingual speech
- Return transcript

Class

WhisperService

Methods

transcribe()

---

## Feature 4

Emotion Detection

Responsibilities

Analyze

- volume
- keywords
- punctuation
- speaking speed

Return

```json
{
  "emotion": "anger",
  "confidence": 0.91,
  "level": 4
}
```

Class

EmotionDetector

Methods

analyze()

---

## Feature 5

Gemini

Responsibilities

Generate calm but firm responses.

The LLM **must not decide punishments**.

The LLM only generates conversational responses.

Class

GeminiService

Methods

chat()

---

## Feature 6

AI Service

Responsibilities

Orchestrate

Recorder

↓

Whisper

↓

Emotion

↓

Gemini

Return

```json
{
  "transcript": "Why isn't this working?!",
  "emotion": "anger",
  "level": 4,
  "response": "I know you're frustrated. Let's pause for ten seconds before continuing."
}
```

Class

AIService

Methods

process()

---

# API

POST

/api/chat

Response

```json
{
  "transcript": "...",
  "emotion": "anger",
  "confidence": 0.88,
  "level": 4,
  "response": "..."
}
```

---

# Prompt Rules

The AI is NOT a therapist.

The AI is NOT a psychologist.

The AI is NOT judgmental.

The AI behaves like a strict but caring friend.

Response rules

- maximum 2 sentences
- concise
- calm
- never insult the user
- never encourage anger
- avoid long explanations

---

# Code Style

Use

- SOLID
- Dependency Injection
- Type Hint
- Async where appropriate
- Pydantic V2
- Clean Architecture

No business logic inside API routes.

Every service must have a single responsibility.

---

# Configuration

Use .env

Variables

GOOGLE_API_KEY

WHISPER_MODEL

LOG_LEVEL

---

# Logging

Use Python logging.

Log

- incoming request
- transcript
- emotion
- response time
- errors

Do not log API keys.

---

# Error Handling

Every service should raise custom exceptions.

Examples

AudioError

WhisperError

EmotionDetectionError

LLMError

---

# Testing

Unit Tests

Recorder

Whisper

Emotion

Gemini

Integration Test

Full pipeline

Recorder

↓

Whisper

↓

Emotion

↓

Gemini

---

# Week 1 Deliverables

At the end of Week 1 the backend should be able to:

User speaks

↓

Microphone records

↓

Speech detected

↓

Speech converted into text

↓

Emotion analyzed

↓

Gemini generates response

↓

FastAPI returns JSON

No frontend.

No database persistence.

No IoT.

Only AI backend.

---

# Future Roadmap

Week 2

- MQTT
- ESP32
- Speaker
- LED
- OLED
- Servo

Week 3

- PostgreSQL
- User history
- Dashboard
- Statistics

Week 4

- LangGraph
- Memory
- Habit learning
- Punishment engine
- Reward engine

---

# Important Engineering Rules

Never let the LLM decide punishments.

Punishments must always be handled by deterministic business logic.

The backend should remain modular so that future IoT devices can subscribe through MQTT without changing the AI pipeline.

The code should be production-ready, readable, maintainable, and suitable for deployment.
