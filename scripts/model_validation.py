import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss

def score_probabilities(train, evaluation, probability, model_name, window):
    observed = evaluation["IsNegative"]
    return {
        "EvaluationQuarter": window, "Model": model_name,
        "TrainingRows": len(train), "EvaluationRows": len(evaluation),
        "TrainingNegativeShare": train["IsNegative"].mean(),
        "ObservedNegativeShare": observed.mean(),
        "MeanPredictedProbability": probability.mean(),
        "MeanProbabilityBias": probability.mean() - observed.mean(),
        "ROC_AUC": roc_auc_score(observed, probability),
        "AveragePrecision": average_precision_score(observed, probability),
        "BrierScore": brier_score_loss(observed, probability)
    }

def fit_and_score(train, evaluation, numeric_columns, model_name, window, return_artifacts=False):
    """Fit numeric inputs plus one-hot hour; fit preprocessing on training only."""
    assert train["IntervalStart"].max() < evaluation["IntervalStart"].min()
    if train["IsNegative"].nunique() < 2 or evaluation["IsNegative"].nunique() < 2:
        raise ValueError("Both outcome classes are required.")
    features = numeric_columns + ["Hour"]
    model = Pipeline([
        ("preprocessing", ColumnTransformer([
            ("numeric", StandardScaler(), numeric_columns),
            ("hour", OneHotEncoder(handle_unknown="ignore"), ["Hour"])
        ])),
        ("classifier", LogisticRegression(max_iter=3000, solver="lbfgs"))
    ])
    model.fit(train[features], train["IsNegative"])
    assert any(name.startswith("hour__Hour_") for name in
               model.named_steps["preprocessing"].get_feature_names_out())
    probability = model.predict_proba(evaluation[features])[:, 1]
    metrics = score_probabilities(train, evaluation, probability, model_name, window)
    if return_artifacts:
        return metrics, model, probability
    return metrics
