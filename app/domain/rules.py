from decimal import Decimal, ROUND_HALF_UP
from app.domain.enums import StatusPedido

TRANSICOES_PERMITIDAS: dict[StatusPedido, set[StatusPedido]] = {
    StatusPedido.AGUARDANDO_PAGAMENTO: {StatusPedido.RECEBIDO, StatusPedido.CANCELADO},
    StatusPedido.RECEBIDO: {StatusPedido.EM_PREPARACAO, StatusPedido.CANCELADO},
    StatusPedido.EM_PREPARACAO: {StatusPedido.PRONTO, StatusPedido.CANCELADO},
    StatusPedido.PRONTO: {StatusPedido.ENTREGUE},
    StatusPedido.ENTREGUE: set(),
    StatusPedido.CANCELADO: set(),
}


def validar_transicao_status(atual: StatusPedido, proximo: StatusPedido) -> bool:
    return proximo in TRANSICOES_PERMITIDAS.get(atual, set())


def round_money(valor: Decimal) -> Decimal:
    return valor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calcular_descontos_em_ordem(
    valor_bruto: Decimal,
    percentual_campanha: Decimal = Decimal("0.00"),
    valor_cupom: Decimal = Decimal("0.00"),
    pontos_resgatados: int = 0,
    valor_por_ponto: Decimal = Decimal("0.10"),
) -> tuple[Decimal, Decimal]:
    """
    Aplica descontos na ordem RN04:
    1) campanha promocional
    2) cupom de desconto
    3) resgate de pontos de fidelidade
    """
    restante = round_money(valor_bruto)
    desconto_total = Decimal("0.00")

    # 1. Campanha promocional
    if percentual_campanha > 0:
        desc_camp = round_money(restante * (percentual_campanha / Decimal("100")))
        desc_camp = min(desc_camp, restante)
        restante = round_money(restante - desc_camp)
        desconto_total = round_money(desconto_total + desc_camp)

    # 2. Cupom de desconto
    if valor_cupom > 0 and restante > 0:
        desc_cup = min(round_money(valor_cupom), restante)
        restante = round_money(restante - desc_cup)
        desconto_total = round_money(desconto_total + desc_cup)

    # 3. Pontos de fidelidade
    if pontos_resgatados > 0 and restante > 0:
        desc_pts = round_money(Decimal(pontos_resgatados) * valor_por_ponto)
        desc_pts = min(desc_pts, restante)
        restante = round_money(restante - desc_pts)
        desconto_total = round_money(desconto_total + desc_pts)

    return desconto_total, restante