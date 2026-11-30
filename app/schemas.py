"""Dados recebidos nas requisições HTTP."""
from pydantic import BaseModel, Field
from typing import Optional

class EventoEntrada(BaseModel):
    nome: str = Field(min_length=3, max_length=100)
    capacidade: int = Field(gt=0)

class PedidoIngressos(BaseModel):
    quantidade: int = Field(gt=0)

class EventoAtualizacao(BaseModel): # foi feita a adição de uma nova classe EventoAtualizacao para permitir a atualização parcial dos campos nome e capacidade de um evento existente.
    nome: Optional[str] = Field(default=None, min_length=3, max_length=100)
    capacidade: Optional[int] = Field(default=None, gt=0)