from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Dict, List

import joblib

from app.ml.train_goal_classifier import MODEL_PATH, train_and_evaluate


@dataclass
class PredictionResult:
    goal_type: str
    confidence: float
    latency_ms: float
    source: str
    probabilities: Dict[str, float]


def keyword_rule_classify(goal_text: str) -> str:
    """Simple keyword baseline (replaces hardcoded demo keyword matching)."""
    text = goal_text.lower()
    if any(k in text for k in ("exam", "test", "quiz", "midterm", "final", "syllabus", "viva")):
        return "exam_study"
    if any(k in text for k in ("gym", "workout", "run", "km", "sleep", "steps", "yoga", "cardio")):
        return "fitness_health"
    if any(k in text for k in ("resume", "cv", "interview", "job", "apply", "linkedin", "hiring")):
        return "career_job"
    if any(k in text for k in ("api", "fastapi", "pytest", "docker", "git", "bug", "code", "sql")):
        return "coding_project"
    return "personal_errands"


class GoalClassifierService:
    def __init__(self, model_path=MODEL_PATH) -> None:
        self.model_path = model_path
        self._model = None

    def load(self) -> None:
        if not self.model_path.exists():
            train_and_evaluate()

        import sys
        import app.ml.train_goal_classifier as train_mod

        main_mod = sys.modules.get("__main__")
        if main_mod is not None:
            if not hasattr(main_mod, "normalize_goal_text"):
                setattr(main_mod, "normalize_goal_text", train_mod.normalize_goal_text)
            if not hasattr(main_mod, "GoalDomainFeatures"):
                setattr(main_mod, "GoalDomainFeatures", train_mod.GoalDomainFeatures)

        self._model = joblib.load(self.model_path)

    def predict(self, goal_text: str) -> PredictionResult:
        if self._model is None:
            self.load()
        start = time.perf_counter()
        probs = self._model.predict_proba([goal_text])[0]
        classes: List[str] = list(self._model.classes_)
        best_idx = int(probs.argmax())
        latency_ms = round((time.perf_counter() - start) * 1000.0, 3)
        return PredictionResult(
            goal_type=str(classes[best_idx]),
            confidence=round(float(probs[best_idx]), 4),
            latency_ms=latency_ms,
            source="supervised_tfidf_logreg",
            probabilities={str(cls): round(float(p), 4) for cls, p in zip(classes, probs)},
        )


goal_classifier_service = GoalClassifierService()