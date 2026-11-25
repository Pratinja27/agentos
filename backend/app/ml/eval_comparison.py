from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List

from sklearn.metrics import accuracy_score, f1_score

from app.ml.goal_dataset import DATASET_PROVENANCE, GOAL_HOLDOUT_TEST_DATA
from app.ml.serve_classifier import goal_classifier_service, keyword_rule_classify
from app.ml.train_goal_classifier import ARTIFACTS_DIR

COMPARISON_PATH = ARTIFACTS_DIR / "comparison_report.json"

ALLOWED_LABELS = [
    "exam_study",
    "fitness_health",
    "career_job",
    "coding_project",
    "personal_errands",
]


def _classify_with_gemini(texts: List[str]) -> tuple[List[str], List[float]] | None:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return None
    try:
        from google import genai  # type: ignore
    except ImportError:
        return None

    client = genai.Client(api_key=api_key)
    preds: List[str] = []
    latencies: List[float] = []
    for text in texts:
        t0 = time.perf_counter()
        resp = client.models.generate_content(
            model=os.getenv("GEMINI_CLASSIFIER_MODEL", "gemini-2.5-flash"),
            contents=(
                f"Classify this goal into exactly one label from {ALLOWED_LABELS}. "
                f"Reply with ONLY the exact label.\nGoal: {text}"
            ),
        )
        latencies.append((time.perf_counter() - t0) * 1000.0)
        raw = (resp.text or "").strip().lower()
        matched = next((lbl for lbl in ALLOWED_LABELS if lbl in raw), "personal_errands")
        preds.append(matched)
    return preds, latencies


def run_comparison() -> Dict[str, Any]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    goal_classifier_service.load()

    texts = [t for t, _ in GOAL_HOLDOUT_TEST_DATA]
    y_true = [y for _, y in GOAL_HOLDOUT_TEST_DATA]

    # 1. Keyword rules
    rule_preds: List[str] = []
    rule_latencies: List[float] = []
    for t in texts:
        t0 = time.perf_counter()
        rule_preds.append(keyword_rule_classify(t))
        rule_latencies.append((time.perf_counter() - t0) * 1000.0)

    # 2. Supervised TF-IDF + Domain Features + LogisticRegression
    ml_preds: List[str] = []
    ml_latencies: List[float] = []
    for t in texts:
        res = goal_classifier_service.predict(t)
        ml_preds.append(str(res.goal_type))
        ml_latencies.append(res.latency_ms)

    report: Dict[str, Any] = {
        "study_type": "Controlled offline evaluation study on a small held-out test set (not novel research)",
        "provenance": DATASET_PROVENANCE,
        "test_samples": len(texts),
        "methods": {
            "keyword_rules": {
                "accuracy": float(accuracy_score(y_true, rule_preds)),
                "f1_macro": float(f1_score(y_true, rule_preds, average="macro", zero_division=0)),
                "mean_latency_ms": round(sum(rule_latencies) / max(len(rule_latencies), 1), 4),
            },
            "supervised_tfidf_logreg": {
                "accuracy": float(accuracy_score(y_true, ml_preds)),
                "f1_macro": float(f1_score(y_true, ml_preds, average="macro", zero_division=0)),
                "mean_latency_ms": round(sum(ml_latencies) / max(len(ml_latencies), 1), 4),
            },
        },
    }

    gemini_out = _classify_with_gemini(texts)
    if gemini_out is not None:
        gem_preds, gem_latencies = gemini_out
        report["methods"]["gemini"] = {
            "accuracy": float(accuracy_score(y_true, gem_preds)),
            "f1_macro": float(f1_score(y_true, gem_preds, average="macro", zero_division=0)),
            "mean_latency_ms": round(sum(gem_latencies) / max(len(gem_latencies), 1), 4),
        }
    else:
        report["methods"]["gemini"] = {
            "status": "skipped_no_api_key",
            "note": "Set GEMINI_API_KEY to include live Gemini evaluation metrics.",
        }

    with COMPARISON_PATH.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    return report


if __name__ == "__main__":
    print(json.dumps(run_comparison(), indent=2))