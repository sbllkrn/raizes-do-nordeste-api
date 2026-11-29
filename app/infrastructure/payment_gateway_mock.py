from decimal import Decimal
import uuid
from app.domain.exceptions import GatewayUnavailableError


class PaymentGatewayMock:
    def processar_cobranca(
        self,
        pedido_id: int,
        valor: Decimal,
        forma_pagamento: str,
        simular_resultado: str | None = None,
    ) -> dict:
        resultado = (simular_resultado or "APROVADO").upper()
        if resultado == "INDISPONIVEL":
            raise GatewayUnavailableError(
                "Simulação de indisponibilidade temporária do gateway de pagamento."
            )
        if resultado == "RECUSADO":
            return {
                "status": "RECUSADO",
                "codigo_transacao": None,
                "motivo": "Transação recusada pelo emissor simulado",
            }
        return {
            "status": "APROVADO",
            "codigo_transacao": f"MOCK-TX-{uuid.uuid4().hex[:8].upper()}",
            "motivo": "Pagamento aprovado pelo gateway simulado",
        }

    def processar_estorno(self, pedido_id: int, valor: Decimal) -> dict:
        return {
            "realizado": True,
            "status": "ESTORNADO_MOCK",
            "codigo_estorno": f"MOCK-EST-{uuid.uuid4().hex[:8].upper()}",
            "valor": str(valor),
        }