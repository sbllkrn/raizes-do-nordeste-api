from contextlib import asynccontextmanager
import logging
import time
import uuid
from fastapi import FastAPI, Request
from app.api.error_handlers import register_error_handlers
from app.api.routes import auth, estoque, fidelidade, pagamentos, pedidos, produtos, unidades, usuarios
from app.infrastructure.database import Base, SessionLocal, engine, settings
from app.infrastructure.seed import seed_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("audit.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
audit_logger = logging.getLogger("raizes.audit")


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API REST do Sistema Raízes do Nordeste (MVP Back-End).",
    lifespan=lifespan,
)


@app.middleware("http")
async def add_request_id_and_audit_log(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or f"req-{uuid.uuid4()}"
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = req_id

    user_id = getattr(request.state, "user_id", "anonimo")
    audit_logger.info(
        f"requestId={req_id} | userId={user_id} | method={request.method} | path={request.url.path} | status={response.status_code} | durationMs={elapsed_ms}"
    )
    return response


register_error_handlers(app)

app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(unidades.router)
app.include_router(produtos.router)
app.include_router(estoque.router)
app.include_router(pedidos.router)
app.include_router(pagamentos.router)
app.include_router(fidelidade.router)