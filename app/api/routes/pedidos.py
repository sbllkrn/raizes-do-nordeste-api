from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, require_roles
from app.api.schemas import AtualizarStatusRequest, PedidoCreateRequest
from app.application.pedido_service import atualizar_status_pedido, cancelar_pedido, criar_pedido, listar_pedidos
from app.domain.enums import CanalPedido, PerfilUsuario
from app.infrastructure.database import get_db
from app.infrastructure.models import Usuario

router = APIRouter(prefix="/pedidos", tags=["Pedidos e Multicanalidade"])


@router.post("", status_code=status.HTTP_201_CREATED)
def post_pedido(
    payload: PedidoCreateRequest,
    usuario: Usuario = Depends(require_roles(PerfilUsuario.CLIENTE, PerfilUsuario.ATENDENTE)),
    db: Session = Depends(get_db),
):
    return criar_pedido(
        db=db,
        usuario=usuario,
        unidade_id=payload.unidadeId,
        canal_pedido=payload.canalPedido,
        chave_idempotencia=payload.chaveIdempotencia,
        itens_input=[item.model_dump() for item in payload.itens],
        forma_pagamento=payload.formaPagamento.value,
        codigo_cupom=payload.codigoCupom,
        resgatar_pontos=payload.resgatarPontos,
    )


@router.get("")
def get_pedidos(
    canalPedido: CanalPedido = Query(...),
    status_filtro: str | None = Query(default=None, alias="status"),
    unidadeId: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return listar_pedidos(
        db=db,
        usuario=usuario,
        canal_pedido=canalPedido,
        page=page,
        limit=limit,
        status=status_filtro,
        unidade_id=unidadeId,
    )


@router.patch("/{id}/status")
def patch_status_pedido(
    id: int,
    payload: AtualizarStatusRequest,
    usuario: Usuario = Depends(
        require_roles(PerfilUsuario.ADMIN, PerfilUsuario.GERENTE, PerfilUsuario.ATENDENTE, PerfilUsuario.COZINHA)
    ),
    db: Session = Depends(get_db),
):
    return atualizar_status_pedido(db=db, usuario=usuario, pedido_id=id, novo_status=payload.novoStatus)


@router.post("/{id}/cancelar")
def post_cancelar_pedido(
    id: int,
    usuario: Usuario = Depends(
        require_roles(PerfilUsuario.CLIENTE, PerfilUsuario.ATENDENTE, PerfilUsuario.GERENTE, PerfilUsuario.ADMIN)
    ),
    db: Session = Depends(get_db),
):
    return cancelar_pedido(db=db, usuario=usuario, pedido_id=id)