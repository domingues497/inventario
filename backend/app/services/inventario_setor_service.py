import logging

from sqlalchemy import select

from app.extensions import db
from app.models import Inventario, Setor, InventarioSetor


logger = logging.getLogger(__name__)


class InventarioSetorServiceError(Exception):
    """Erro controlado nas operações de associação de setores."""


def listar_setores_inventario(inventario_id):
    """Lista os setores associados a um inventário."""

    inventario = db.session.get(Inventario, inventario_id)

    if inventario is None:
        raise InventarioSetorServiceError(
            "Inventário não encontrado."
        )

    resultado = db.session.execute(
        select(InventarioSetor, Setor)
        .join(
            Setor,
            Setor.id == InventarioSetor.setor_id
        )
        .where(
            InventarioSetor.inventario_id == inventario_id
        )
        .order_by(Setor.nome.asc())
    ).all()

    return [
        {
            "id": setor.id,
            "codigo": setor.codigo,
            "nome": setor.nome,
            "ativo": associacao.ativo,
            "setor_ativo": setor.ativo,
            "associado_em": associacao.criado_em.isoformat()
            if associacao.criado_em else None
        }
        for associacao, setor in resultado
    ]


def associar_setores(inventario_id, setor_ids):
    """
    Associa ou reativa setores em um inventário RASCUNHO.

    Preserva registros existentes e impede associações duplicadas.
    """

    try:
        inventario = db.session.execute(
            select(Inventario)
            .where(Inventario.id == inventario_id)
            .with_for_update()
        ).scalar_one_or_none()

        if inventario is None:
            raise InventarioSetorServiceError(
                "Inventário não encontrado."
            )

        if inventario.status != "RASCUNHO":
            raise InventarioSetorServiceError(
                "Somente inventários em RASCUNHO podem ter setores alterados."
            )

        if not isinstance(setor_ids, list) or not setor_ids:
            raise InventarioSetorServiceError(
                "Informe pelo menos um setor."
            )

        try:
            ids = list(dict.fromkeys(int(item) for item in setor_ids))
        except (TypeError, ValueError):
            raise InventarioSetorServiceError(
                "A lista contém identificadores de setores inválidos."
            )

        if any(item <= 0 for item in ids):
            raise InventarioSetorServiceError(
                "Os identificadores dos setores devem ser positivos."
            )

        setores = db.session.execute(
            select(Setor)
            .where(Setor.id.in_(ids))
            .order_by(Setor.id)
            .with_for_update()
        ).scalars().all()

        encontrados = {setor.id for setor in setores}

        if encontrados != set(ids):
            raise InventarioSetorServiceError(
                "Um ou mais setores não foram encontrados."
            )

        if any(not setor.ativo for setor in setores):
            raise InventarioSetorServiceError(
                "Não é possível associar setores globalmente inativos."
            )

        resultado = []

        for setor in setores:
            associacao = db.session.execute(
                select(InventarioSetor)
                .where(
                    InventarioSetor.inventario_id == inventario_id,
                    InventarioSetor.setor_id == setor.id
                )
                .with_for_update()
            ).scalar_one_or_none()

            if associacao is None:
                associacao = InventarioSetor(
                    inventario_id=inventario_id,
                    setor_id=setor.id,
                    ativo=True
                )
                db.session.add(associacao)
                resultado.append({
                    "setor_id": setor.id,
                    "acao": "ASSOCIADO"
                })

            elif associacao.ativo:
                resultado.append({
                    "setor_id": setor.id,
                    "acao": "JA_ASSOCIADO"
                })

            else:
                associacao.ativo = True
                resultado.append({
                    "setor_id": setor.id,
                    "acao": "REATIVADO"
                })

        db.session.commit()

        return resultado

    except InventarioSetorServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao associar setores ao inventário %s.",
            inventario_id
        )

        raise InventarioSetorServiceError(
            "Não foi possível associar os setores ao inventário."
        )


def desassociar_setor(inventario_id, setor_id):
    """
    Desativa a associação de um setor com um inventário RASCUNHO.

    Não exclui fisicamente o registro.
    """

    try:
        inventario = db.session.execute(
            select(Inventario)
            .where(Inventario.id == inventario_id)
            .with_for_update()
        ).scalar_one_or_none()

        if inventario is None:
            raise InventarioSetorServiceError(
                "Inventário não encontrado."
            )

        if inventario.status != "RASCUNHO":
            raise InventarioSetorServiceError(
                "Somente inventários em RASCUNHO podem ter setores removidos."
            )

        associacao = db.session.execute(
            select(InventarioSetor)
            .where(
                InventarioSetor.inventario_id == inventario_id,
                InventarioSetor.setor_id == setor_id
            )
            .with_for_update()
        ).scalar_one_or_none()

        if associacao is None:
            raise InventarioSetorServiceError(
                "O setor não está associado a este inventário."
            )

        if not associacao.ativo:
            raise InventarioSetorServiceError(
                "Este setor já está desassociado."
            )

        associacao.ativo = False

        db.session.commit()

        return {
            "inventario_id": inventario_id,
            "setor_id": setor_id,
            "ativo": False
        }

    except InventarioSetorServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao desassociar setor %s do inventário %s.",
            setor_id,
            inventario_id
        )

        raise InventarioSetorServiceError(
            "Não foi possível desassociar o setor."
        )
