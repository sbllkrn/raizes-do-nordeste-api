from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.deps import require_roles
from app.api.schemas import ProdutoCreateRequest
from app.application.catalogo_estoque_service import cadastrar_produto
from app.domain.enums import PerfilUsuario
from app.infrastructure.database import get_db

router = APIRouter(prefix="/produtos", tags=["Catálogo de Produtos"])


@router.post("", status_code=status.HTTP_201_CREATED)
def post_produto(
    payload: ProdutoCreateRequest,
    _: object = Depends(require_roles(PerfilUsuario.ADMIN, PerfilUsuario.GERENTE)),
    db: Session = Depends(get_db),
):
    prod = cadastrar_produto(
        db=db,
        nome=payload.nome,
        categoria=payload.categoria,
        preco_base=payload.precoBase,
        ativo=payload.ativo,
    )
    return {
        "id": prod.id,
        "nome": prod.nome,
        "categoria": prod.categoria,
        "precoBase": float(prod.preco_base),
        "ativo": prod.ativo,
    }