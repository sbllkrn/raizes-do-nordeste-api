from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import require_roles
from app.application.usuario_service import obter_perfil_usuario
from app.domain.enums import PerfilUsuario
from app.infrastructure.database import get_db
from app.infrastructure.models import Usuario

router = APIRouter(prefix="/fidelidade", tags=["Fidelidade"])


@router.get("/saldo")
def get_saldo(
    usuario: Usuario = Depends(require_roles(PerfilUsuario.CLIENTE)),
    db: Session = Depends(get_db),
):
    perfil = obter_perfil_usuario(db=db, usuario_id=usuario.id)
    return {
        "usuarioId": perfil["id"],
        "consentimentoAtivo": perfil["consentimentoFidelidadeAtivo"],
        "saldoPontos": perfil["saldoPontos"],
    }