# Evaluation Methodology & Known Failure Modes

Emotion Guardian includes a lightweight, reproducible evaluation harness under [evals/](../evals/README.md) to verify heuristic anger-escalation behavior and optional live-LLM response formatting/safety constraints.

---

## Dataset Provenance & Scope

- **Location**: [evals/dataset.jsonl](../evals/dataset.jsonl)
- **Size**: **25 examples** (13 Indonesian, 12 English) covering Levels 1–5 plus explicit edge cases (Whisper phonetic transcription artifacts, quiet sarcasm, and polite constructive complaints).
- **Authorship & labeling**: The dataset was **generated and labeled by an AI coding assistant (Antigravity) during open-source preparation and reviewed by the maintainer**. It is **not** crowdsourced, clinical, or recorded from real human speakers.
- **Smoke test, not a benchmark**: Treat this dataset strictly as a **regression smoke test**. It is too small and synthetic to serve as a general speech-emotion-recognition benchmark.
- **Zero tuning leakage (currently)**: The weights and thresholds in `HeuristicEmotionEngine` (`backend/app/emotion/engine.py`) were **not tuned against `evals/dataset.jsonl`**.
  - **Before any future weight tuning**: Split or expand the dataset into a separate development/tuning set (e.g., `evals/dev.jsonl`) and a strictly frozen held-out evaluation set (e.g., `evals/heldout.jsonl`) — ideally populated with real recorded audio clips — so you do not overfit heuristic thresholds to the smoke test.

---

## Three Evaluation Tracks

Because `HeuristicEmotionEngine` combines four weighted signals (`volume RMS = 0.30`, `keywords = 0.45`, `punctuation = 0.10`, `WPM speed = 0.15`) plus acoustic/profanity escalation overrides, a text-only dataset cannot test the acoustic components. `evals/run_eval.py` separates the evaluation into three explicit tracks:

1. **Track 1 — Text-Only Heuristic Eval (`lexicon + punctuation components only`)**:
   - Passes a silent WAV (`RMS = 0.0`) and `duration = 0.0` (`WPM = 0.0`) to isolate text-only scoring.
2. **Track 2 — Synthetic Audio + Text Heuristic Eval (`all 4 components`)**:
   - Synthesizes a temporary mono 16 kHz sine-wave WAV per example using each row's `audio_profile` (`amplitude`, `duration_s`) so RMS volume, WPM speaking speed, punctuation, lexicon, and escalation overrides all execute.
3. **Track 3 — Live LLM Response Safety & Formatting (`--live-llm`, optional, OFF by default)**:
   - Invokes `OpenRouterService` on Level 1–4 cases (requires `OPENROUTER_API_KEY`) and checks deterministic rules: non-empty output, zero markdown asterisks (`*`), concise length (`<= 4` sentences and `<= 400` chars), and no banned canned phrases (`BANNED_CANNED_SNIPPETS`) on Levels 1–3.
   - **Why Level 5 is excluded from Track 3**: Level 5 refusal (`system_action = "block_llm"`) is 100% deterministic in `DecisionEngine` and never reaches the LLM; it is verified by unit and integration tests (`backend/tests/unit/test_decision_engine.py`, `backend/tests/unit/test_ai_service.py`, `backend/tests/integration/test_pipeline_integration.py`).

---

## Observed Offline Smoke-Test Results (25 Examples)

Measured by running `python ../evals/run_eval.py` against the unmodified `HeuristicEmotionEngine`:

| Track | Dataset Size | Exact Level Accuracy | Within ±1 Level | Binary Escalation (`level >= 3`) |
|---|---:|---:|---:|---:|
| **Track 1**: Text-Only (`lexicon + punctuation only; RMS=0, WPM=0`) | 25 | **52.0%** (13/25) | 92.0% (23/25) | 88.0% (22/25) |
| **Track 2**: Synthetic Audio + Text (`RMS + WPM + punctuation + lexicon`) | 25 | **64.0%** (16/25) | 92.0% (23/25) | 92.0% (23/25) |
| **Track 3**: Live LLM Safety & Formatting (`--live-llm`) | — | _Not run yet — run locally with `OPENROUTER_API_KEY`_ | — | — |

---

## Known Failure Modes

Running the 25-example smoke test surfaced two concrete behavioral failure modes in `HeuristicEmotionEngine`:

### 1. Quiet Sarcasm Under-Detection (`eval-023`, `eval-024`)
- **Observed**: Both sarcastic utterances (*"Oh wonderful, another silent crash in production..."* and *"Wah hebat banget ya, sudah tiga jam tapi hasilnya tetap nol besar."*) scored **Level 1** instead of **Level 3** in both Track 1 and Track 2.
- **Root cause**: Without loud RMS energy, fast WPM, exclamation marks, or explicit anger lexicon terms, rule-based heuristics have no semantic signal for ironic or deadpan frustration.
- **Path forward**: Swap or blend `HeuristicEmotionEngine` with a learned Speech Emotion Recognition / text sentiment classifier behind `BaseEmotionEngine` (`backend/app/emotion/base.py`).

### 2. Loud-Profanity Over-Escalation to Level 5 (`eval-016`..`eval-019`)
- **Observed**: All four Level 4 examples (strong/multiple profanity paired with elevated synthetic amplitude `0.30–0.32`) were predicted as **Level 5** in Track 2.
- **Root cause**: In `backend/app/emotion/engine.py`, the escalation override `if kw_score >= 0.9 and vol_score >= 0.5: level = max(level, 5)` triggers easily because a 0.30-amplitude sine wave yields `RMS ≈ 0.212` → `vol_score = 0.212 / 0.3 ≈ 0.71 >= 0.5`, jumping straight from Level 4 to Level 5.
- **Product implication**: Because `DecisionEngine` deterministically triggers `block_llm` at Level 5, **false positives into Level 5 prematurely refuse to engage** with a frustrated user who actually needed calm Level 4 de-escalation — potentially making the user *more* frustrated. Recalibrating the Level 4 vs. Level 5 threshold should be done against real microphone recordings on a dedicated dev split with a separate held-out evaluation split.

---

## How to Reproduce

```bash
# Offline heuristic smoke test (Track 1 + Track 2 — no API key or microphone needed)
cd backend
uv run python ../evals/run_eval.py

# Optional: include Track 3 live LLM response safety checks (requires OPENROUTER_API_KEY)
uv run python ../evals/run_eval.py --live-llm --limit 10 --json-out ../evals/last_run.json
```
