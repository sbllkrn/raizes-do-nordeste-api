from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.infrastructure.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    senha_hash = Column(String(255), nullable=False)
    perfil = Column(String(50), nullable=False)
    saldo_pontos = Column(Integer, default=0, nullable=False)
    telefone = Column(String(20), nullable=True)
    cpf = Column(String(14), nullable=True)
    anonimizado = Column(Boolean, default=False, nullable=False)
    criado_em = Column(DateTime, default=utc_now, nullable=False)

    consentimentos = relationship("ConsentimentoLgpd", back_populates="usuario")
    vinculos_unidades = relationship("UsuarioUnidade", back_populates="usuario")


class ConsentimentoLgpd(Base):
    __tablename__ = "consentimentos_lgpd"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    finalidade = Column(String(50), nullable=False)
    versao_documento = Column(String(30), nullable=False)
    concedido = Column(Boolean, default=False, nullable=False)
    registrado_em = Column(DateTime, default=utc_now, nullable=False)

    usuario = relationship("Usuario", back_populates="consentimentos")


class Unidade(Base):
    __tablename__ = "unidades"

    id = Column(Integer, primary_key=True, index=True)
    codigo_unidade = Column(String(20), unique=True, nullable=False)
    nome = Column(String(100), nullable=False)
    cidade = Column(String(80), nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


class UsuarioUnidade(Base):
    __tablename__ = "usuario_unidades"
    __table_args__ = (UniqueConstraint("usuario_id", "unidade_id", name="uk_usuario_unidade"),)

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    unidade_id = Column(Integer, ForeignKey("unidades.id"), nullable=False)

    usuario = relationship("Usuario", back_populates="vinculos_unidades")


class Produto(Base):
    __tablename__ = "produtos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(120), nullable=False)
    categoria = Column(String(60), nullable=False)
    preco_base = Column(Numeric(10, 2), nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


class Estoque(Base):
    __tablename__ = "estoques"
    __table_args__ = (UniqueConstraint("unidade_id", "produto_id", name="uk_estoque_unidade_produto"),)

    id = Column(Integer, primary_key=True, index=True)
    unidade_id = Column(Integer, ForeignKey("unidades.id"), nullable=False)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    quantidade_disponivel = Column(Integer, default=0, nullable=False)


class CampanhaPromocional(Base):
    __tablename__ = "campanhas_promocionais"

    id = Column(Integer, primary_key=True, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    nome = Column(String(100), nullable=False)
    percentual_desconto = Column(Numeric(5, 2), nullable=False)
    ativa = Column(Boolean, default=True, nullable=False)


class CupomDesconto(Base):
    __tablename__ = "cupons_desconto"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(30), unique=True, nullable=False)
    valor_desconto = Column(Numeric(10, 2), nullable=False)
    ativo = Column(Boolean, default=True, nullable=False)


class Pedido(Base):
    __tablename__ = "pedidos"

    id = Column(Integer, primary_key=True, index=True)
    unidade_id = Column(Integer, ForeignKey("unidades.id"), nullable=False)
    cliente_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    atendente_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    status = Column(String(50), nullable=False)
    valor_bruto = Column(Numeric(10, 2), nullable=False)
    valor_desconto = Column(Numeric(10, 2), default=Decimal("0.00"), nullable=False)
    valor_final = Column(Numeric(10, 2), nullable=False)
    canal_pedido = Column(String(50), nullable=False)
    chave_idempotencia = Column(String(100), unique=True, index=True, nullable=False)
    criado_em = Column(DateTime, default=utc_now, nullable=False)

    itens = relationship("ItemPedido", back_populates="pedido")
    tentativas_pagamento = relationship("PagamentoTentativa", back_populates="pedido")


class ItemPedido(Base):
    __tablename__ = "itens_pedido"

    id = Column(Integer, primary_key=True, index=True)
    pedido_id = Column(Integer, ForeignKey("pedidos.id"), nullable=False)
    produto_id = Column(Integer, ForeignKey("produtos.id"), nullable=False)
    quantidade = Column(Integer, nullable=False)
    preco_unitario = Column(Numeric(10, 2), nullable=False)

    pedido = relationship("Pedido", back_populates="itens")


class PagamentoTentativa(Base):
    __tablename__ = "pagamentos_tentativas"

    id = Column(Integer, primary_key=True, index=True)
    pedido_id = Column(Integer, ForeignKey("pedidos.id"), nullable=False)
    tipo = Column(String(30), nullable=False)
    status = Column(String(30), nullable=False)
    valor = Column(Numeric(10, 2), nullable=False)
    codigo_transacao = Column(String(80), nullable=True)
    criado_em = Column(DateTime, default=utc_now, nullable=False)

    pedido = relationship("Pedido", back_populates="tentativas_pagamento")