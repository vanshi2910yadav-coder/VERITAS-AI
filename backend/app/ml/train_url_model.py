"""Reproducible training and evaluation script for VERITAS AI phishing URL detection."""

from __future__ import annotations

import argparse
import csv
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.url_features import LexicalUrlTransformer, StripSchemeTransformer

DATASET_MIRROR_URL = (
    "https://raw.githubusercontent.com/Khiladi-786/Phishing_Deployment/main/dataset_phishing.csv"
)
DATASET_ATTRIBUTION = {
    "name": "Web Page Phishing Detection Dataset",
    "authors": "Abdelhakim Hannousse, Salima Yahiouche",
    "year": 2021,
    "doi": "10.17632/c2gw7fy2j4",
    "license": "CC BY 4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "source_url": "https://data.mendeley.com/datasets/c2gw7fy2j4/3",
    "csv_mirror_url": DATASET_MIRROR_URL,
}

DEFAULT_ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
DEFAULT_DATA_CACHE = (
    Path(__file__).resolve().parents[2] / "data" / "datasets" / "hannousse_phishing.csv"
)
MODEL_VERSION = "url-phishing-logreg-v1.0.0"


def load_raw_urls_only(csv_path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Load ONLY raw URL strings and binary labels, discarding precomputed columns.

    Discarding precomputed HTML/external-service features prevents target/timing leakage
    and ensures the model relies solely on features available from a URL string.
    """
    seen_urls: set[str] = set()
    urls: list[str] = []
    labels: list[int] = []
    host_groups: list[str] = []

    with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or "url" not in reader.fieldnames or "status" not in reader.fieldnames:
            raise ValueError("Dataset CSV must contain 'url' and 'status' columns.")

        for row in reader:
            raw_url = (row["url"] or "").strip()
            status = (row["status"] or "").strip().lower()
            if not raw_url or status not in {"phishing", "legitimate"}:
                continue
            if raw_url in seen_urls:
                continue
            seen_urls.add(raw_url)

            host = (urlparse(raw_url).hostname or raw_url).lower()
            urls.append(raw_url)
            labels.append(1 if status == "phishing" else 0)
            host_groups.append(host)

    return np.array(urls), np.array(labels, dtype=np.int64), np.array(host_groups)


def build_pipeline(alpha: float) -> Pipeline:
    """Build a Scikit-learn pipeline combining scaled lexical features and char n-grams."""
    features = FeatureUnion(
        [
            (
                "lexical",
                Pipeline(
                    [
                        ("extract", LexicalUrlTransformer()),
                        ("scaler", StandardScaler()),
                    ]
                ),
            ),
            (
                "char_ngrams",
                Pipeline(
                    [
                        ("strip_scheme", StripSchemeTransformer()),
                        (
                            "tfidf",
                            TfidfVectorizer(
                                analyzer="char_wb",
                                ngram_range=(3, 5),
                                min_df=3,
                                max_features=8000,
                                sublinear_tf=True,
                            ),
                        ),
                    ]
                ),
            ),
        ]
    )
    classifier = LogisticRegression(
    alpha=alpha,
    l1_ratio=0.0,
    max_iter=1500,
    random_state=42,
)
    return Pipeline([("features", features), ("classifier", classifier)])


def evaluate_split(y_true: np.ndarray, y_prob: np.ndarray, threshold: float = 0.5) -> dict[str, object]:
    """Compute genuine binary classification metrics and confusion matrix."""
    y_pred = (y_prob >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    return {
        "samples": int(len(y_true)),
        "positive_phishing": int(np.sum(y_true == 1)),
        "negative_legitimate": int(np.sum(y_true == 0)),
        "threshold": float(threshold),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred)), 4),
        "recall": round(float(recall_score(y_true, y_pred)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "confusion_matrix": {
            "true_negative": int(tn),
            "false_positive": int(fp),
            "false_negative": int(fn),
            "true_positive": int(tp),
        },
    }


def train_and_save(
    csv_path: Path,
    artifacts_dir: Path,
) -> dict[str, object]:
    """Run leakage-free grouped train/validation/test training and save artifacts."""
    X, y, groups = load_raw_urls_only(csv_path)

    # 1. Hold out ~15% Test split grouped by hostname (no shared hostnames across splits)
    outer_splitter = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)
    train_val_idx, test_idx = next(outer_splitter.split(X, y, groups))
    X_train_val, y_train_val, g_train_val = (
        X[train_val_idx],
        y[train_val_idx],
        groups[train_val_idx],
    )
    X_test, y_test, g_test = X[test_idx], y[test_idx], groups[test_idx]

    # 2. Split remaining ~85% into Train (~70% total) and Validation (~15% total) by hostname
    inner_splitter = StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=42)
    train_idx, val_idx = next(inner_splitter.split(X_train_val, y_train_val, g_train_val))
    X_train, y_train, g_train = (
        X_train_val[train_idx],
        y_train_val[train_idx],
        g_train_val[train_idx],
    )
    X_val, y_val, g_val = (
        X_train_val[val_idx],
        y_train_val[val_idx],
        g_train_val[val_idx],
    )

    # Verify zero hostname overlap across Train, Validation, and Test
    assert not (set(g_train) & set(g_val)), "Hostname leakage between train and validation!"
    assert not (set(g_train_val) & set(g_test)), "Hostname leakage between train_val and test!"

    # 3. Hyperparameter selection strictly on the Validation split
    candidate_alphas = [0.25, 0.5, 1.0, 2.0]
    best_alpha = 0.5
    best_val_metrics: dict[str, object] | None = None
    best_val_f1 = -1.0

    for alpha in candidate_alphas:
        candidate = build_pipeline(alpha=alpha)
        candidate.fit(X_train, y_train)
        val_probs = candidate.predict_proba(X_val)[:, 1]
        metrics = evaluate_split(y_val, val_probs)
        if float(metrics["f1_score"]) > best_val_f1:
            best_val_f1 = float(metrics["f1_score"])
            best_alpha = alpha
            best_val_metrics = metrics

    # 4. Fit final production pipeline on Train + Validation using the selected alpha,
    #    then evaluate ONCE on the untouched held-out Test set.
    final_pipeline = build_pipeline(alpha=best_alpha)
    final_pipeline.fit(X_train_val, y_train_val)
    test_probs = final_pipeline.predict_proba(X_test)[:, 1]
    test_metrics = evaluate_split(y_test, test_probs)

    artifacts_dir.mkdir(parents=True, exist_ok=True)
    model_path = artifacts_dir / "phishing_url_model.joblib"
    meta_path = artifacts_dir / "phishing_url_model_meta.json"

    joblib.dump(final_pipeline, model_path, compress=3)

    metadata: dict[str, object] = {
        "model_version": MODEL_VERSION,
        "algorithm": "LogisticRegression (L2) + StandardScaler(26 lexical features) + TfidfVectorizer(char_wb 3-5)",
        "selected_hyperparameters": {"alpha": best_alpha},
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": DATASET_ATTRIBUTION,
        "leakage_prevention": [
            "Discarded all 87 precomputed webpage-content and external-query columns; extracted features strictly from raw URL strings.",
            "Removed exact duplicate URLs prior to splitting.",
            "Used StratifiedGroupKFold grouped by hostname so no domain appears across train, validation, and test splits.",
            "Fit TF-IDF vocabulary and StandardScaler strictly inside the Scikit-learn Pipeline on training data only.",
            "Tuned regularization alpha strictly on the validation split before evaluating once on the held-out test split.",
        ],
        "splits": {
            "train_samples": int(len(X_train)),
            "validation_samples": int(len(X_val)),
            "test_samples": int(len(X_test)),
            "unique_urls": int(len(X)),
            "unique_hostnames": int(len(set(groups))),
        },
        "validation_metrics": best_val_metrics,
        "test_metrics": test_metrics,
    }

    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def ensure_dataset(csv_path: Path) -> Path:
    """Ensure the dataset CSV exists locally, downloading from the documented mirror if missing."""
    if csv_path.exists():
        return csv_path
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(DATASET_MIRROR_URL, csv_path)
    return csv_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Train VERITAS AI phishing URL detector.")
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_DATA_CACHE,
        help="Path to the Hannousse & Yahiouche dataset CSV.",
    )
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=DEFAULT_ARTIFACTS_DIR,
        help="Output directory for trained .joblib artifact and metadata JSON.",
    )
    args = parser.parse_args()

    csv_file = ensure_dataset(args.csv)
    report = train_and_save(csv_file, args.artifacts_dir)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
