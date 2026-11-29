from decimal import Decimal
from sqlalchemy.orm import Session
from app.domain.enums import CanalPedido, PerfilUsuario, StatusPedido
from app.domain.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.domain.rules import calcular_descontos_em_ordem, round_money, validar_transicao_status
from app.infrastructure.models import (
    CampanhaPromocional,
    CupomDesconto,
    Estoque,
    ItemPedido,
    PagamentoTentativa,
    Pedido,
    Produto,
    Unidade,
    Usuario,
)
from app.infrastructure.payment_gateway_mock import PaymentGatewayMock

gateway_mock = PaymentGatewayMock()


def _serializar_pedido_criado(pedido: Pedido, tentativa: PagamentoTentativa | None = None) -> dict:
    pagamento_payload = None
    if tentativa:
        pagamento_payload = {
            "status": tentativa.status,
            "codigoTransacao": tentativa.codigo_transacao,
        }
    return {
        "pedidoId": pedido.id,
        "unidadeId": pedido.unidade_id,
        "canalPedido": pedido.canal_pedido,
        "status": pedido.status,
        "valorBruto": float(pedido.valor_bruto),
        "valorDesconto": float(pedido.valor_desconto),
        "valorFinal": float(pedido.valor_final),
        "pagamento": pagamento_payload,
        "criadoEm": pedido.criado_em.isoformat(),
    }


def criar_pedido(
    db: Session,
    usuario: Usuario,
    unidade_id: int,
    canal_pedido: CanalPedido,
    chave_idempotencia: str,
    itens_input: list[dict],
    forma_pagamento: str,
    codigo_cupom: str | None = None,
    resgatar_pontos: int = 0,
) -> dict:
    # RN07: Idempotência
    existente = db.query(Pedido).filter(Pedido.chave_idempotencia == chave_idempotencia).first()
    if existente:
        ultima_tentativa = (
            db.query(PagamentoTentativa)
            .filter(PagamentoTentativa.pedido_id == existente.id)
            .order_by(PagamentoTentativa.id.desc())
            .first()
        )
        return _serializar_pedido_criado(existente, ultima_tentativa)

    unidade = db.query(Unidade).filter(Unidade.id == unidade_id, Unidade.ativo.is_(True)).first()
    if not unidade:
        raise NotFoundError("Unidade ativa não encontrada.")

    if usuario.perfil == PerfilUsuario.ATENDENTE.value:
        from app.application.catalogo_estoque_service import validar_escopo_unidade
        validar_escopo_unidade(db, usuario, unidade_id)

    valor_bruto = Decimal("0.00")
    percentual_campanha = Decimal("0.00")
    itens_preparados: list[tuple[Produto, Estoque, int]] = []

    for idx, item in enumerate(itens_input):
        produto = db.query(Produto).filter(Produto.id == item["produtoId"], Produto.ativo.is_(True)).first()
        if not produto:
            raise NotFoundError(f"Produto {item['produtoId']} não encontrado ou inativo.")

        estoque = (
            db.query(Estoque)
            .filter(Estoque.unidade_id == unidade_id, Estoque.produto_id == produto.id)
            .first()
        )
        qtd = item["quantidade"]
        if not estoque or estoque.quantidade_disponivel < qtd:
            disponivel = estoque.quantidade_disponivel if estoque else 0
            raise ConflictError(
                "ESTOQUE_INSUFICIENTE",
                "Saldo insuficiente para atender a quantidade solicitada na unidade.",
                details=[
                    {
                        "field": f"itens[{idx}].quantidade",
                        "issue": f"Solicitado: {qtd}, disponível: {disponivel}",
                    }
                ],
            )

        subtotal = round_money(Decimal(str(produto.preco_base)) * Decimal(qtd))
        valor_bruto = round_money(valor_bruto + subtotal)

        campanha = (
            db.query(CampanhaPromocional)
            .filter(
                CampanhaPromocional.produto_id == produto.id,
                CampanhaPromocional.ativa.is_(True),
            )
            .first()
        )
        if campanha and Decimal(str(campanha.percentual_desconto)) > percentual_campanha:
            percentual_campanha = Decimal(str(campanha.percentual_desconto))

        itens_preparados.append((produto, estoque, qtd))

    # Cupom
    valor_cupom = Decimal("0.00")
    if codigo_cupom:
        cupom = (
            db.query(CupomDesconto)
            .filter(CupomDesconto.codigo == codigo_cupom.upper().strip(), CupomDesconto.ativo.is_(True))
            .first()
        )
        if cupom:
            valor_cupom = Decimal(str(cupom.valor_desconto))

    # Pontos
    pontos_aplicados = 0
    if resgatar_pontos > 0:
        if usuario.saldo_pontos < resgatar_pontos:
            raise ConflictError("SALDO_PONTOS_INSUFICIENTE", "Saldo de pontos insuficiente.")
        pontos_aplicados = resgatar_pontos

    valor_desconto, valor_final = calcular_descontos_em_ordem(
        valor_bruto=valor_bruto,
        percentual_campanha=percentual_campanha,
        valor_cupom=valor_cupom,
        pontos_resgatados=pontos_aplicados,
    )

    # Reserva de estoque e criação do pedido
    for _, estoque, qtd in itens_preparados:
        estoque.quantidade_disponivel -= qtd

    if pontos_aplicados > 0:
        usuario.saldo_pontos -= pontos_aplicados

    pedido = Pedido(
        unidade_id=unidade_id,
        cliente_id=usuario.id if usuario.perfil == PerfilUsuario.CLIENTE.value else None,
        atendente_id=usuario.id if usuario.perfil == PerfilUsuario.ATENDENTE.value else None,
        status=StatusPedido.AGUARDANDO_PAGAMENTO.value,
        valor_bruto=valor_bruto,
        valor_desconto=valor_desconto,
        valor_final=valor_final,
        canal_pedido=canal_pedido.value,
        chave_idempotencia=chave_idempotencia,
    )
    db.add(pedido)
    db.flush()

    for produto, _, qtd in itens_preparados:
        db.add(
            ItemPedido(
                pedido_id=pedido.id,
                produto_id=produto.id,
                quantidade=qtd,
                preco_unitario=produto.preco_base,
            )
        )

    # Aciona gateway simulado
    resultado_pay = gateway_mock.processar_cobranca(
        pedido_id=pedido.id,
        valor=valor_final,
        forma_pagamento=forma_pagamento,
        simular_resultado="APROVADO",
    )
    tentativa = PagamentoTentativa(
        pedido_id=pedido.id,
        tipo=forma_pagamento,
        status=resultado_pay["status"],
        valor=valor_final,
        codigo_transacao=resultado_pay["codigo_transacao"],
    )
    db.add(tentativa)

    if resultado_pay["status"] == "APROVADO":
        pedido.status = StatusPedido.RECEBIDO.value
    else:
        for _, estoque, qtd in itens_preparados:
            estoque.quantidade_disponivel += qtd

    db.commit()
    db.refresh(pedido)
    db.refresh(tentativa)
    return _serializar_pedido_criado(pedido, tentativa)


def listar_pedidos(
    db: Session,
    usuario: Usuario,
    canal_pedido: CanalPedido,
    page: int,
    limit: int,
    status: str | None = None,
    unidade_id: int | None = None,
) -> dict:
    query = db.query(Pedido).filter(Pedido.canal_pedido == canal_pedido.value)

    if usuario.perfil == PerfilUsuario.CLIENTE.value:
        query = query.filter(Pedido.cliente_id == usuario.id)
    elif usuario.perfil != PerfilUsuario.ADMIN.value:
        from app.infrastructure.models import UsuarioUnidade
        unidades_ids = [
            v.unidade_id for v in db.query(UsuarioUnidade).filter(UsuarioUnidade.usuario_id == usuario.id).all()
        ]
        query = query.filter(Pedido.unidade_id.in_(unidades_ids))

    if status:
        query = query.filter(Pedido.status == status.upper().strip())
    if unidade_id:
        query = query.filter(Pedido.unidade_id == unidade_id)

    total = query.count()
    items = query.order_by(Pedido.id.desc()).offset((page - 1) * limit).limit(limit).all()

    return {
        "page": page,
        "limit": limit,
        "total": total,
        "items": [
            {
                "pedidoId": p.id,
                "unidadeId": p.unidade_id,
                "canalPedido": p.canal_pedido,
                "status": p.status,
                "valorFinal": float(p.valor_final),
                "criadoEm": p.criado_em.isoformat(),
            }
            for p in items
        ],
    }


def atualizar_status_pedido(db: Session, usuario: Usuario, pedido_id: int, novo_status: StatusPedido) -> dict:
    pedido = db.query(Pedido).filter(Pedido.id == pedido_id).first()
    if not pedido:
        raise NotFoundError("Pedido não encontrado.")

    from app.application.catalogo_estoque_service import validar_escopo_unidade
    validar_escopo_unidade(db, usuario, pedido.unidade_id)

    atual = StatusPedido(pedido.status)
    if not validar_transicao_status(atual, novo_status):
        raise ConflictError(
            "TRANSICAO_STATUS_INVALIDA",
            f"Não é permitido alterar o status de {atual.value} para {novo_status.value}.",
        )

    pedido.status = novo_status.value
    db.commit()
    db.refresh(pedido)

    return {
        "pedidoId": pedido.id,
        "statusAnterior": atual.value,
        "statusAtual": pedido.status,
        "atualizadoEm": pedido.criado_em.isoformat(),
    }


def cancelar_pedido(db: Session, usuario: Usuario, pedido_id: int) -> dict:
    pedido = db.query(Pedido).filter(Pedido.id == pedido_id).first()
    if not pedido:
        raise NotFoundError("Pedido não encontrado.")

    if usuario.perfil == PerfilUsuario.CLIENTE.value and pedido.cliente_id != usuario.id:
        raise ForbiddenError("Cliente só pode cancelar o próprio pedido.")

    if usuario.perfil not in {PerfilUsuario.CLIENTE.value, PerfilUsuario.ADMIN.value}:
        from app.application.catalogo_estoque_service import validar_escopo_unidade
        validar_escopo_unidade(db, usuario, pedido.unidade_id)

    atual = StatusPedido(pedido.status)
    if not validar_transicao_status(atual, StatusPedido.CANCELADO):
        raise ConflictError(
            "CANCELAMENTO_NAO_PERMITIDO",
            f"Pedido no status {atual.value} não pode ser cancelado.",
        )

    # Devolve estoque
    for item in pedido.itens:
        estoque = (
            db.query(Estoque)
            .filter(Estoque.unidade_id == pedido.unidade_id, Estoque.produto_id == item.produto_id)
            .first()
        )
        if estoque:
            estoque.quantidade_disponivel += item.quantidade

    # Verifica se houve pagamento aprovado para estorno simulado
    pagamento_aprovado = (
        db.query(PagamentoTentativa)
        .filter(PagamentoTentativa.pedido_id == pedido.id, PagamentoTentativa.status == "APROVADO")
        .first()
    )
    estorno_info = None
    if pagamento_aprovado:
        estorno_info = gateway_mock.processar_estorno(pedido_id=pedido.id, valor=pedido.valor_final)

    pedido.status = StatusPedido.CANCELADO.value
    db.commit()

    return {
        "pedidoId": pedido.id,
        "status": pedido.status,
        "estoqueDevolvido": True,
        "estorno": estorno_info,
    }