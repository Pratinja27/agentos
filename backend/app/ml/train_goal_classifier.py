from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List

import joblib
import mlflow
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler, label_binarize

from app.ml.goal_dataset import (
    DATASET_PROVENANCE,
    GOAL_HOLDOUT_TEST_DATA,
    GOAL_TRAINING_DATA,
)

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "goal_classifier.joblib"
REPORT_PATH = ARTIFACTS_DIR / "eval_report.json"


def normalize_goal_text(text: str) -> str:
    """Lowercase, collapse whitespace, and strip control characters."""
    cleaned = re.sub(r"\s+", " ", text.strip().lower())
    return cleaned


class GoalDomainFeatures(BaseEstimator, TransformerMixin):
    """Extracts lightweight lexical and domain-cue features from goal text."""

    STUDY_RE = re.compile(r"\b(exam|test|quiz|midterm|final|viva|chapter|notes|flashcard|gate|syllabus)\b")
    FITNESS_RE = re.compile(r"\b(run|km|workout|gym|sleep|steps|walk|yoga|meal|protein|cardio|stretch)\b")
    CAREER_RE = re.compile(r"\b(resume|cv|interview|job|apply|linkedin|role|offer|hiring|mock)\b")
    CODING_RE = re.compile(r"\b(api|fastapi|pytest|ci|git|docker|sql|bug|code|script|endpoint|test)\b")
    ERRAND_RE = re.compile(r"\b(bill|pay|book|appointment|doctor|dentist|grocery|groceries|renew|buy|laundry|parcel)\b")

    def fit(self, X: List[str], y: Any = None) -> "GoalDomainFeatures":
        return self

    def transform(self, X: List[str]) -> np.ndarray:
        rows: List[List[float]] = []
        for raw in X:
            text = normalize_goal_text(raw)
            tokens = text.split()
            char_len = float(len(text))
            word_count = float(len(tokens))
            has_digits = 1.0 if re.search(r"\d", text) else 0.0
            rows.append([
                char_len,
                word_count,
                has_digits,
                float(len(self.STUDY_RE.findall(text))),
                float(len(self.FITNESS_RE.findall(text))),
                float(len(self.CAREER_RE.findall(text))),
                float(len(self.CODING_RE.findall(text))),
                float(len(self.ERRAND_RE.findall(text))),
            ])
        return np.asarray(rows, dtype=np.float64)


def build_pipeline() -> Pipeline:
    features = FeatureUnion([
        (
            "tfidf_word",
            TfidfVectorizer(
                preprocessor=normalize_goal_text,
                token_pattern=r"(?u)\b[a-z0-9]+\b",
                lowercase=False,
            ),
        ),
        (
            "domain_stats",
            Pipeline([
                ("extract", GoalDomainFeatures()),
                ("scale", StandardScaler()),
            ]),
        ),
    ])
    return Pipeline([
        ("features", features),
        ("clf", LogisticRegression(max_iter=1000, random_state=42)),
    ])


def train_and_evaluate(
    tracking_uri: str | None = None,
    experiment_name: str = "agentos-goal-classifier",
) -> Dict[str, Any]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    X_train = [t for t, _ in GOAL_TRAINING_DATA]
    y_train = [y for _, y in GOAL_TRAINING_DATA]
    X_test = [t for t, _ in GOAL_HOLDOUT_TEST_DATA]
    y_test = [y for _, y in GOAL_HOLDOUT_TEST_DATA]

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    param_grid = {
        "features__tfidf_word__ngram_range": [(1, 1), (1, 2)],
        "features__tfidf_word__max_features": [250, 600],
        "features__tfidf_word__sublinear_tf": [True, False],
        "clf__C": [0.5, 1.5, 4.0],
        "clf__class_weight": [None, "balanced"],
    }

    grid = GridSearchCV(
        estimator=build_pipeline(),
        param_grid=param_grid,
        cv=cv,
        scoring="f1_macro",
        n_jobs=-1,
        refit=True,
    )
    grid.fit(X_train, y_train)

    best_model: Pipeline = grid.best_estimator_
    labels = sorted(best_model.classes_.tolist())

    oof_preds = cross_val_predict(best_model, X_train, y_train, cv=cv, method="predict")
    oof_f1_macro = float(f1_score(y_train, oof_preds, average="macro", zero_division=0))

    y_pred = best_model.predict(X_test)
    y_proba = best_model.predict_proba(X_test)

    test_acc = float(accuracy_score(y_test, y_pred))
    test_prec_macro = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
    test_rec_macro = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
    test_f1_macro = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    cm = confusion_matrix(y_test, y_pred, labels=labels).tolist()
    report_dict = classification_report(y_test, y_pred, labels=labels, output_dict=True, zero_division=0)

    try:
        y_test_bin = label_binarize(y_test, classes=labels)
        test_roc_auc_ovr = float(roc_auc_score(y_test_bin, y_proba, multi_class="ovr", average="macro"))
    except ValueError:
        test_roc_auc_ovr = None

    joblib.dump(best_model, MODEL_PATH)

    summary: Dict[str, Any] = {
        "provenance": DATASET_PROVENANCE,
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "best_params": {k: str(v) if isinstance(v, tuple) else v for k, v in grid.best_params_.items()},
        "cv_best_f1_macro": float(grid.best_score_),
        "oof_f1_macro": oof_f1_macro,
        "test_accuracy": test_acc,
        "test_precision_macro": test_prec_macro,
        "test_recall_macro": test_rec_macro,
        "test_f1_macro": test_f1_macro,
        "test_roc_auc_ovr_macro": test_roc_auc_ovr,
        "labels": labels,
        "confusion_matrix": cm,
        "per_class_report": report_dict,
        "model_artifact": str(MODEL_PATH),
    }

    with REPORT_PATH.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    default_db_uri = f"sqlite:///{ARTIFACTS_DIR.parent.as_posix()}/mlflow.db"
    resolved_uri = tracking_uri or os.getenv("MLFLOW_TRACKING_URI", default_db_uri)
    mlflow.set_tracking_uri(resolved_uri)
    mlflow.set_experiment(experiment_name)
    
    with mlflow.start_run(run_name="tfidf_domain_logreg_gridsearch"):
        mlflow.log_params({
            "model_family": "LogisticRegression+Tfidf+GoalDomainFeatures",
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            **{f"best_{k}": str(v) for k, v in grid.best_params_.items()},
        })
        metrics_to_log = {
            "cv_best_f1_macro": float(grid.best_score_),
            "oof_f1_macro": oof_f1_macro,
            "test_accuracy": test_acc,
            "test_precision_macro": test_prec_macro,
            "test_recall_macro": test_rec_macro,
            "test_f1_macro": test_f1_macro,
        }
        if test_roc_auc_ovr is not None:
            metrics_to_log["test_roc_auc_ovr_macro"] = test_roc_auc_ovr
        mlflow.log_metrics(metrics_to_log)
        mlflow.log_artifact(str(MODEL_PATH))
        mlflow.log_artifact(str(REPORT_PATH))

    return summary


if __name__ == "__main__":
    results = train_and_evaluate()
    print(json.dumps({k: v for k, v in results.items() if k != "per_class_report"}, indent=2))