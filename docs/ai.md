# AI Pipeline Documentation

Emotion Guardian relies on a multi-stage AI pipeline, coordinated by the `AIService`. It uses a combination of ML models and heuristic rules to achieve real-time, deterministic emotion regulation.

## 1. Audio Processing & VAD

- **Module**: `app/audio/`
- **VAD Model**: Silero VAD (Voice Activity Detection).
- **Purpose**: Instead of constantly streaming audio to expensive STT models, the VAD layer analyzes streaming audio chunks (typically 32ms) to determine if human speech is present.
- **Pipeline**:
  - `VoiceStream`: Continuously captures raw audio from the microphone.
  - `AudioBuffer`: Efficiently stores audio chunks in a ring buffer using `deque`.
  - `RecordingStateMachine`: Manages state transitions (IDLE, WAITING, RECORDING, SILENCE_DETECTED, ENDPOINT) to gracefully stop recording when a user finishes speaking.
  - `EndpointDetector`: Orchestrates the stream and state machine to trigger Whisper transcription within <200ms of user silence.

## 2. Speech-to-Text (STT)

- **Module**: `app/audio/whisper.py`
- **Model**: `faster-whisper`
- **Purpose**: Converts the speech segments identified by VAD into text. It is optimized for CPU inference using CTranslate2 under the hood.

## 3. Emotion Engine

- **Module**: `app/emotion/engine.py`
- **Model**: `HeuristicEmotionEngine`
- **Purpose**: Analyzes the transcript and audio properties to calculate an "Anger Level" from 1 (Calm) to 5 (Furious).
- **Heuristics Used**:
  - **Volume**: Higher RMS amplitude scales the score.
  - **Speed**: Words-Per-Minute (WPM). Speaking faster than normal conversational speed increases the score.
  - **Punctuation & Casing**: High usage of exclamation points or ALL-CAPS words in the transcript.
  - **Keywords**: Pre-defined angry lexicon (e.g., "hate", "stupid", "mad").

## 4. Decision Engine

- **Module**: `app/services/decision.py`
- **Purpose**: The most critical rule of the system: **The LLM must never decide punishments.** The Decision Engine reads the anger level from the Emotion Engine and outputs deterministic `DecisionResult` objects.
- **Rules**:
  - `Level <= 2`: Proceed normally.
  - `Level == 3 or 4`: Proceed to LLM, but attach a hidden system warning informing the LLM the user is getting agitated.
  - `Level >= 5`: Block the LLM entirely (`system_action = "block_llm"`). The system bypasses the OpenRouter API and issues a hardcoded, unarguable punishment message (e.g., "Your anger level is too high. Shutting down system for 5 minutes.").

## 5. LLM Generation (OpenRouter)

- **Module**: `app/llm/openrouter.py`
- **Framework**: LangChain (`langchain-openai`)
- **Purpose**: To provide natural, conversational feedback to the user.
- **Tone Rules**: 
  - Maximum 2 sentences.
  - Firm but caring.
  - Not a therapist, not a psychologist.
  - Never insulting.
- **Memory**: Currently, it operates mostly stateless per-request but receives the Emotion context via standard prompt injection. Future architecture involves LangGraph to maintain deep conversational state.
