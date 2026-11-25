from app.ml.eval_comparison import run_comparison
from app.ml.serve_classifier import goal_classifier_service
from app.ml.train_goal_classifier import train_and_evaluate


def test_training_gridsearch_and_evaluation(tmp_path):
    tracking_uri = f"sqlite:///{tmp_path.as_posix()}/mlflow.db"
    summary = train_and_evaluate(tracking_uri=tracking_uri, experiment_name="ci-goal-classifier")
    assert summary["cv_best_f1_macro"] >= 0.5
    assert summary["test_f1_macro"] >= 0.5
    assert len(summary["confusion_matrix"]) == 5


def test_classifier_service_prediction():
    goal_classifier_service.load()
    result = goal_classifier_service.predict("Prepare for operating systems midterm exam next week")
    assert result.goal_type == "exam_study"
    assert 0.0 <= result.confidence <= 1.0
    assert result.latency_ms >= 0.0


def test_offline_comparison_runs():
    report = run_comparison()
    assert "keyword_rules" in report["methods"]
    assert "supervised_tfidf_logreg" in report["methods"]