from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.api.schemas import UsuarioCreateRequest
from app.application.usuario_service import criar_usuario, obter_perfil_usuario
from app.infrastructure.database import get_db
from app.infrastructure.models import Usuario

router = APIRouter(prefix="/usuarios", tags=["Usuários e Privacidade"])


@router.post("", status_code=status.HTTP_201_CREATED)
def cadastrar(payload: UsuarioCreateRequest, db: Session = Depends(get_db)):
    usuario = criar_usuario(
        db=db,
        nome=payload.nome,
        email=payload.email,
        senha=payload.senha,
        telefone=payload.telefone,
        cpf=payload.cpf,
        consentimento_fidelidade=payload.consentimentoFidelidade,
        versao_termo_legal=payload.versaoTermoLegal,
    )
    return {
        "id": usuario.id,
        "nome": usuario.nome,
        "email": usuario.email,
        "perfil": usuario.perfil,
        "saldoPontos": usuario.saldo_pontos,
        "anonimizado": usuario.anonimizado,
    }


@router.get("/me")
def perfil_atual(usuario: Usuario = Depends(get_current_user), db: Session = Depends(get_db)):
    return obter_perfil_usuario(db=db, usuario_id=usuario.id)