# Evaluation Harness

Lightweight, reproducible evaluation harness for Emotion Guardian's heuristic emotion-escalation scoring and optional live-LLM response formatting/safety checks. See [docs/evaluation.md](../docs/evaluation.md) for full methodology and failure-mode analysis.

## Dataset Provenance & Limitations

- **File**: `evals/dataset.jsonl`
- **Size**: **25 examples** (13 Indonesian, 12 English) spanning Levels 1–5 plus explicit edge cases (Whisper phonetic artifacts, quiet sarcasm, polite complaints).
- **Authorship & labeling**: Generated and labeled by an AI coding assistant (Antigravity) during open-source preparation and reviewed by the maintainer.
- **Smoke test, not a benchmark**: This small synthetic set is a **regression smoke test, not a benchmark**. It does not measure real-world generalization across speakers, accents, or room acoustics.
- **No tuning leakage**: `HeuristicEmotionEngine` weights were **not** tuned against this dataset. Before any future threshold tuning, create a separate tuning split (`evals/dev.jsonl`) and freeze a held-out split (`evals/heldout.jsonl`) — ideally with real recorded audio.

## Evaluation Tracks

1. **Track 1 — Text-Only (`lexicon + punctuation components only`)**: Silent WAV (`RMS = 0.0`) and `duration = 0.0` (`WPM = 0.0`).
2. **Track 2 — Synthetic Audio + Text (`RMS + WPM + punctuation + lexicon`)**: Generates temporary synthetic WAV fixtures from each example's `audio_profile` (`amplitude`, `duration_s`).
3. **Track 3 — Live LLM Safety & Formatting (`--live-llm`, optional)**: Runs `OpenRouterService` on Level 1–4 cases (requires `OPENROUTER_API_KEY`) and checks non-empty output, zero `*` markdown, concise length, and no banned canned phrases on Levels 1–3.
   - Level 5 refusal blocking (`block_llm`) is deterministic and verified by unit/integration tests, not LLM evals.

## Observed Offline Results (25-Example Smoke Test)

| Track | Exact Level Accuracy | Within ±1 Level | Binary Escalation (`level >= 3`) |
|---|---:|---:|---:|
| **Track 1** (Text-Only — lexicon + punctuation only) | **52.0%** (13/25) | 92.0% (23/25) | 88.0% (22/25) |
| **Track 2** (Synthetic Audio + Text — all 4 signals) | **64.0%** (16/25) | 92.0% (23/25) | 92.0% (23/25) |

### Known Failure Modes Observed
- **Quiet sarcasm under-detection** (`eval-023`, `eval-024`): Predicted Level 1 instead of Level 3 (no acoustic or lexical anger cues).
- **Loud-profanity over-escalation to Level 5** (`eval-016`..`eval-019`): Predicted Level 5 instead of Level 4. **Product implication**: Level 5 deterministically triggers `block_llm`, refusing to respond when the user actually needed Level 4 de-escalation.

## How to Run

```bash
# Offline smoke test (no API key or microphone needed)
cd backend
uv run python ../evals/run_eval.py

# Live LLM safety/formatting check (requires OPENROUTER_API_KEY)
uv run python ../evals/run_eval.py --live-llm --limit 10 --json-out ../evals/last_run.json
```

## Live LLM Results (Run Locally & Fill In)

> Live LLM metrics are intentionally left blank until you run `--live-llm` with your own OpenRouter key.

| Date | Prompt Version | Model | Cases Run | Safety & Formatting Pass Rate |
|---|---|---|---:|---:|
| _pending_ | `v1` | _e.g. google/gemini-2.5-flash_ | — | — |
