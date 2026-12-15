"""Carregamento, limpeza e preparação dos tickets de suporte."""

from __future__ import annotations

import csv
import html
import io
import logging
import random
import re
import urllib.error
import urllib.request
from typing import Any

import pandas as pd

LOGGER = logging.getLogger(__name__)
DATASET_NAME = "Tobi-Bueck/customer-support-tickets"
DATASET_URL = (
    "https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets/"
    "resolve/main/aa_dataset-tickets-multi-lang-5-2-50-version.csv?download=true"
)
MAX_PUBLIC_RECORDS = 20_000
FALLBACK_SEED = 42

_ALIASES: dict[str, str] = {
    "technical support": "Technical Support",
    "it support": "Technical Support",
    "billing": "Billing and Payments",
    "billing and payments": "Billing and Payments",
    "customer service": "Customer Service",
    "account management": "Account Management",
    "order and delivery": "Order and Delivery",
    "returns and refunds": "Returns and Refunds",
}


def _clean_text(value: Any) -> str:
    """Remove HTML, dados de contato, URLs e ruído de formatação."""
    if pd.isna(value):
        return ""
    text = html.unescape(str(value))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"https?://\S+|www\.\S+", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", "[email]", text)
    text = re.sub(r"(?<!\w)(?:\+?\d[\d(). -]{7,}\d)(?!\w)", "[telefone]", text)
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _clean_category(value: Any) -> str:
    """Padroniza capitalização e aliases conhecidos das filas de atendimento."""
    if pd.isna(value):
        return ""
    raw = re.sub(r"\s+", " ", str(value)).strip()
    return _ALIASES.get(raw.casefold(), raw.title())


def _column_name(columns: list[str], candidates: tuple[str, ...]) -> str | None:
    normalized = {re.sub(r"[^a-z0-9]+", "_", col.casefold()).strip("_"): col for col in columns}
    for candidate in candidates:
        if candidate in normalized:
            return normalized[candidate]
    return None


def _download_public_dataset(url: str = DATASET_URL) -> pd.DataFrame:
    """Lê uma amostra do CSV público sem baixar o arquivo inteiro."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "triage-datathon/1.0"},
    )
    with urllib.request.urlopen(request, timeout=12) as response:
        text_stream = io.TextIOWrapper(response, encoding="utf-8-sig", newline="")
        reader = csv.DictReader(text_stream)
        if not reader.fieldnames:
            raise ValueError("O CSV público não contém cabeçalhos.")

        columns = list(reader.fieldnames)
        label_column = _column_name(
            columns,
            ("queue", "category", "ticket_type", "type", "department"),
        )
        title_column = _column_name(columns, ("subject", "title", "ticket_subject"))
        description_column = _column_name(
            columns,
            ("body", "description", "text", "message", "ticket_text", "content"),
        )
        if not label_column or not description_column:
            raise ValueError(
                f"Colunas de categoria/descrição ausentes no dataset: {columns}"
            )

        records: list[dict[str, str]] = []
        for index, row in enumerate(reader):
            if index >= MAX_PUBLIC_RECORDS:
                break
            records.append(
                {
                    "ticket_id": str(row.get("ticket_id") or f"public-{index:06d}"),
                    "titulo": str(row.get(title_column) or ""),
                    "descricao": str(row.get(description_column) or ""),
                    "categoria": str(row.get(label_column) or ""),
                }
            )
    return pd.DataFrame.from_records(records)


def make_fallback_dataset() -> pd.DataFrame:
    """Gera exemplos balanceados e reproduzíveis quando o dataset público falha."""
    randomizer = random.Random(FALLBACK_SEED)
    examples: dict[str, tuple[list[str], list[str]]] = {
        "Technical Support": (
            ["Falha na conexão", "Erro ao iniciar o sistema", "Aplicativo travando"],
            [
                "O dispositivo perde a conexão Wi-Fi depois de reiniciar.",
                "Recebo o código de erro E104 ao abrir o aplicativo.",
                "A atualização terminou, mas a tela fica sem resposta.",
                "A impressora não aparece na rede após configurar o roteador.",
            ],
        ),
        "Billing and Payments": (
            ["Cobrança duplicada", "Dúvida sobre pagamento", "Fatura incorreta"],
            [
                "Minha fatura mostra duas cobranças para a mesma assinatura.",
                "O pagamento foi debitado, mas ainda aparece como pendente.",
                "Preciso entender o valor adicional lançado neste mês.",
                "O recibo do cartão não corresponde ao total cobrado.",
            ],
        ),
        "Account Management": (
            ["Não consigo acessar a conta", "Redefinir senha", "Atualizar cadastro"],
            [
                "O código de verificação não chega e não consigo entrar.",
                "Minha senha foi recusada mesmo depois de redefini-la.",
                "Quero alterar as configurações e os dados da conta.",
                "A autenticação de dois fatores está bloqueando meu acesso.",
            ],
        ),
        "Order and Delivery": (
            ["Pedido atrasado", "Rastrear encomenda", "Entrega incompleta"],
            [
                "O rastreamento não atualiza desde que o pedido foi enviado.",
                "A encomenda ainda não chegou e a data prevista passou.",
                "Recebi apenas parte dos itens que estavam no pedido.",
                "O endereço de entrega foi registrado incorretamente.",
            ],
        ),
        "Returns and Refunds": (
            ["Solicitar reembolso", "Devolução do produto", "Reembolso pendente"],
            [
                "Devolvi o produto e ainda não recebi o valor de volta.",
                "Quero iniciar a devolução de um item que não funcionou.",
                "O pedido foi cancelado, mas o reembolso não foi processado.",
                "Preciso saber o prazo para receber o estorno.",
            ],
        ),
    }

    records: list[dict[str, Any]] = []
    variations = [
        " Já tentei novamente e o problema continua.",
        " Isso começou hoje e preciso de orientação.",
        " Acontece também em outro dispositivo.",
        " Poderiam verificar o que está acontecendo?",
    ]
    for category, (titles, descriptions) in examples.items():
        for index in range(40):
            title = titles[index % len(titles)]
            description = descriptions[index % len(descriptions)]
            variation = variations[(index // len(descriptions)) % len(variations)]
            if randomizer.choice((True, False)):
                description += variation
            records.append(
                {
                    "ticket_id": f"fallback-{category[:3].casefold()}-{index:03d}",
                    "titulo": title,
                    "descricao": description,
                    "categoria": category,
                }
            )
    return pd.DataFrame.from_records(records)


def clean_dataset(dataset: pd.DataFrame) -> pd.DataFrame:
    """Normaliza o esquema e remove linhas vazias, classes raras e duplicados."""
    required = {"titulo", "descricao", "categoria"}
    missing = required.difference(dataset.columns)
    if missing:
        raise ValueError(f"Colunas obrigatórias ausentes: {sorted(missing)}")

    cleaned = dataset.copy()
    if "ticket_id" not in cleaned.columns:
        cleaned["ticket_id"] = [f"ticket-{index:06d}" for index in range(len(cleaned))]
    cleaned = cleaned.dropna(subset=["titulo", "descricao", "categoria"])
    cleaned["ticket_id"] = cleaned["ticket_id"].astype(str).str.strip()
    cleaned["titulo"] = cleaned["titulo"].map(_clean_text)
    cleaned["descricao"] = cleaned["descricao"].map(_clean_text)
    cleaned["categoria"] = cleaned["categoria"].map(_clean_category)
    cleaned = cleaned[
        cleaned["titulo"].str.len().gt(0)
        & cleaned["descricao"].str.len().gt(0)
        & cleaned["categoria"].str.len().gt(0)
    ]
    cleaned = cleaned.drop_duplicates(
        subset=["titulo", "descricao", "categoria"], keep="first"
    )

    class_counts = cleaned["categoria"].value_counts()
    eligible_categories = class_counts[class_counts >= 5].index
    cleaned = cleaned[cleaned["categoria"].isin(eligible_categories)].copy()
    cleaned["acionar_rag"] = cleaned["categoria"].str.contains(
        r"\btechnical\b|\btechnical support\b|\bit support\b",
        case=False,
        regex=True,
    )
    cleaned = cleaned.reset_index(drop=True)
    if cleaned["categoria"].nunique() < 2:
        raise ValueError("São necessárias ao menos duas categorias com cinco tickets.")
    return cleaned[["ticket_id", "titulo", "descricao", "categoria", "acionar_rag"]]


def load_dataset() -> tuple[pd.DataFrame, str]:
    """Tenta usar a fonte pública e recorre a dados determinísticos offline."""
    try:
        public_dataset = _download_public_dataset()
        cleaned = clean_dataset(public_dataset)
        LOGGER.info(
            "public_dataset_loaded",
            extra={
                "dataset": DATASET_NAME,
                "records": len(cleaned),
                "categories": cleaned["categoria"].nunique(),
            },
        )
        return cleaned, DATASET_NAME
    except (OSError, urllib.error.URLError, csv.Error, UnicodeError, ValueError) as error:
        LOGGER.warning(
            "public_dataset_unavailable_using_fallback",
            extra={"dataset": DATASET_NAME, "reason": str(error)},
        )
        return clean_dataset(make_fallback_dataset()), "deterministic-offline-fallback"
