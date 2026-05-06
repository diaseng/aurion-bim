"""Pydantic schemas for the Saturno engine."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    competencia: str
    sinapi_root: Optional[str] = None


class QueryResponseItem(BaseModel):
    code: str
    description: str
    type: str


class QueryResponse(BaseModel):
    ok: bool = True
    competencia: str
    items: List[QueryResponseItem] = []


class EstimateItem(BaseModel):
    sinapi_code: str
    qty: float
    kind: str = Field(..., regex="^(servico|insumo|composicao)$")


class EstimateRequest(BaseModel):
    competencia: str
    uf: str
    items: List[EstimateItem]


class EstimateLineItem(BaseModel):
    code: str
    qty: float
    unit_price: Optional[float] = None
    subtotal: Optional[float] = None
    missing_price: bool
    source: Optional[str] = None


class EstimateResponse(BaseModel):
    ok: bool = True
    competencia: str
    uf: str
    currency: str = "BRL"
    total: float
    line_items: List[EstimateLineItem]
    missing: List[str]
