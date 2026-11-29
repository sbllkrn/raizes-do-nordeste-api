from datetime import datetime, timezone
import uuid
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.domain.exceptions import DomainError


def _resolve_request_id(request: Request) -> str:
    return request.headers.get("X-Request-ID") or f"req-{uuid.uuid4()}"


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError):
        req_id = _resolve_request_id(request)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.error,
                "message": exc.message,
                "details": exc.details,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "path": str(request.url.path),
                "requestId": req_id,
            },
            headers={"X-Request-ID": req_id},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        req_id = _resolve_request_id(request)
        details = [
            {
                "field": ".".join(str(loc) for loc in err.get("loc", []) if loc != "body"),
                "issue": err.get("msg", "Valor inválido"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "error": "ERRO_VALIDACAO",
                "message": "Dados de entrada inválidos ou ausentes.",
                "details": details,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "path": str(request.url.path),
                "requestId": req_id,
            },
            headers={"X-Request-ID": req_id},
        )