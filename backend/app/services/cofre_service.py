from sqlalchemy import select

from app.extensions import db
from app.models.cofre_senha import CofreSenha
from app.services.cofre_cripto import cifrar, decifrar


def _texto(valor):
    if valor is None:
        return None

    return str(valor).strip()


def _serializar(senha, incluir_segredo=False):
    dados = {
        "id": senha.id,
        "titulo": senha.titulo,
        "ip": senha.ip,
        "usuario_acesso": senha.usuario_acesso,
        "observacao": senha.observacao,
        "criado_em": (
            senha.criado_em.isoformat() if senha.criado_em else None
        ),
        "atualizado_em": (
            senha.atualizado_em.isoformat()
            if senha.atualizado_em
            else None
        )
    }

    if incluir_segredo:
        dados["senha"] = decifrar(senha.senha_cifrada)

    return dados


def _buscar_do_usuario(usuario_id, senha_id):
    return db.session.execute(
        select(CofreSenha).where(
            CofreSenha.id == senha_id,
            CofreSenha.usuario_id == usuario_id
        )
    ).scalar_one_or_none()


def listar_senhas(usuario_id):
    """Lista as credenciais do usuário, sem expor as senhas."""

    registros = db.session.execute(
        select(CofreSenha)
        .where(CofreSenha.usuario_id == usuario_id)
        .order_by(CofreSenha.titulo.asc(), CofreSenha.id.asc())
    ).scalars().all()

    return [_serializar(registro) for registro in registros]


def obter_senha(usuario_id, senha_id):
    """Retorna a credencial com a senha decifrada."""

    senha = _buscar_do_usuario(usuario_id, senha_id)

    if senha is None:
        raise ValueError("Credencial não encontrada.")

    return _serializar(senha, incluir_segredo=True)


def criar_senha(usuario_id, dados):
    titulo = _texto(dados.get("titulo"))
    segredo = _texto(dados.get("senha"))

    if not titulo:
        raise ValueError("Informe um título para a credencial.")

    if not segredo:
        raise ValueError("Informe a senha da credencial.")

    senha = CofreSenha(
        usuario_id=usuario_id,
        titulo=titulo,
        ip=_texto(dados.get("ip")),
        usuario_acesso=_texto(dados.get("usuario_acesso")),
        senha_cifrada=cifrar(segredo),
        observacao=_texto(dados.get("observacao"))
    )

    db.session.add(senha)
    db.session.commit()

    return _serializar(senha)


def atualizar_senha(usuario_id, senha_id, dados):
    senha = _buscar_do_usuario(usuario_id, senha_id)

    if senha is None:
        raise ValueError("Credencial não encontrada.")

    titulo = _texto(dados.get("titulo"))

    if not titulo:
        raise ValueError("Informe um título para a credencial.")

    senha.titulo = titulo
    senha.ip = _texto(dados.get("ip"))
    senha.usuario_acesso = _texto(dados.get("usuario_acesso"))
    senha.observacao = _texto(dados.get("observacao"))

    # Só troca a senha quando um novo valor é informado.
    segredo = _texto(dados.get("senha"))

    if segredo:
        senha.senha_cifrada = cifrar(segredo)

    db.session.commit()

    return _serializar(senha)


def remover_senha(usuario_id, senha_id):
    senha = _buscar_do_usuario(usuario_id, senha_id)

    if senha is None:
        raise ValueError("Credencial não encontrada.")

    db.session.delete(senha)
    db.session.commit()
