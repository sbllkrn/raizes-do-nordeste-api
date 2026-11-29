from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session
from app.domain.enums import PerfilUsuario
from app.domain.exceptions import ForbiddenError, UnauthorizedError
from app.infrastructure.database import get_db
from app.infrastructure.models import Usuario
from app.infrastructure.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_request_id(x_request_id: str | None = Header(default=None, alias="X-Request-ID")) -> str:
    import uuid
    return x_request_id or f"req-{uuid.uuid4()}"


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Usuario:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Token JWT ausente ou malformado.")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise UnauthorizedError("Token JWT inválido ou expirado.")

    usuario = db.query(Usuario).filter(Usuario.id == user_id).first()
    if not usuario or usuario.anonimizado:
        raise UnauthorizedError("Usuário não encontrado ou inativo.")

    request.state.user_id = usuario.id
    return usuario


def require_roles(*allowed_roles: PerfilUsuario):
    allowed_values = {role.value for role in allowed_roles}

    def _checker(usuario: Usuario = Depends(get_current_user)) -> Usuario:
        if usuario.perfil not in allowed_values:
            raise ForbiddenError("Perfil sem permissão para executar esta operação.")
        return usuario

    return _checker