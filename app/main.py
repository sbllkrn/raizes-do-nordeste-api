from contextlib import asynccontextmanager
import uuid
from fastapi import FastAPI, Request
from app.api.error_handlers import register_error_handlers
from app.api.routes import auth, estoque, fidelidade, pagamentos, pedidos, produtos, unidades, usuarios
from app.infrastructure.database import Base, SessionLocal, engine, settings
from app.infrastructure.seed import seed_database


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
async def add_request_id_header(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or f"req-{uuid.uuid4()}"
    response = await call_next(request)
    response.headers["X-Request-ID"] = req_id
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