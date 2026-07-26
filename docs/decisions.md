# Architecture Decision Records (ADRs)

This document tracks important technical decisions made during the development of Emotion Guardian.

---

## ADR 001: Migration from Gemini to OpenRouter

**Date**: July 2026
**Decision**: Replaced Google Gemini directly with OpenRouter (via `langchain-openai`).
**Reason**: To avoid vendor lock-in and allow for rapid swapping of state-of-the-art models (e.g., moving between Claude 3.5 Sonnet, GPT-4o, or Llama 3) without rewriting the LLM integration layer.
**Tradeoffs**: Adds an intermediate API layer, which may slightly increase latency compared to calling the native provider SDK directly.
**Alternatives**: Using the native `google-genai` SDK or `anthropic` SDK. Rejected due to lack of flexibility.

---

## ADR 002: Heuristic Emotion Engine over ML Classification

**Date**: July 2026
**Decision**: The `EmotionEngine` was implemented using rule-based heuristics (volume RMS, WPM, punctuation, keyword matching) instead of training or loading an ML audio-classification model.
**Reason**: 
1. Speed. Real-time interaction requires extremely low latency.
2. Determinism. Heuristics are easier to debug and tune than black-box neural networks.
**Tradeoffs**: Less nuanced emotion detection (e.g., struggles with sarcastic anger or quiet seething).
**Alternatives**: Librosa+SVM classifier, HuggingFace Wav2Vec. May be explored in Phase 3.

---

## ADR 003: Strict Decision Engine Decoupling

**Date**: July 2026
**Decision**: The LLM is explicitly forbidden from deciding "punishments" or evaluating system rules. A `DecisionEngine` intercepts the pipeline between the `EmotionEngine` and the `LLM`.
**Reason**: LLMs are non-deterministic and prone to jailbreaks or hallucinated leniency. A system that controls physical hardware (IoT) must rely on 100% deterministic, testable rules to prevent dangerous edge cases.
**Tradeoffs**: Requires maintaining two separate logic paths (LLM prompts vs Python `if/else` statements).

---

## ADR 004: PostgreSQL over SQLite

**Date**: July 2026 (Sprint 11)
**Decision**: Migrated the core database engine from SQLite to PostgreSQL using `asyncpg`.
**Reason**: To support concurrent AI processing and future heavy read/write operations from the upcoming IoT hardware polling without database locking issues (which SQLite is notorious for under concurrency).
**Tradeoffs**: Requires a separate running database service (e.g., Docker container), complicating local setup slightly compared to a flat `.db` file.
