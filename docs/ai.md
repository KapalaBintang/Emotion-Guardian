# AI Pipeline Documentation

The active request/response AI pipeline is orchestrated by `AIService` (`backend/app/services/ai.py`) and combines local audio processing, a deterministic heuristic emotion engine, a deterministic rule engine, and an OpenRouter LLM provider.

---

## 1. Audio Capture & Streaming Endpoint Detection

- **Modules**: `backend/app/audio/` (`stream.py`, `buffer.py`, `vad.py`, `state.py`, `endpoint.py`)
- **VAD**: Silero VAD loaded via `torch.hub.load("snakers4/silero-vad", "silero_vad")` (audio I/O via `soundfile` instead of `torchaudio.load`).
- **Flow**:
  - `VoiceStream` captures 512-sample mono 16 kHz frames from the backend host microphone via `sounddevice`.
  - `RecordingStateMachine` transitions across `IDLE → WAITING_FOR_SPEECH → RECORDING ↔ SILENCE_DETECTED → ENDPOINT_REACHED → COMPLETED`.
  - `EndpointDetector` writes the buffered utterance to a unique temporary WAV file created via `tempfile.NamedTemporaryFile(prefix="emotion_guardian_", suffix=".wav")`. `AIService` deletes this file in a `finally` block on every exit path.
- **Offline Mock Mode (`AUDIO_INPUT_MODE=mock`)**: Uses `backend/app/audio/mock.py` (`MockEndpointDetector`, `MockVoiceActivityDetector`, `MockWhisperService`) without importing `torch` or `faster-whisper`.

---

## 2. Speech-to-Text (STT)

- **Module**: `backend/app/audio/whisper.py` (`WhisperService`)
- **Engine**: `faster-whisper` (CTranslate2), lazy-loaded on first transcription request.
- **Configurable settings**: `WHISPER_MODEL`, `WHISPER_DEVICE`, `WHISPER_COMPUTE_TYPE`, `WHISPER_LANGUAGE` (`None` for auto-detect, or ISO code such as `id` / `en`), `WHISPER_CPU_THREADS`, `WHISPER_NUM_WORKERS`.

---

## 3. Emotion Engine (Heuristic, Pluggable Interface)

- **Interface**: `BaseEmotionEngine` (`backend/app/emotion/base.py`)
- **Active implementation**: `HeuristicEmotionEngine` (`backend/app/emotion/engine.py`) — rule-based, **not** an ML model.
- **Signals & Weights**:
  - **Keywords & Profanity (`0.45`)**: Indonesian + English mild frustration words (`+0.20`), profanity (`+0.50`), strong profanity (`+0.70`), angry phrases (`+0.30`), repeated-character normalization (`anjirrr → anjir`), and regex normalization for common Indonesian Whisper phonetic artifacts (e.g. `bang saat → bangsat`).
  - **Volume RMS (`0.30`)**: Normalized against RMS `0.3` cap.
  - **Speaking Speed / WPM (`0.15`)**: Scaled above 150 WPM baseline.
  - **Punctuation & Casing (`0.10`)**: Exclamation marks and ALL-CAPS words.
- **Graduated Base Thresholds**: `< 0.12` → Level 1, `< 0.32` → Level 2, `< 0.55` → Level 3, `< 0.78` → Level 4, `>= 0.78` → Level 5, plus acoustic/profanity escalation overrides.
- **Known failure modes & evaluation**: See [docs/evaluation.md](evaluation.md).

---

## 4. Deterministic Decision Engine

- **Module**: `backend/app/services/decision.py` (`DecisionEngine`)
- **Principle**: The LLM never decides system actions or hardware punishments.
- **Rules**:
  - `None` or `Level <= 2`: `warning_level=0`, `system_action="proceed_to_llm"` (`Level 1` sets `reward_type="positive_reinforcement"`).
  - `Level == 3`: `warning_level=1`, `system_action="proceed_to_llm"`.
  - `Level == 4`: `warning_level=2`, `punishment_type="warning_message"`, `system_action="proceed_to_llm"` (also triggers early MQTT `notify_high_anger(4)` before calling the LLM).
  - `Level >= 5`: `warning_level=3`, `punishment_type="refusal"`, `system_action="block_llm"` — **bypasses the LLM entirely** and returns a fixed refusal message.

---

## 5. LLM Response Generation & Versioned Prompts

- **Protocol**: `LLMProvider` (`backend/app/llm/base.py`)
- **Implementations**: `OpenRouterService` (`backend/app/llm/openrouter.py`) and offline `MockLLMService` (`backend/app/llm/mock.py`).
- **Context Windowing**: `ConversationContextBuilder` (`backend/app/llm/context.py`) loads up to 20 recent `Memory` rows from PostgreSQL, filters out stale/duplicate canned phrases (`BANNED_CANNED_SNIPPETS`), and formats the current turn using versioned templates in `backend/app/prompts/<PROMPT_VERSION>/` (`system_prompt.txt`, `user_context.txt`).
- **Resilience & Observability**: Uses `httpx.AsyncClient` with `LLM_TIMEOUT_S` / `LLM_CONNECT_TIMEOUT_S`, retries `LLMTransientError` up to 3 times via `tenacity` exponential backoff, fails fast on 429 (`LLMRateLimitError`) and 4xx (`LLMError`), strips `*` markdown characters, and logs per-request latency, tokens, and optional USD cost when `LLM_PRICE_PER_1K_INPUT`/`LLM_PRICE_PER_1K_OUTPUT` are configured.
