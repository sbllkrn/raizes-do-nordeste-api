from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.schemas import LoginRequest
from app.application.auth_service import autenticar_usuario
from app.infrastructure.database import get_db

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return autenticar_usuario(db=db, email=payload.email, senha=payload.senha)