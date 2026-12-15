"""Testes dos endpoints da API e validação dos tickets."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.triage.data import make_fallback_dataset
from src.triage.train import train_and_track


@pytest.fixture(scope="module")
def trained_client(tmp_path_factory):
    root = tmp_path_factory.mktemp("triage-api")
    train_and_track(
        dataset=make_fallback_dataset(),
        dataset_source="api-test-fixture",
        project_root=root,
        tracking_uri=f"sqlite:///{(root / 'mlflow.db').as_posix()}",
    )
    with TestClient(create_app(root / "models" / "triage_model.joblib")) as client:
        yield client


def test_health_returns_loaded_model_and_validation_metrics(trained_client):
    response = trained_client.get("/health")
    assert trained_client.get("/docs").status_code == 200
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["model_name"]
    assert body["last_training_metrics"]["validation"]["f1_weighted"] >= 0


def test_predict_returns_category_confidence_and_rag_decision(trained_client):
    response = trained_client.post(
        "/predict",
        json={
            "ticket_id": "ticket-api-1",
            "titulo": "Falha na conexão",
            "descricao": "O dispositivo perde a conexão Wi-Fi depois de reiniciar.",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["categoria_prevista"] == "Technical Support"
    assert 0 <= body["confianca"] <= 1
    assert body["acionar_rag"] is True
    assert body["latencia_ms"] >= 0


def test_predict_accepts_ticket_at_1000_character_limit(trained_client):
    response = trained_client.post(
        "/predict",
        json={
            "ticket_id": "ticket-api-limit",
            "titulo": "T",
            "descricao": "D" * 999,
        },
    )
    assert response.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {"ticket_id": "1", "titulo": " ", "descricao": "Texto"},
        {"ticket_id": "1", "titulo": "Título", "descricao": " "},
        {"ticket_id": "1", "titulo": "T" * 501, "descricao": "D" * 500},
        {"ticket_id": "1", "titulo": "Título", "descricao": "D" * 1_000},
        {"ticket_id": 1, "titulo": "Título", "descricao": "Descrição"},
    ],
)
def test_predict_rejects_invalid_ticket_fields(trained_client, payload):
    response = trained_client.post("/predict", json=payload)
    assert response.status_code == 422


def test_health_and_predict_report_missing_model(tmp_path):
    with TestClient(create_app(tmp_path / "missing.joblib")) as client:
        assert client.get("/health").json()["model_loaded"] is False
        response = client.post(
            "/predict",
            json={"ticket_id": "1", "titulo": "Título", "descricao": "Descrição"},
        )
        assert response.status_code == 503
