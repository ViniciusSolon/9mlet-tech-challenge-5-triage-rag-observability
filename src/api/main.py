"""Aplicação FastAPI extensível para triagem e integração com RAG."""

from __future__ import annotations

import logging
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncGenerator, TypedDict

import joblib
from fastapi import FastAPI
from sklearn.pipeline import Pipeline

from src.api.routers.triage import router as triage_router

LOGGER = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = ROOT / "models" / "triage_model.joblib"


class ModelBundle(TypedDict):
    model: Pipeline
    metadata: dict[str, Any]


def load_model_bundle(model_path: Path) -> ModelBundle:
    """Carrega o pipeline serializado e seus metadados."""
    metadata_path = model_path.with_name("model_metadata.json")
    if not model_path.is_file():
        raise FileNotFoundError(f"Modelo não encontrado: {model_path}")
    if not metadata_path.is_file():
        raise FileNotFoundError(f"Metadados do modelo não encontrados: {metadata_path}")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return {"model": joblib.load(model_path), "metadata": metadata}


def create_app(model_path: Path = DEFAULT_MODEL_PATH) -> FastAPI:
    """Cria a aplicação e injeta o pipeline disponível no ciclo de vida."""

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
        try:
            application.state.model_bundle = load_model_bundle(Path(model_path))
            LOGGER.info("triage_model_loaded", extra={"model_path": str(model_path)})
        except FileNotFoundError as error:
            application.state.model_bundle = None
            LOGGER.warning(
                "triage_model_not_available",
                extra={"model_path": str(model_path), "reason": str(error)},
            )
        yield

    application = FastAPI(
        title="API de Triagem de Tickets",
        version="1.0.0",
        description="Classificação de chamados e decisão de encaminhamento ao RAG.",
        lifespan=lifespan,
    )
    application.include_router(triage_router)
    return application


app = create_app()
