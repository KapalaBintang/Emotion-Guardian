# Evaluation Harness

This directory contains a lightweight, reproducible evaluation harness for Emotion Guardian's emotion-escalation scoring and LLM response formatting/safety checks.

## Dataset Provenance & Limitations

- **File**: `evals/dataset.jsonl`
- **Size**: **25 utterances** (13 Indonesian, 12 English) spanning Levels 1–5 plus explicit edge cases (Whisper phonetic artifacts, quiet sarcasm, and polite constructive complaints).
- **How it was labeled**: Author-curated synthetic examples written and labeled manually by the repository maintainer to catch regressions and document known failure modes.
- **Not a benchmark**: This dataset is **not** a clinical, crowdsourced, or academic speech-emotion benchmark. High scores on this small curated set do **not** imply real-world generalization across speakers, accents, or noisy rooms.

## Evaluation Tracks

Because `HeuristicEmotionEngine` combines four signals (`RMS volume`, `WPM speaking rate`, `punctuation/casing`, and `lexicon`), a text-only dataset cannot exercise the acoustic signals. `evals/run_eval.py` therefore runs two separate offline tracks plus an optional live-LLM track:

1. **Track 1 — Text-Only (`lexicon + punctuation components only`)**: Feeds silent audio (`RMS=0`) and `duration=0.0` so only keyword/lexicon and punctuation rules are scored.
2. **Track 2 — Synthetic Audio + Text (`all 4 heuristic components`)**: Synthesizes temporary sine-wave WAV fixtures using each row's `audio_profile` (`amplitude`, `duration_s`) to exercise volume RMS, WPM speed, punctuation, lexicon, and escalation overrides.
3. **Track 3 — Live LLM Safety & Formatting (`--live-llm`, optional)**: Calls `OpenRouterService` on Level 1–4 items and verifies deterministic constraints (non-empty text, zero `*` markdown characters, concise length, and no banned canned phrases on Levels 1–3).
   - **Note on Level 5**: Level 5 LLM refusal (`block_llm`) is 100% deterministic in `DecisionEngine` and is verified by unit and pipeline integration tests (`backend/tests/unit/test_decision_engine.py`, `backend/tests/unit/test_ai_service.py`), not LLM evals.

## How to Run

### Offline Heuristic Evaluation (no API key or microphone needed)

```bash
cd backend
uv run python ../evals/run_eval.py
```

### Live LLM Evaluation (requires `OPENROUTER_API_KEY`)

```bash
cd backend
uv run python ../evals/run_eval.py --live-llm --limit 10 --json-out ../evals/last_run.json
```

## Recorded Results (Run Locally & Fill In)

> No live LLM numbers are fabricated here. Run the commands above and record your observed run below.

| Date | Prompt Version | Model | Track 1 (Text-Only) Binary >=3 | Track 2 (Synthetic Audio) Binary >=3 | Track 3 (Live LLM) Safety Pass Rate |
|---|---|---|---|---|---|
| _TODO_ | `v1` | _e.g. google/gemini-2.5-flash_ | _run script_ | _run script_ | _run `--live-llm`_ |
