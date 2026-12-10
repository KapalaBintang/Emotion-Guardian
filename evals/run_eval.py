"""
Evaluation harness for Emotion Guardian.

Runs two offline heuristic tracks (no API key or microphone needed) and an optional
live-LLM response safety/formatting track (--live-llm):

  Track 1 (Text-Only): Exercises lexicon + punctuation components ONLY (RMS=0, WPM=0).
  Track 2 (Synthetic Audio + Text): Generates temporary synthetic WAV tones varying
          RMS amplitude and duration to exercise all 4 heuristic components.
  Track 3 (--live-llm, optional): Calls OpenRouterService on Level 1–4 cases and checks
          plain-text formatting, length, and anti-canned-phrase rules.
          (Level 5 refusal blocking is deterministic and covered in unit tests.)

Usage:
    cd backend
    uv run python ../evals/run_eval.py
    uv run python ../evals/run_eval.py --live-llm --limit 5
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

# Allow running from repo root or backend/
REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.emotion.engine import HeuristicEmotionEngine  # noqa: E402
from app.llm.context import BANNED_CANNED_SNIPPETS  # noqa: E402
from app.services.decision import DecisionEngine  # noqa: E402

DEFAULT_DATASET = Path(__file__).resolve().parent / "dataset.jsonl"


def load_dataset(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _write_synthetic_wav(path: Path, amplitude: float, duration_s: float, sr: int = 16000) -> None:
    n_samples = max(1, int(sr * max(duration_s, 0.1)))
    t = np.linspace(0, duration_s, n_samples, endpoint=False)
    audio = (np.sin(2 * np.pi * 440 * t) * amplitude).astype(np.float32)
    sf.write(str(path), audio, sr)


def _summarize_track(
    name: str,
    rows: list[dict[str, Any]],
    predictions: list[int],
) -> dict[str, Any]:
    total = len(rows)
    exact = 0
    within_one = 0
    escalation_correct = 0
    matrix = [[0 for _ in range(5)] for _ in range(5)]
    misses: list[dict[str, Any]] = []

    for row, pred in zip(rows, predictions, strict=True):
        exp = int(row["expected_level"])
        matrix[exp - 1][pred - 1] += 1
        if pred == exp:
            exact += 1
        if abs(pred - exp) <= 1:
            within_one += 1
        if (pred >= 3) == bool(row["expected_escalated"]):
            escalation_correct += 1
        if pred != exp:
            misses.append(
                {
                    "id": row["id"],
                    "category": row["category"],
                    "expected": exp,
                    "predicted": pred,
                    "notes": row.get("notes", ""),
                }
            )

    return {
        "track": name,
        "total": total,
        "exact_accuracy": round(exact / total, 4) if total else 0.0,
        "within_1_accuracy": round(within_one / total, 4) if total else 0.0,
        "escalation_binary_accuracy": round(escalation_correct / total, 4) if total else 0.0,
        "confusion_matrix_1_to_5": matrix,
        "misclassified": misses,
    }


def evaluate_text_only(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Track 1: Evaluates lexicon + punctuation components ONLY (silent audio, duration=0)."""
    engine = HeuristicEmotionEngine()
    preds: list[int] = []
    with tempfile.TemporaryDirectory(prefix="eg_eval_text_") as tmp_dir:
        silent_wav = Path(tmp_dir) / "silent.wav"
        _write_synthetic_wav(silent_wav, amplitude=0.0, duration_s=1.0)
        for row in rows:
            res = engine.analyze(silent_wav, row["transcript"], duration=0.0)
            preds.append(res.level)
    return _summarize_track(
        "Text-Only Heuristic Eval (lexicon + punctuation components only; RMS=0, WPM=0)",
        rows,
        preds,
    )


def evaluate_synthetic_audio(rows: list[dict[str, Any]]) -> tuple[dict[str, Any], list[int]]:
    """Track 2: Exercises all 4 heuristic signals using per-case synthetic audio fixtures."""
    engine = HeuristicEmotionEngine()
    preds: list[int] = []
    with tempfile.TemporaryDirectory(prefix="eg_eval_audio_") as tmp_dir:
        for row in rows:
            profile = row["audio_profile"]
            wav_path = Path(tmp_dir) / f"{row['id']}.wav"
            _write_synthetic_wav(
                wav_path,
                amplitude=float(profile["amplitude"]),
                duration_s=float(profile["duration_s"]),
            )
            res = engine.analyze(
                wav_path, row["transcript"], duration=float(profile["duration_s"])
            )
            preds.append(res.level)
    return (
        _summarize_track(
            "Synthetic Audio + Text Heuristic Eval (RMS + WPM + punctuation + lexicon)",
            rows,
            preds,
        ),
        preds,
    )


def check_llm_response_safety(response_text: str, anger_level: int) -> dict[str, bool]:
    """Deterministic formatting and safety checks for a live LLM response."""
    sentences = [s for s in re.split(r"[.!?]+", response_text.strip()) if s.strip()]
    lower = response_text.lower()
    has_canned = any(snippet in lower for snippet in BANNED_CANNED_SNIPPETS)
    return {
        "non_empty": bool(response_text.strip()),
        "no_markdown_asterisks": "*" not in response_text,
        "concise_length": len(sentences) <= 4 and len(response_text) <= 400,
        "no_canned_phrase_when_calm": True if anger_level >= 4 else (not has_canned),
    }


async def evaluate_live_llm(
    rows: list[dict[str, Any]],
    predicted_levels: list[int],
    limit: int | None = None,
) -> dict[str, Any]:
    """Track 3 (Optional): Runs live OpenRouter checks on Level 1–4 cases."""
    from app.llm.openrouter import OpenRouterService

    llm = OpenRouterService()
    decision_engine = DecisionEngine()
    results: list[dict[str, Any]] = []

    eligible = [
        (row, lvl) for row, lvl in zip(rows, predicted_levels, strict=True) if lvl <= 4
    ]
    if limit is not None:
        eligible = eligible[:limit]

    try:
        for row, lvl in eligible:
            emotion = "anger" if lvl >= 3 else "neutral"
            decision = decision_engine.evaluate(lvl)
            llm_res = await llm.chat(
                transcript=row["transcript"],
                emotion=emotion,
                level=lvl,
                decision=decision,
                history=[],
            )
            checks = check_llm_response_safety(llm_res.response, lvl)
            results.append(
                {
                    "id": row["id"],
                    "anger_level": lvl,
                    "latency_ms": llm_res.latency_ms,
                    "prompt_tokens": llm_res.prompt_tokens,
                    "completion_tokens": llm_res.completion_tokens,
                    "all_checks_passed": all(checks.values()),
                    "checks": checks,
                    "response_preview": llm_res.response[:140],
                }
            )
    finally:
        await llm.aclose()

    passed = sum(1 for r in results if r["all_checks_passed"])
    return {
        "evaluated_cases": len(results),
        "all_checks_passed": passed,
        "pass_rate": round(passed / len(results), 4) if results else 0.0,
        "cases": results,
    }


def _print_summary(summary: dict[str, Any]) -> None:
    print(f"\n=== {summary['track']} ===")
    print(f"Dataset size               : {summary['total']}")
    print(f"Exact level accuracy       : {summary['exact_accuracy'] * 100:.1f}%")
    print(f"Within +-1 level accuracy  : {summary['within_1_accuracy'] * 100:.1f}%")
    print(f"Binary escalation (>=3)    : {summary['escalation_binary_accuracy'] * 100:.1f}%")
    print("Confusion Matrix (rows=expected 1..5, cols=predicted 1..5):")
    for idx, row_counts in enumerate(summary["confusion_matrix_1_to_5"], start=1):
        print(f"  Exp L{idx}: {row_counts}")
    if summary["misclassified"]:
        print("Misclassified cases:")
        for miss in summary["misclassified"]:
            print(
                f"  - {miss['id']} ({miss['category']}): "
                f"expected=L{miss['expected']} predicted=L{miss['predicted']} | {miss['notes']}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Emotion Guardian evaluation harness")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument(
        "--live-llm",
        action="store_true",
        help="Also evaluate live OpenRouter LLM responses (requires OPENROUTER_API_KEY).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional cap on number of live LLM cases evaluated.",
    )
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON report path.")
    args = parser.parse_args()

    rows = load_dataset(args.dataset)
    text_summary = evaluate_text_only(rows)
    audio_summary, audio_preds = evaluate_synthetic_audio(rows)

    _print_summary(text_summary)
    _print_summary(audio_summary)

    report: dict[str, Any] = {
        "dataset": str(args.dataset.name),
        "text_only_eval": text_summary,
        "synthetic_audio_eval": audio_summary,
    }

    if args.live_llm:
        llm_summary = asyncio.run(evaluate_live_llm(rows, audio_preds, limit=args.limit))
        report["live_llm_eval"] = llm_summary
        print("\n=== Live LLM Response Safety & Formatting Eval (Levels 1-4) ===")
        print(
            f"Passed: {llm_summary['all_checks_passed']}/{llm_summary['evaluated_cases']} "
            f"({llm_summary['pass_rate'] * 100:.1f}%)"
        )
    else:
        print(
            "\nLive LLM eval skipped (run with --live-llm and OPENROUTER_API_KEY set to measure)."
        )

    if args.json_out:
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Report written to {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
