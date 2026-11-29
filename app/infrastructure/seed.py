from decimal import Decimal
from sqlalchemy.orm import Session
from app.domain.enums import PerfilUsuario
from app.infrastructure.models import (
    CupomDesconto,
    Estoque,
    Produto,
    Unidade,
    Usuario,
    UsuarioUnidade,
)
from app.infrastructure.security import hash_password


def seed_database(db: Session) -> None:
    if db.query(Usuario).count() > 0:
        return

    admin = Usuario(
        nome="Admin Raizes",
        email="admin@raizesdonordeste.com.br",
        senha_hash=hash_password("Admin@123"),
        perfil=PerfilUsuario.ADMIN.value,
        saldo_pontos=0,
    )
    gerente = Usuario(
        nome="Gerente Recife",
        email="gerente@raizesdonordeste.com.br",
        senha_hash=hash_password("Gerente@123"),
        perfil=PerfilUsuario.GERENTE.value,
        saldo_pontos=0,
    )
    cliente = Usuario(
        nome="Karen Sabala",
        email="karen@raizesdonordeste.com.br",
        senha_hash=hash_password("SenhaSegura@123"),
        perfil=PerfilUsuario.CLIENTE.value,
        saldo_pontos=50,
    )
    db.add_all([admin, gerente, cliente])
    db.flush()

    u1 = Unidade(codigo_unidade="REC-01", nome="Raízes do Nordeste - Recife Centro", cidade="Recife", ativo=True)
    u2 = Unidade(codigo_unidade="FOR-01", nome="Raízes do Nordeste - Fortaleza Aldeota", cidade="Fortaleza", ativo=True)
    db.add_all([u1, u2])
    db.flush()

    db.add(UsuarioUnidade(usuario_id=gerente.id, unidade_id=u1.id))

    p1 = Produto(nome="Cuscuz Recheado com Charque", categoria="PRATOS_QUENTES", preco_base=Decimal("24.90"), ativo=True)
    p2 = Produto(nome="Tapioca de Coco com Queijo Coalho", categoria="TAPIOCAS", preco_base=Decimal("16.50"), ativo=True)
    db.add_all([p1, p2])
    db.flush()

    db.add_all([
        Estoque(unidade_id=u1.id, produto_id=p1.id, quantidade_disponivel=18),
        Estoque(unidade_id=u1.id, produto_id=p2.id, quantidade_disponivel=25),
        Estoque(unidade_id=u2.id, produto_id=p1.id, quantidade_disponivel=10),
    ])

    db.add(CupomDesconto(codigo="NORDESTE10", valor_desconto=Decimal("5.00"), ativo=True))
    db.commit()