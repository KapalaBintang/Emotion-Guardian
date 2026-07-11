# Emotion Guardian Architecture

## 1. System Overview

Emotion Guardian is an AI-powered emotion regulation system.

The system captures user voice, analyzes emotional state, generates an appropriate AI response, and later communicates with IoT devices.

The architecture follows a modular approach where each component has a single responsibility.

---

# 2. High-Level Architecture

```
                 USER

                  |
                  |
             Microphone
                  |
                  v

        +----------------+
        | Audio Pipeline |
        +----------------+

                  |
                  v

        +----------------+
        | Speech To Text |
        |   Whisper      |
        +----------------+

                  |
                  v

        +----------------+
        | Emotion Engine |
        +----------------+

                  |
                  v

        +----------------+
        | Decision Layer |
        +----------------+

             /          \

            /            \

           v              v

       Gemini LLM      Punishment
       Response        Engine
                         |
                         |
                         v

                     IoT Layer
                  (Future MQTT)

```

---

# 3. Core Design Principles

## Separation of Responsibility

Each component should have one responsibility.

Example:

Bad:

```
API Route
 |
 |- Record audio
 |- Call Whisper
 |- Detect emotion
 |- Call Gemini
```

Good:

```
API Route

    |
    v

AIService

    |
    +---- AudioService

    |
    +---- WhisperService

    |
    +---- EmotionService

    |
    +---- LLMService
```

---

# 4. Backend Components

## 4.1 API Layer

Location:

```
app/api/
```

Responsibilities:

- Receive HTTP request
- Validate input
- Return response

Should NOT:

- contain AI logic
- process audio
- call models directly

---

## 4.2 Audio Layer

Location:

```
app/audio/
```

Responsibilities:

- microphone handling
- audio preprocessing
- voice activity detection

Components:

### AudioRecorder

Input:

microphone

Output:

WAV audio

---

### VoiceActivityDetector

Input:

audio stream

Output:

```json
{
  "speech_detected": true,
  "duration": 5.2
}
```

---

# 4.3 Speech Recognition Layer

Location:

```
app/audio/whisper.py
```

Responsibilities:

Convert:

Audio

↓

Text

Example:

Input:

```
audio.wav
```

Output:

```
Why is this code still broken?
```

---

# 4.4 Emotion Engine

Location:

```
app/emotion/
```

Responsibilities:

Analyze emotional state.

Inputs:

Text:

```
I hate this bug!
```

Audio metadata:

```
volume: 85db

speed: fast
```

Output:

```json
{
  "emotion": "anger",
  "confidence": 0.87,
  "level": 4
}
```

Important:

Emotion Engine decides emotion.

LLM does NOT decide emotion.

---

# 4.5 Decision Layer

Location:

```
app/services/
```

Responsibilities:

Combine:

- emotion score
- user history
- rules

Example:

```
anger_level = 3

=> Warning response


anger_level = 5

=> Trigger punishment
```

This layer contains business rules.

---

# 4.6 LLM Layer

Location:

```
app/llm/
```

Responsibilities:

Generate human-like responses.

Example:

Input:

```
User:
I am extremely angry.

Emotion:
Level 4
```

Output:

```
You are getting overwhelmed.
Take a short pause before continuing.
```

The LLM:

CAN:

- talk
- explain
- encourage

The LLM:

CANNOT:

- decide punishment
- access payment
- control hardware

---

# 4.7 Future IoT Layer

Future architecture:

```
Backend

   |
   |
 MQTT Broker

   |
   |

ESP32

   |
   +---- LED

   |
   +---- Speaker

   |
   +---- Display

```

---

# 5. Data Flow

Example:

```
User speaks

↓

Audio Recorder

↓

Whisper

↓

Transcript

↓

Emotion Detector

↓

Anger Score

↓

Decision Engine

↓

Gemini

↓

Response

↓

Save Event

```

---

# 6. Database Future Design

Table:

emotion_events

```
id

timestamp

transcript

emotion

confidence

anger_level

response

punishment

```

---

# 7. Security

Rules:

- Never expose API keys
- Never store raw audio permanently
- Validate all user input
- Rate limit API

---

# 8. Future Expansion

## IoT

MQTT integration

## Memory

LangGraph

## Personalization

User behavior analysis

## Gamification

Calm score system
