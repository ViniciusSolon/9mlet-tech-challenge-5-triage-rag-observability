"""Schemas Pydantic para os endpoints de triagem."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictStr, model_validator


class TicketRequest(BaseModel):
    """Chamado enviado para classificação."""

    model_config = ConfigDict(extra="forbid")

    ticket_id: StrictStr = Field(min_length=1, max_length=100)
    titulo: StrictStr = Field(min_length=1, max_length=1_000)
    descricao: StrictStr = Field(min_length=1, max_length=1_000)

    @model_validator(mode="after")
    def validate_ticket_text(self) -> TicketRequest:
        if not self.ticket_id.strip():
            raise ValueError("ticket_id não pode ser vazio.")
        if not self.titulo.strip() or not self.descricao.strip():
            raise ValueError("Título e descrição não podem ser vazios.")
        if len(self.titulo.strip()) + len(self.descricao.strip()) > 1_000:
            raise ValueError("A soma de título e descrição não pode exceder 1000 caracteres.")
        return self


class PredictionResponse(BaseModel):
    """Resultado da classificação e indicação de encaminhamento ao RAG."""

    ticket_id: str
    categoria_prevista: str
    confianca: float = Field(ge=0.0, le=1.0)
    acionar_rag: bool
    latencia_ms: float = Field(ge=0.0)


class HealthResponse(BaseModel):
    """Estado da API e metadados da última execução de treinamento."""

    status: Literal["ok", "model_unavailable"]
    api_version: str
    model_loaded: bool
    model_name: str | None
    model_version: str | None
    last_training_metrics: dict[str, dict[str, float]]
