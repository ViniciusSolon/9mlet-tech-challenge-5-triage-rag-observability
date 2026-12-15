"""Testes de treino, artefatos e tracking MLflow."""

from __future__ import annotations

import json
import urllib.error

import mlflow
import pandas as pd
from mlflow.tracking import MlflowClient

from src.triage import data as triage_data
from src.triage.data import clean_dataset, make_fallback_dataset
from src.triage.train import EXPERIMENT_NAME, train_and_track


def test_load_dataset_uses_deterministic_fallback_when_public_source_is_offline(
    monkeypatch,
):
    def unavailable_dataset():
        raise urllib.error.URLError("offline test")

    monkeypatch.setattr(triage_data, "_download_public_dataset", unavailable_dataset)

    dataset, source = triage_data.load_dataset()

    assert source == "deterministic-offline-fallback"
    assert dataset.equals(clean_dataset(make_fallback_dataset()))


def test_clean_dataset_normalizes_text_and_drops_invalid_or_duplicate_rows():
    rows = []
    for index in range(5):
        rows.append(
            {
                "ticket_id": f"technical-{index}",
                "titulo": f"<b>Falha técnica {index}</b>",
                "descricao": f"Erro no dispositivo {index}; contato user{index}@example.com",
                "categoria": "technical support",
            }
        )
        rows.append(
            {
                "ticket_id": f"billing-{index}",
                "titulo": f"Cobrança incorreta {index}",
                "descricao": f"Fatura com divergência número {index}",
                "categoria": "billing",
            }
        )
    rows.extend([rows[0].copy(), {"titulo": None, "descricao": "vazio", "categoria": "billing"}])

    cleaned = clean_dataset(pd.DataFrame(rows))

    assert len(cleaned) == 10
    assert set(cleaned["categoria"]) == {"Technical Support", "Billing and Payments"}
    assert cleaned.loc[0, "titulo"] == "Falha técnica 0"
    assert "[email]" in cleaned.loc[0, "descricao"]
    assert "example.com" not in cleaned.loc[0, "descricao"]


def test_training_creates_artifacts_and_logs_each_candidate(tmp_path):
    tracking_uri = f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}"
    result = train_and_track(
        dataset=make_fallback_dataset(),
        dataset_source="deterministic-test-fixture",
        project_root=tmp_path,
        tracking_uri=tracking_uri,
    )

    assert result["model_path"].is_file()
    assert result["metadata_path"].is_file()
    reference_path = tmp_path / "data" / "reference_tickets.csv"
    assert reference_path.is_file()
    reference = pd.read_csv(reference_path)
    assert len(reference) <= 500
    assert {
        "titulo_caracteres",
        "descricao_caracteres",
        "total_palavras",
        "categoria",
        "acionar_rag",
    }.issubset(reference.columns)
    metadata = json.loads(result["metadata_path"].read_text(encoding="utf-8"))
    assert metadata["selection_metric"] == "f1_weighted"
    assert metadata["validation_rows"] > 0
    expected_best = max(
        metadata["experiments"],
        key=lambda experiment: experiment["validation_metrics"]["f1_weighted"],
    )
    assert metadata["model_name"] == expected_best["model_name"]
    assert set(metadata["metrics"]["validation"]) == {
        "accuracy",
        "f1_weighted",
        "f1_macro",
        "precision_weighted",
        "recall_weighted",
    }

    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient(tracking_uri=tracking_uri)
    experiment = client.get_experiment_by_name(EXPERIMENT_NAME)
    assert experiment is not None
    runs = client.search_runs([experiment.experiment_id])
    assert len(runs) == 2
    for run in runs:
        assert run.data.tags["dataset"] == "deterministic-test-fixture"
        assert run.data.tags["model_version"] == "1.0.0"
        assert "validation_f1_weighted" in run.data.metrics
        artifacts = {artifact.path for artifact in client.list_artifacts(run.info.run_id)}
        assert {"model", "classification_report.json", "classification_report.txt",
                "confusion_matrix.png"}.issubset(artifacts)
