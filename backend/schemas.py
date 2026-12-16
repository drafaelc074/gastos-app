
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, model_validator


class Despesa(BaseModel):
    descricao: str
    valor: float
    categoria: str
    data: date


class LoginUsuario(BaseModel):
    email: str
    senha: str


class Receita(BaseModel):
    descricao: str
    valor: float
    categoria: str
    data: date


class UsuarioCriar(BaseModel):
    nome: str
    email: str
    senha: str


# ==============================
# RECORRENCIAS
# ==============================

class RecorrenciaBase(BaseModel):
    descricao: str = Field(min_length=1, max_length=255)
    valor: float = Field(gt=0, allow_inf_nan=False)
    categoria: str = Field(min_length=1, max_length=100)

    tipo: Literal["receita", "despesa"]
    frequencia: Literal["semanal", "mensal", "anual"]

    data_inicio: date
    data_fim: date | None = None

    @model_validator(mode="after")
    def validar_datas(self):
        if self.data_fim and self.data_fim < self.data_inicio:
            raise ValueError(
                "A data final não pode ser anterior à data inicial"
            )

        return self


class RecorrenciaCriar(RecorrenciaBase):
    pass


class RecorrenciaAtualizar(RecorrenciaBase):
    ativa: bool


class RecorrenciaStatus(BaseModel):
    ativa: bool


class RecorrenciaResposta(RecorrenciaBase):
    id: int
    usuario_id: int
    proxima_execucao: date
    ativa: bool

    model_config = ConfigDict(from_attributes=True)
