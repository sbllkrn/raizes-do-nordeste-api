from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import require_roles
from app.api.schemas import MovimentacaoEstoqueRequest
from app.application.catalogo_estoque_service import movimentar_estoque
from app.domain.enums import PerfilUsuario
from app.infrastructure.database import get_db
from app.infrastructure.models import Usuario

router = APIRouter(prefix="/estoque", tags=["Estoque por Unidade"])


@router.post("/movimentacoes")
def post_movimentacao(
    payload: MovimentacaoEstoqueRequest,
    usuario: Usuario = Depends(require_roles(PerfilUsuario.ADMIN, PerfilUsuario.GERENTE)),
    db: Session = Depends(get_db),
):
    return movimentar_estoque(
        db=db,
        usuario=usuario,
        unidade_id=payload.unidadeId,
        produto_id=payload.produtoId,
        tipo=payload.tipo,
        quantidade=payload.quantidade,
    )