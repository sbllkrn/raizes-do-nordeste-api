from sqlalchemy.orm import Session
from app.domain.exceptions import UnauthorizedError
from app.infrastructure.database import settings
from app.infrastructure.models import Usuario
from app.infrastructure.security import create_access_token, verify_password


def autenticar_usuario(db: Session, email: str, senha: str) -> dict:
    usuario = db.query(Usuario).filter(Usuario.email == email.lower().strip()).first()
    if not usuario or usuario.anonimizado or not verify_password(senha, usuario.senha_hash):
        raise UnauthorizedError("E-mail ou senha inválidos.")

    token = create_access_token(
        subject_id=usuario.id,
        perfil=usuario.perfil,
        email=usuario.email,
    )
    return {
        "accessToken": token,
        "tokenType": "Bearer",
        "expiresIn": settings.jwt_expires_in,
        "usuario": {
            "id": usuario.id,
            "nome": usuario.nome,
            "perfil": usuario.perfil,
        },
    }