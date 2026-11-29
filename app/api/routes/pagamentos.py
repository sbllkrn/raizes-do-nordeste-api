from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.api.schemas import SimularPagamentoRequest
from app.application.pagamento_service import simular_pagamento
from app.infrastructure.database import get_db
from app.infrastructure.models import Usuario

router = APIRouter(prefix="/pagamentos", tags=["Pagamentos (Mock)"])


@router.post("/simular")
def post_simular_pagamento(
    payload: SimularPagamentoRequest,
    _: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return simular_pagamento(
        db=db,
        pedido_id=payload.pedidoId,
        forma_pagamento=payload.formaPagamento,
        simular_resultado=payload.simularResultado,
    )