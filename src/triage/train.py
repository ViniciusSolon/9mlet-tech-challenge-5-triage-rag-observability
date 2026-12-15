"""Treina, avalia e registra modelos clássicos de triagem."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from mlflow.exceptions import MlflowException
from mlflow.tracking import MlflowClient
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from src.triage.data import DATASET_NAME, load_dataset

LOGGER = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
EXPERIMENT_NAME = "triage-ticket-classification"
MODEL_FILENAME = "triage_model.joblib"
METADATA_FILENAME = "model_metadata.json"
RANDOM_STATE = 42
TEST_SIZE = 0.2
MODEL_VERSION = "1.0.0"


def _build_pipeline(classifier: Any) -> Pipeline:
    """Constrói um pipeline que trata título e descrição como campos separados."""
    features = ColumnTransformer(
        transformers=[
            ("titulo", TfidfVectorizer(ngram_range=(1, 2), min_df=1), "titulo"),
            (
                "descricao",
                TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=30_000),
                "descricao",
            ),
        ],
        remainder="drop",
    )
    return Pipeline(
        steps=[
            ("features", features),
            ("classifier", classifier),
        ]
    )


def _candidate_models() -> dict[str, tuple[Pipeline, dict[str, Any]]]:
    return {
        "logistic_regression": (
            _build_pipeline(
                LogisticRegression(
                    C=4.0,
                    max_iter=1_000,
                    class_weight="balanced",
                    random_state=RANDOM_STATE,
                )
            ),
            {
                "classifier": "LogisticRegression",
                "classifier__C": 4.0,
                "classifier__max_iter": 1_000,
                "classifier__class_weight": "balanced",
            },
        ),
        "multinomial_nb": (
            _build_pipeline(MultinomialNB(alpha=0.5)),
            {"classifier": "MultinomialNB", "classifier__alpha": 0.5},
        ),
    }


def _calculate_metrics(
    model: Pipeline, features: pd.DataFrame, labels: pd.Series
) -> tuple[dict[str, float], np.ndarray, np.ndarray, dict[str, Any], str]:
    predictions = model.predict(features)
    metrics = {
        "accuracy": float(accuracy_score(labels, predictions)),
        "f1_weighted": float(f1_score(labels, predictions, average="weighted")),
        "f1_macro": float(f1_score(labels, predictions, average="macro")),
        "precision_weighted": float(
            precision_score(labels, predictions, average="weighted", zero_division=0)
        ),
        "recall_weighted": float(
            recall_score(labels, predictions, average="weighted", zero_division=0)
        ),
    }
    labels_ordered = sorted(set(labels).union(set(predictions)))
    matrix = confusion_matrix(labels, predictions, labels=labels_ordered)
    report = classification_report(
        labels,
        predictions,
        labels=labels_ordered,
        output_dict=True,
        zero_division=0,
    )
    report_text = classification_report(
        labels,
        predictions,
        labels=labels_ordered,
        zero_division=0,
    )
    return metrics, matrix, np.asarray(labels_ordered), report, report_text


def _save_confusion_matrix(
    matrix: np.ndarray, labels: np.ndarray, output_path: Path
) -> None:
    figure, axis = plt.subplots(figsize=(max(7, len(labels) * 1.15), 6))
    image = axis.imshow(matrix, interpolation="nearest", cmap="Blues")
    figure.colorbar(image, ax=axis)
    axis.set(
        xticks=np.arange(len(labels)),
        yticks=np.arange(len(labels)),
        xticklabels=labels,
        yticklabels=labels,
        xlabel="Categoria prevista",
        ylabel="Categoria real",
        title="Matriz de confusão — validação",
    )
    plt.setp(axis.get_xticklabels(), rotation=35, ha="right", rotation_mode="anchor")
    figure.tight_layout()
    figure.savefig(output_path, dpi=140)
    plt.close(figure)


def _local_tracking_uri(root: Path) -> str:
    configured = os.getenv("MLFLOW_TRACKING_URI")
    return configured or (root / "mlruns").resolve().as_uri()


def train_and_track(
    dataset: pd.DataFrame | None = None,
    dataset_source: str | None = None,
    project_root: Path = ROOT,
    tracking_uri: str | None = None,
) -> dict[str, Any]:
    """Treina candidatos, escolhe por F1 ponderado e registra runs e artefatos."""
    project_root = Path(project_root).resolve()
    data_dir = project_root / "data"
    models_dir = project_root / "models"
    reports_dir = models_dir / "experiments"
    data_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    if dataset is None:
        prepared, resolved_source = load_dataset()
    else:
        from src.triage.data import clean_dataset

        prepared = clean_dataset(dataset)
        resolved_source = dataset_source or "provided-dataset"

    train_frame, test_frame = train_test_split(
        prepared,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=prepared["categoria"],
    )
    train_frame = train_frame.reset_index(drop=True)
    test_frame = test_frame.reset_index(drop=True)
    reference = train_frame.sample(
        n=min(500, len(train_frame)),
        random_state=RANDOM_STATE,
    )
    reference_features = pd.DataFrame(
        {
            "titulo_caracteres": reference["titulo"].str.len(),
            "descricao_caracteres": reference["descricao"].str.len(),
            "total_palavras": (
                reference["titulo"].str.split().str.len()
                + reference["descricao"].str.split().str.len()
            ),
            "categoria": reference["categoria"],
            "acionar_rag": reference["acionar_rag"],
        }
    )
    reference_features.to_csv(
        data_dir / "reference_tickets.csv", index=False, encoding="utf-8"
    )

    x_train = train_frame[["titulo", "descricao"]]
    y_train = train_frame["categoria"]
    x_test = test_frame[["titulo", "descricao"]]
    y_test = test_frame["categoria"]

    uri = tracking_uri or _local_tracking_uri(project_root)
    mlflow.set_tracking_uri(uri)
    client = MlflowClient(tracking_uri=uri)
    experiment = client.get_experiment_by_name(EXPERIMENT_NAME)
    if experiment is None:
        artifact_root = project_root / "mlartifacts"
        artifact_root.mkdir(parents=True, exist_ok=True)
        experiment_id = client.create_experiment(
            EXPERIMENT_NAME,
            artifact_location=artifact_root.resolve().as_uri(),
        )
        experiment = client.get_experiment(experiment_id)
    if experiment is None:
        raise RuntimeError(f"Não foi possível criar o experimento {EXPERIMENT_NAME}.")

    experiment_results: list[dict[str, Any]] = []
    candidates = _candidate_models()
    for model_name, (model, classifier_params) in candidates.items():
        model.fit(x_train, y_train)
        train_metrics, _, _, _, _ = _calculate_metrics(model, x_train, y_train)
        validation_metrics, matrix, matrix_labels, report, report_text = _calculate_metrics(
            model, x_test, y_test
        )
        report_dir = reports_dir / model_name
        report_dir.mkdir(parents=True, exist_ok=True)
        report_json_path = report_dir / "classification_report.json"
        report_text_path = report_dir / "classification_report.txt"
        confusion_path = report_dir / "confusion_matrix.png"
        report_json_path.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        report_text_path.write_text(report_text, encoding="utf-8")
        _save_confusion_matrix(matrix, matrix_labels, confusion_path)

        params = {
            **classifier_params,
            "model_name": model_name,
            "dataset_name": DATASET_NAME if resolved_source == DATASET_NAME else resolved_source,
            "dataset_source": resolved_source,
            "dataset_rows": len(prepared),
            "train_rows": len(train_frame),
            "validation_rows": len(test_frame),
            "test_size": TEST_SIZE,
            "random_state": RANDOM_STATE,
            "tfidf_ngram_range": "1,2",
        }
        with mlflow.start_run(
            experiment_id=experiment.experiment_id,
            run_name=model_name,
        ) as run:
            mlflow.log_params(params)
            mlflow.set_tags(
                {
                    "model_version": MODEL_VERSION,
                    "dataset": resolved_source,
                    "stage": "validation",
                }
            )
            mlflow.log_metrics(
                {
                    **{f"train_{key}": value for key, value in train_metrics.items()},
                    **{
                        f"validation_{key}": value
                        for key, value in validation_metrics.items()
                    },
                }
            )
            input_example = x_train.head(min(3, len(x_train)))
            signature = mlflow.models.infer_signature(
                input_example,
                model.predict(input_example),
            )
            mlflow.sklearn.log_model(
                model,
                artifact_path="model",
                input_example=input_example,
                signature=signature,
            )
            mlflow.log_artifact(str(report_json_path))
            mlflow.log_artifact(str(report_text_path))
            mlflow.log_artifact(str(confusion_path))
            experiment_results.append(
                {
                    "model_name": model_name,
                    "pipeline": model,
                    "run_id": run.info.run_id,
                    "train_metrics": train_metrics,
                    "validation_metrics": validation_metrics,
                    "classification_report": report,
                    "confusion_matrix": matrix.tolist(),
                    "confusion_matrix_labels": matrix_labels.tolist(),
                }
            )

    best = max(
        experiment_results,
        key=lambda result: result["validation_metrics"]["f1_weighted"],
    )
    model_path = models_dir / MODEL_FILENAME
    metadata_path = models_dir / METADATA_FILENAME
    joblib.dump(best["pipeline"], model_path)

    metadata: dict[str, Any] = {
        "model_name": best["model_name"],
        "model_version": MODEL_VERSION,
        "model_path": str(model_path.relative_to(project_root)),
        "dataset_name": DATASET_NAME if resolved_source == DATASET_NAME else resolved_source,
        "dataset_source": resolved_source,
        "dataset_rows": len(prepared),
        "train_rows": len(train_frame),
        "validation_rows": len(test_frame),
        "split": {"test_size": TEST_SIZE, "random_state": RANDOM_STATE},
        "selection_metric": "f1_weighted",
        "classes": sorted(prepared["categoria"].unique().tolist()),
        "rag_eligible_categories": sorted(
            prepared.loc[prepared["acionar_rag"], "categoria"].unique().tolist()
        ),
        "metrics": {
            "train": best["train_metrics"],
            "validation": best["validation_metrics"],
        },
        "experiments": [
            {
                "model_name": result["model_name"],
                "run_id": result["run_id"],
                "train_metrics": result["train_metrics"],
                "validation_metrics": result["validation_metrics"],
            }
            for result in experiment_results
        ],
        "best_run_id": best["run_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    try:
        mlflow.register_model(
            model_uri=f"runs:/{best['run_id']}/model",
            name="triage-ticket-classifier",
        )
        metadata["registry_model"] = "triage-ticket-classifier"
        metadata_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except MlflowException as error:
        LOGGER.warning(
            "mlflow_registry_unavailable",
            extra={"reason": str(error), "tracking_uri": uri},
        )

    LOGGER.info(
        "triage_training_completed",
        extra={
            "best_model": best["model_name"],
            "validation_f1_weighted": best["validation_metrics"]["f1_weighted"],
            "dataset_source": resolved_source,
            "mlflow_experiment": EXPERIMENT_NAME,
        },
    )
    return {
        "model_path": model_path,
        "metadata_path": metadata_path,
        "metadata": metadata,
        "experiment_id": experiment.experiment_id,
        "tracking_uri": uri,
    }


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    result = train_and_track()
    LOGGER.info(
        "training_artifacts_saved",
        extra={
            "model_path": str(result["model_path"]),
            "metadata_path": str(result["metadata_path"]),
            "tracking_uri": result["tracking_uri"],
        },
    )


if __name__ == "__main__":
    main()
