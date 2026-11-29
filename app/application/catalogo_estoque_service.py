from decimal import Decimal
from sqlalchemy.orm import Session
from app.domain.enums import PerfilUsuario, TipoMovimentacaoEstoque
from app.domain.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.infrastructure.models import Estoque, Produto, Unidade, Usuario, UsuarioUnidade


def validar_escopo_unidade(db: Session, usuario: Usuario, unidade_id: int) -> None:
    if usuario.perfil == PerfilUsuario.ADMIN.value:
        return
    if usuario.perfil in {
        PerfilUsuario.GERENTE.value,
        PerfilUsuario.ATENDENTE.value,
        PerfilUsuario.COZINHA.value,
    }:
        vinculo = (
            db.query(UsuarioUnidade)
            .filter(
                UsuarioUnidade.usuario_id == usuario.id,
                UsuarioUnidade.unidade_id == unidade_id,
            )
            .first()
        )
        if not vinculo:
            raise ForbiddenError("Usuário não possui vínculo autorizado com esta unidade.")


def listar_unidades(db: Session, page: int, limit: int, cidade: str | None = None) -> dict:
    query = db.query(Unidade).filter(Unidade.ativo.is_(True))
    if cidade:
        query = query.filter(Unidade.cidade.ilike(f"%{cidade.strip()}%"))

    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    return {
        "page": page,
        "limit": limit,
        "total": total,
        "items": [
            {
                "id": u.id,
                "codigoUnidade": u.codigo_unidade,
                "nome": u.nome,
                "cidade": u.cidade,
                "ativo": u.ativo,
            }
            for u in items
        ],
    }


def consultar_cardapio_unidade(
    db: Session,
    usuario: Usuario,
    unidade_id: int,
    page: int,
    limit: int,
    categoria: str | None = None,
) -> dict:
    unidade = db.query(Unidade).filter(Unidade.id == unidade_id).first()
    if not unidade:
        raise NotFoundError("Unidade não encontrada.")

    validar_escopo_unidade(db, usuario, unidade_id)

    query = (
        db.query(Produto, Estoque)
        .join(Estoque, (Estoque.produto_id == Produto.id) & (Estoque.unidade_id == unidade_id))
        .filter(Produto.ativo.is_(True))
    )
    if categoria:
        query = query.filter(Produto.categoria == categoria.upper().strip())

    total = query.count()
    rows = query.offset((page - 1) * limit).limit(limit).all()

    return {
        "unidadeId": unidade_id,
        "page": page,
        "limit": limit,
        "total": total,
        "items": [
            {
                "produtoId": prod.id,
                "nome": prod.nome,
                "categoria": prod.categoria,
                "precoBase": float(prod.preco_base),
                "quantidadeDisponivel": est.quantidade_disponivel,
                "disponivel": est.quantidade_disponivel > 0,
            }
            for prod, est in rows
        ],
    }


def cadastrar_produto(db: Session, nome: str, categoria: str, preco_base: Decimal, ativo: bool) -> Produto:
    produto = Produto(
        nome=nome,
        categoria=categoria.upper().strip(),
        preco_base=preco_base,
        ativo=ativo,
    )
    db.add(produto)
    db.commit()
    db.refresh(produto)
    return produto


def movimentar_estoque(
    db: Session,
    usuario: Usuario,
    unidade_id: int,
    produto_id: int,
    tipo: TipoMovimentacaoEstoque,
    quantidade: int,
) -> dict:
    unidade = db.query(Unidade).filter(Unidade.id == unidade_id).first()
    if not unidade:
        raise NotFoundError("Unidade não encontrada.")

    validar_escopo_unidade(db, usuario, unidade_id)

    produto = db.query(Produto).filter(Produto.id == produto_id).first()
    if not produto:
        raise NotFoundError("Produto não encontrado.")

    estoque = (
        db.query(Estoque)
        .filter(Estoque.unidade_id == unidade_id, Estoque.produto_id == produto_id)
        .first()
    )
    if not estoque:
        estoque = Estoque(unidade_id=unidade_id, produto_id=produto_id, quantidade_disponivel=0)
        db.add(estoque)
        db.flush()

    if tipo == TipoMovimentacaoEstoque.ENTRADA:
        estoque.quantidade_disponivel += quantidade
    elif tipo == TipoMovimentacaoEstoque.SAIDA:
        if estoque.quantidade_disponivel < quantidade:
            raise ConflictError(
                "ESTOQUE_INSUFICIENTE",
                "Saldo insuficiente para saída na unidade.",
                details=[{"field": "quantidade", "issue": f"Solicitado: {quantidade}, disponível: {estoque.quantidade_disponivel}"}],
            )
        estoque.quantidade_disponivel -= quantidade
    else:
        raise ConflictError("MOVIMENTACAO_INVALIDA", "Tipo de movimentação não suportado nesta rota.")

    db.commit()
    db.refresh(estoque)
    return {
        "unidadeId": unidade_id,
        "produtoId": produto_id,
        "quantidadeDisponivel": estoque.quantidade_disponivel,
        "tipoMovimentacao": tipo.value,
        "quantidadeMovimentada": quantidade,
    }