import logging
import secrets
from datetime import datetime, timedelta, timezone

from flask import current_app
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.usuario import Usuario
from app.models.usuario_sessao import UsuarioSessao


logger = logging.getLogger(__name__)


class SessaoAtivaError(Exception):
    """Usuário já possui uma sessão ativa em outro dispositivo."""


class SessaoNaoRegistradaError(Exception):
    """Não foi possível gravar a sessão no banco de dados."""


def _agora():
    return datetime.now(timezone.utc)


def _limite_abandono():
    segundos = int(current_app.config.get("SESSION_STALE_SECONDS", 150))

    return _agora() - timedelta(seconds=segundos)


def _segundos_inatividade():
    return int(current_app.config.get("SESSION_IDLE_SECONDS", 7200))


def _restante(linha, agora):
    """
    Segundos restantes até a sessão expirar por inatividade.
    """

    referencia = _com_fuso(linha.ultima_atividade_em)

    if referencia is None:
        referencia = _com_fuso(linha.ultimo_acesso_em) or agora

    restante = _segundos_inatividade() - (agora - referencia).total_seconds()

    return max(0, int(restante))


def _com_fuso(valor):
    if valor is None:
        return None

    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)

    return valor


def _iso(valor):
    valor = _com_fuso(valor)

    return valor.isoformat() if valor else None


def _buscar(usuario_id, para_atualizar=False):
    consulta = select(UsuarioSessao).where(
        UsuarioSessao.usuario_id == usuario_id
    )

    if para_atualizar:
        consulta = consulta.with_for_update()

    return db.session.execute(consulta).scalar_one_or_none()


def validar_sessao(usuario_id, token):
    """
    Confere, direto no banco, se o token informado é o da sessão ativa
    do usuário. Qualquer divergência invalida a sessão.
    """

    if not token:
        return False

    token_banco = db.session.execute(
        select(UsuarioSessao.token).where(
            UsuarioSessao.usuario_id == usuario_id
        )
    ).scalar_one_or_none()

    return token_banco is not None and token_banco == token


def verificar_atividade(usuario_id, token, renovar=False):
    """
    Confere a validade da sessão (token + inatividade).

    Quando `renovar` é True e a sessão continua válida, atualiza a
    marca de última atividade — respeitando SESSION_ACTIVITY_THROTTLE
    para não gravar a cada requisição. O heartbeat automático NÃO deve
    renovar, senão a sessão nunca expiraria por inatividade.

    Retorna True se a sessão continua válida; False caso contrário.
    """

    linha = _buscar(usuario_id)

    if linha is None or linha.token != token:
        return False

    agora = _agora()

    if _restante(linha, agora) <= 0:
        return False

    if renovar:
        throttle = int(
            current_app.config.get("SESSION_ACTIVITY_THROTTLE", 30)
        )
        referencia = _com_fuso(linha.ultima_atividade_em) or agora

        if (agora - referencia).total_seconds() >= throttle:
            linha.ultima_atividade_em = agora
            db.session.commit()

    return True


def estado_sessao(usuario_id, token):
    """
    Devolve o tempo restante da sessão (sem renovar nada), ou None
    quando a sessão não é mais válida.
    """

    linha = _buscar(usuario_id)

    if linha is None or linha.token != token:
        return None

    agora = _agora()

    return {
        "limite_segundos": _segundos_inatividade(),
        "expira_em_segundos": _restante(linha, agora)
    }


def registrar_sessao(usuario_id, ip=None, user_agent=None):
    """
    Registra a sessão única do usuário e devolve o token.

    Bloqueia quando já existe uma sessão ativa (heartbeat recente).
    Confirma, logo após gravar, que a linha persistiu no banco.
    """

    token = secrets.token_urlsafe(32)
    agora = _agora()

    try:
        linha = _buscar(usuario_id, para_atualizar=True)

        if linha is None:
            db.session.add(UsuarioSessao(
                usuario_id=usuario_id,
                token=token,
                ip=ip,
                user_agent=user_agent
            ))

        else:
            visto = _com_fuso(linha.ultimo_acesso_em)

            if visto is not None and visto >= _limite_abandono():
                db.session.rollback()

                raise SessaoAtivaError(
                    "Este usuário já está conectado em outro dispositivo. "
                    "Encerre a sessão anterior ou aguarde alguns minutos "
                    "e tente novamente."
                )

            linha.token = token
            linha.criado_em = agora
            linha.ultimo_acesso_em = agora
            linha.ultima_atividade_em = agora
            linha.ip = ip
            linha.user_agent = user_agent

        db.session.commit()

    except SessaoAtivaError:
        raise

    except IntegrityError:
        db.session.rollback()

        raise SessaoAtivaError(
            "Este usuário já está conectado em outro dispositivo. "
            "Encerre a sessão anterior e tente novamente."
        )

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao registrar a sessão do usuário.")

        raise SessaoNaoRegistradaError(
            "Não foi possível registrar a sessão no banco de dados. "
            "Tente novamente."
        )

    # Confirma que a sessão realmente foi gravada no banco.
    if not validar_sessao(usuario_id, token):
        raise SessaoNaoRegistradaError(
            "Não foi possível confirmar a sessão no banco de dados. "
            "Tente novamente."
        )

    return token


def atualizar_ultimo_acesso(usuario_id, token):
    """
    Renova o heartbeat da sessão (navegador aberto) SEM renovar a
    atividade. Devolve o tempo restante da sessão, ou None quando o
    token não corresponde mais à sessão ativa.
    """

    linha = _buscar(usuario_id)

    if linha is None or linha.token != token:
        return None

    agora = _agora()
    linha.ultimo_acesso_em = agora
    db.session.commit()

    return {
        "limite_segundos": _segundos_inatividade(),
        "expira_em_segundos": _restante(linha, agora)
    }


def encerrar_sessao(usuario_id, token=None):
    """
    Remove a sessão ativa do usuário (logout).
    """

    linha = _buscar(usuario_id)

    if linha is None:
        return False

    if token is not None and linha.token != token:
        return False

    db.session.delete(linha)
    db.session.commit()

    return True


def listar_sessoes():
    """
    Lista as sessões registradas com os dados do usuário e um indicador
    de atividade (heartbeat recente).
    """

    limite = _limite_abandono()

    linhas = db.session.execute(
        select(UsuarioSessao, Usuario)
        .join(Usuario, Usuario.id == UsuarioSessao.usuario_id)
        .order_by(UsuarioSessao.ultimo_acesso_em.desc())
    ).all()

    sessoes = []

    for sessao, usuario in linhas:
        visto = _com_fuso(sessao.ultimo_acesso_em)

        sessoes.append({
            "usuario_id": sessao.usuario_id,
            "login": usuario.login_ad,
            "nome": usuario.nome,
            "ip": sessao.ip,
            "user_agent": sessao.user_agent,
            "criado_em": _iso(sessao.criado_em),
            "ultimo_acesso_em": _iso(visto),
            "ativa": visto is not None and visto >= limite
        })

    return sessoes
