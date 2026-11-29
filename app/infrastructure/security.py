from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from app.infrastructure.database import settings


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(subject_id: int, perfil: str, email: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(seconds=settings.jwt_expires_in)
    payload = {
        "sub": str(subject_id),
        "perfil": perfil,
        "email": email,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])