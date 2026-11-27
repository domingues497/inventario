import logging

from sqlalchemy import select

from app.extensions import db
from app.models import Inventario, InventarioImportacao


logger = logging.getLogger(__name__)


class InventarioImportacaoServiceError(Exception):
    """Erro controlado nas operações de importação."""


def solicitar_importacao(inventario_id, usuario_id):
    """Registra uma solicitação de importação Oracle."""

    if not usuario_id:
        raise InventarioImportacaoServiceError(
            "Usuário responsável pela importação não informado."
        )

    try:
        inventario = db.session.execute(
            select(Inventario)
            .where(Inventario.id == inventario_id)
            .with_for_update()
        ).scalar_one_or_none()

        if inventario is None:
            raise InventarioImportacaoServiceError(
                "Inventário não encontrado."
            )

        if inventario.status != "RASCUNHO":
            raise InventarioImportacaoServiceError(
                "A importação somente pode ser solicitada para inventários em RASCUNHO."
            )

        existente = db.session.execute(
            select(InventarioImportacao)
            .where(
                InventarioImportacao.inventario_id == inventario_id
            )
        ).scalar_one_or_none()

        if existente is not None:
            raise InventarioImportacaoServiceError(
                "Já existe uma importação registrada para este inventário."
            )

        importacao = InventarioImportacao(
            inventario_id=inventario_id,
            usuario_id=usuario_id,
            status="PENDENTE"
        )

        db.session.add(importacao)
        db.session.commit()

        return importacao

    except InventarioImportacaoServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()

        logger.exception(
            "Erro ao solicitar importação do inventário %s.",
            inventario_id
        )

        raise InventarioImportacaoServiceError(
            "Não foi possível solicitar a importação."
        )


def obter_importacao(inventario_id):
    """Consulta a importação vinculada a um inventário."""

    importacao = db.session.execute(
        select(InventarioImportacao)
        .where(
            InventarioImportacao.inventario_id == inventario_id
        )
    ).scalar_one_or_none()

    if importacao is None:
        raise InventarioImportacaoServiceError(
            "Nenhuma importação foi solicitada para este inventário."
        )

    return importacao
