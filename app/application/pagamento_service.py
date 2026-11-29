from sqlalchemy.orm import Session
from app.domain.enums import FormaPagamento, StatusPedido
from app.domain.exceptions import NotFoundError
from app.infrastructure.models import PagamentoTentativa, Pedido
from app.infrastructure.payment_gateway_mock import PaymentGatewayMock

gateway_mock = PaymentGatewayMock()


def simular_pagamento(
    db: Session,
    pedido_id: int,
    forma_pagamento: FormaPagamento,
    simular_resultado: str = "APROVADO",
) -> dict:
    pedido = db.query(Pedido).filter(Pedido.id == pedido_id).first()
    if not pedido:
        raise NotFoundError("Pedido não encontrado.")

    resultado = gateway_mock.processar_cobranca(
        pedido_id=pedido.id,
        valor=pedido.valor_final,
        forma_pagamento=forma_pagamento.value,
        simular_resultado=simular_resultado,
    )

    tentativa = PagamentoTentativa(
        pedido_id=pedido.id,
        tipo=forma_pagamento.value,
        status=resultado["status"],
        valor=pedido.valor_final,
        codigo_transacao=resultado["codigo_transacao"],
    )
    db.add(tentativa)

    if resultado["status"] == "APROVADO" and pedido.status == StatusPedido.AGUARDANDO_PAGAMENTO.value:
        pedido.status = StatusPedido.RECEBIDO.value

    db.commit()
    db.refresh(tentativa)
    db.refresh(pedido)

    return {
        "tentativaId": tentativa.id,
        "pedidoId": pedido.id,
        "statusPagamento": tentativa.status,
        "statusPedido": pedido.status,
        "motivo": resultado["motivo"],
    }