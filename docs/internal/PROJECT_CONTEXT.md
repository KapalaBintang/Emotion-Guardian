# Project Context

## What the project is
Emotion Guardian is a real-time, AI-driven application designed to detect and regulate anger. It captures audio input, transcribes the speech, heuristically determines the speaker's emotion and anger level, and uses an LLM to generate a strict, calm, and supportive response to de-escalate the user. 

## Why it exists
The project exists to provide a digital "guardian" that actively monitors user frustration—whether they are coding, gaming, or working—and intervenes before the user's emotional state worsens. 

## Target users
- Programmers facing frustrating bugs.
- Gamers experiencing "tilt" or rage.
- Anyone who wants to track and regulate their real-time emotional state to build better habits.

## Main features
1. **Microphone Audio Capture & VAD**: Detects human speech and ignores background silence.
2. **Speech-to-Text**: Converts audio to text using `faster-whisper`.
3. **Emotion Engine**: Analyzes volume, speaking speed, punctuation, and keyword usage to score anger from Level 1 to Level 5.
4. **Decision Engine**: Deterministically overrides the AI if the user reaches Level 5 anger, enforcing "punishments" (e.g., blocking interactions, issuing firm warnings).
5. **LLM Response Generation**: Uses OpenRouter to generate calm, non-judgmental guidance.
6. **Memory System**: Persists all interactions, emotional events, and conversations to a PostgreSQL database.

## Business Flow
1. User's audio is recorded.
2. The AI pipeline runs synchronously, analyzing the audio and generating a response.
3. The response is returned to the client.
4. The interaction is logged asynchronously to the database (User profile, Conversation thread, Emotion Event, User Message, AI Message).
5. (Future) The response is routed over MQTT to physical hardware (ESP32).

## Current progress
- **Week 1 (AI Backend)** is completely built.
- The pipeline successfully orchestrates Audio → STT → Emotion → Decision → LLM.
- **Sprint 11** was just completed, which integrated PostgreSQL via Alembic and connected the `MemoryService` directly to the `/interact` route.

## Completed modules
- Audio Recording (`AudioRecorder`)
- Voice Activity Detection (`VoiceActivityDetector`)
- STT (`WhisperService`)
- Emotion Analysis (`HeuristicEmotionEngine`)
- Rule-based Decision Engine (`DecisionEngine`)
- LLM Integration (`OpenRouterService`)
- PostgreSQL Integration (`MemoryService` & Repositories)

## Ongoing modules
- Refinement of unit tests (currently sitting at ~93% coverage).
- Preparing the system for the transition to hardware.

## Future vision
The future vision involves transitioning from a pure software backend to a fully integrated IoT system. 
- An **ESP32** microcontroller will act as the physical client, equipped with a microphone, speaker, WS2812 LEDs, and a servo. 
- The backend will communicate via **MQTT**, sending physical punishment triggers (e.g., the servo physically turning off a monitor or hitting a buzzer) and displaying visual warnings (LED colors) based on the user's anger level. 
- A **LangGraph** implementation will eventually replace the simple memory system to give the LLM deep contextual awareness of the user's emotional history and triggers.
