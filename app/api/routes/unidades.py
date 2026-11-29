from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.application.catalogo_estoque_service import consultar_cardapio_unidade, listar_unidades
from app.infrastructure.database import get_db
from app.infrastructure.models import Usuario

router = APIRouter(prefix="/unidades", tags=["Unidades e Cardápio"])


@router.get("")
def get_unidades(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    cidade: str | None = Query(default=None),
    _: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return listar_unidades(db=db, page=page, limit=limit, cidade=cidade)


@router.get("/{id}/cardapio")
def get_cardapio(
    id: int,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    categoria: str | None = Query(default=None),
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return consultar_cardapio_unidade(
        db=db,
        usuario=usuario,
        unidade_id=id,
        page=page,
        limit=limit,
        categoria=categoria,
    )