"""Endpoints de saúde e classificação de tickets."""

from __future__ import annotations

import logging
import time
from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException, Request, status

from src.api.schemas.triage import HealthResponse, PredictionResponse, TicketRequest

LOGGER = logging.getLogger(__name__)
router = APIRouter(tags=["triagem"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    bundle = getattr(request.app.state, "model_bundle", None)
    if bundle is None:
        return HealthResponse(
            status="model_unavailable",
            api_version="1.0.0",
            model_loaded=False,
            model_name=None,
            model_version=None,
            last_training_metrics={},
        )

    metadata: dict[str, Any] = bundle["metadata"]
    metrics = metadata.get("metrics", {})
    return HealthResponse(
        status="ok",
        api_version="1.0.0",
        model_loaded=True,
        model_name=metadata["model_name"],
        model_version=metadata["model_version"],
        last_training_metrics=metrics,
    )


@router.post(
    "/predict",
    response_model=PredictionResponse,
    status_code=status.HTTP_200_OK,
)
def predict(ticket: TicketRequest, request: Request) -> PredictionResponse:
    bundle = getattr(request.app.state, "model_bundle", None)
    if bundle is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Modelo de triagem indisponível. Execute o treinamento antes da inferência.",
        )

    started_at = time.perf_counter()
    features = pd.DataFrame(
        [{"titulo": ticket.titulo.strip(), "descricao": ticket.descricao.strip()}]
    )
    model = bundle["model"]
    category = str(model.predict(features)[0])
    confidence = float(model.predict_proba(features)[0].max())
    eligible_categories = set(bundle["metadata"].get("rag_eligible_categories", []))
    latency_ms = (time.perf_counter() - started_at) * 1_000
    should_use_rag = category in eligible_categories

    LOGGER.info(
        "triage_prediction_completed",
        extra={
            "category": category,
            "rag_eligible": should_use_rag,
            "latency_ms": round(latency_ms, 3),
        },
    )
    return PredictionResponse(
        ticket_id=ticket.ticket_id,
        categoria_prevista=category,
        confianca=confidence,
        acionar_rag=should_use_rag,
        latencia_ms=latency_ms,
    )
