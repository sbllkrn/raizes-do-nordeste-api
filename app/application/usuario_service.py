from sqlalchemy.orm import Session
from app.domain.enums import PerfilUsuario
from app.domain.exceptions import ConflictError, NotFoundError
from app.infrastructure.models import ConsentimentoLgpd, Usuario


def criar_usuario(
    db: Session,
    nome: str,
    email: str,
    senha: str,
    telefone: str | None = None,
    cpf: str | None = None,
    consentimento_fidelidade: bool = False,
    versao_termo_legal: str = "v1.0",
    perfil: PerfilUsuario = PerfilUsuario.CLIENTE,
) -> Usuario:
    from app.infrastructure.security import hash_password

    email_normalizado = email.lower().strip()
    existente = db.query(Usuario).filter(Usuario.email == email_normalizado).first()
    if existente:
        raise ConflictError("EMAIL_DUPLICADO", "Já existe um usuário cadastrado com este e-mail.")

    usuario = Usuario(
        nome=nome,
        email=email_normalizado,
        senha_hash=hash_password(senha),
        perfil=perfil.value,
        saldo_pontos=0,
        telefone=telefone,
        cpf=cpf,
        anonimizado=False,
    )
    db.add(usuario)
    db.flush()

    db.add(
        ConsentimentoLgpd(
            usuario_id=usuario.id,
            finalidade="TERMO_LEGAL",
            versao_documento=versao_termo_legal,
            concedido=True,
        )
    )
    db.add(
        ConsentimentoLgpd(
            usuario_id=usuario.id,
            finalidade="FIDELIDADE",
            versao_documento=versao_termo_legal,
            concedido=consentimento_fidelidade,
        )
    )
    db.commit()
    db.refresh(usuario)
    return usuario


def obter_perfil_usuario(db: Session, usuario_id: int) -> dict:
    usuario = db.query(Usuario).filter(Usuario.id == usuario_id).first()
    if not usuario:
        raise NotFoundError("Usuário não encontrado.")

    ultimo_fidelidade = (
        db.query(ConsentimentoLgpd)
        .filter(
            ConsentimentoLgpd.usuario_id == usuario.id,
            ConsentimentoLgpd.finalidade == "FIDELIDADE",
        )
        .order_by(ConsentimentoLgpd.id.desc())
        .first()
    )
    consentimento_ativo = bool(ultimo_fidelidade and ultimo_fidelidade.concedido)

    return {
        "id": usuario.id,
        "nome": "Usuário Anonimizado" if usuario.anonimizado else usuario.nome,
        "email": None if usuario.anonimizado else usuario.email,
        "perfil": usuario.perfil,
        "saldoPontos": usuario.saldo_pontos,
        "consentimentoFidelidadeAtivo": consentimento_ativo,
        "anonimizado": usuario.anonimizado,
    }