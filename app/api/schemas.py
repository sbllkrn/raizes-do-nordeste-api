from decimal import Decimal
from pydantic import BaseModel, Field
from app.domain.enums import CanalPedido, FormaPagamento, StatusPedido, TipoMovimentacaoEstoque


class LoginRequest(BaseModel):
    email: str
    senha: str


class UsuarioCreateRequest(BaseModel):
    nome: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., max_length=150)
    senha: str = Field(..., min_length=6)
    telefone: str | None = None
    cpf: str | None = None
    consentimentoFidelidade: bool = False
    versaoTermoLegal: str = "v1.0"


class ProdutoCreateRequest(BaseModel):
    nome: str = Field(..., min_length=2, max_length=120)
    categoria: str = Field(..., min_length=2, max_length=60)
    precoBase: Decimal = Field(..., gt=0)
    ativo: bool = True


class MovimentacaoEstoqueRequest(BaseModel):
    unidadeId: int
    produtoId: int
    tipo: TipoMovimentacaoEstoque
    quantidade: int = Field(..., gt=0)
    motivo: str = Field(..., min_length=2)


class ItemPedidoRequest(BaseModel):
    produtoId: int
    quantidade: int = Field(..., gt=0)


class PedidoCreateRequest(BaseModel):
    unidadeId: int
    canalPedido: CanalPedido
    chaveIdempotencia: str = Field(..., min_length=3, max_length=100)
    itens: list[ItemPedidoRequest] = Field(..., min_length=1)
    codigoCupom: str | None = None
    resgatarPontos: int = Field(default=0, ge=0)
    formaPagamento: FormaPagamento = FormaPagamento.PIX


class AtualizarStatusRequest(BaseModel):
    novoStatus: StatusPedido


class SimularPagamentoRequest(BaseModel):
    pedidoId: int
    formaPagamento: FormaPagamento = FormaPagamento.CARTAO
    simularResultado: str = "APROVADO"