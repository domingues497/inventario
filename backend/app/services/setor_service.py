import logging

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Setor


logger = logging.getLogger(__name__)


class SetorServiceError(Exception):
    """Erro controlado nas operações do catálogo global de setores."""


def listar_setores(apenas_ativos=False):
    """
    Lista os setores globais.

    Por padrão, retorna ativos e inativos.
    """

    consulta = select(Setor).order_by(
        Setor.nome.asc(),
        Setor.id.asc()
    )

    if apenas_ativos:
        consulta = consulta.where(Setor.ativo.is_(True))

    return db.session.execute(consulta).scalars().all()


def obter_setor(setor_id):
    """Obtém um setor pelo identificador."""

    setor = db.session.get(Setor, setor_id)

    if setor is None:
        raise SetorServiceError("Setor não encontrado.")

    return setor


def criar_setor(codigo, nome):
    """Cria um novo setor no catálogo global."""

    codigo = (codigo or "").strip().upper()
    nome = (nome or "").strip()

    if not codigo:
        raise SetorServiceError("O código do setor é obrigatório.")

    if len(codigo) > 30:
        raise SetorServiceError(
            "O código deve possuir no máximo 30 caracteres."
        )

    if not nome:
        raise SetorServiceError("O nome do setor é obrigatório.")

    if len(nome) > 100:
        raise SetorServiceError(
            "O nome deve possuir no máximo 100 caracteres."
        )

    if codigo == "GERAL":
        raise SetorServiceError(
            "O código GERAL é reservado para o setor padrão do sistema."
        )

    try:
        existente = db.session.execute(
            select(Setor).where(Setor.codigo == codigo)
        ).scalar_one_or_none()

        if existente is not None:
            raise SetorServiceError(
                "Já existe um setor cadastrado com esse código."
            )

        setor = Setor(
            codigo=codigo,
            nome=nome,
            ativo=True
        )

        db.session.add(setor)
        db.session.commit()

        return setor

    except SetorServiceError:
        db.session.rollback()
        raise

    except IntegrityError:
        db.session.rollback()
        raise SetorServiceError(
            "Já existe um setor cadastrado com esse código."
        )

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao criar setor.")

        raise SetorServiceError(
            "Não foi possível criar o setor."
        )


def editar_setor(setor_id, codigo=None, nome=None):
    """
    Edita o código e/ou nome de um setor.

    O código GERAL é reservado e não pode ser alterado.
    Setores associados a inventários podem ser editados,
    preservando o histórico das associações.
    """

    try:
        setor = db.session.execute(
            select(Setor)
            .where(Setor.id == setor_id)
            .with_for_update()
        ).scalar_one_or_none()

        if setor is None:
            raise SetorServiceError("Setor não encontrado.")

        if codigo is not None:
            novo_codigo = codigo.strip().upper()

            if not novo_codigo:
                raise SetorServiceError(
                    "O código do setor não pode ficar vazio."
                )

            if len(novo_codigo) > 30:
                raise SetorServiceError(
                    "O código deve possuir no máximo 30 caracteres."
                )

            if setor.codigo == "GERAL" and novo_codigo != "GERAL":
                raise SetorServiceError(
                    "O código do setor GERAL não pode ser alterado."
                )

            if setor.codigo != "GERAL" and novo_codigo == "GERAL":
                raise SetorServiceError(
                    "O código GERAL é reservado para o setor padrão."
                )

            duplicado = db.session.execute(
                select(Setor).where(
                    Setor.codigo == novo_codigo,
                    Setor.id != setor.id
                )
            ).scalar_one_or_none()

            if duplicado is not None:
                raise SetorServiceError(
                    "Já existe outro setor com esse código."
                )

            setor.codigo = novo_codigo

        if nome is not None:
            novo_nome = nome.strip()

            if not novo_nome:
                raise SetorServiceError(
                    "O nome do setor não pode ficar vazio."
                )

            if len(novo_nome) > 100:
                raise SetorServiceError(
                    "O nome deve possuir no máximo 100 caracteres."
                )

            setor.nome = novo_nome

        db.session.commit()

        return setor

    except SetorServiceError:
        db.session.rollback()
        raise

    except IntegrityError:
        db.session.rollback()
        raise SetorServiceError(
            "Já existe um setor cadastrado com esse código."
        )

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao editar setor %s.",
            setor_id
        )

        raise SetorServiceError(
            "Não foi possível editar o setor."
        )


def alterar_status_setor(setor_id, ativo):
    """
    Ativa ou desativa um setor global.

    O setor GERAL não pode ser desativado.
    A desativação não exclui associações históricas.
    """

    if not isinstance(ativo, bool):
        raise SetorServiceError(
            "O status deve ser informado como verdadeiro ou falso."
        )

    try:
        setor = db.session.execute(
            select(Setor)
            .where(Setor.id == setor_id)
            .with_for_update()
        ).scalar_one_or_none()

        if setor is None:
            raise SetorServiceError("Setor não encontrado.")

        if setor.codigo == "GERAL" and not ativo:
            raise SetorServiceError(
                "O setor GERAL não pode ser desativado."
            )

        setor.ativo = ativo

        db.session.commit()

        return setor

    except SetorServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao alterar status do setor %s.",
            setor_id
        )

        raise SetorServiceError(
            "Não foi possível alterar o status do setor."
        )
