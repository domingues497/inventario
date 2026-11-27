import logging
import os
import subprocess
import sys

from flask import Blueprint, jsonify
from flask_login import current_user

from app.extensions import db
from app.services.autorizacao_service import requer_acesso

from app.services.inventario_importacao_service import (
    InventarioImportacaoServiceError,
    solicitar_importacao,
    obter_importacao
)


logger = logging.getLogger(__name__)

# Diretório raiz do backend (backend/), usado para executar o worker.
DIRETORIO_BACKEND = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)


def iniciar_worker_importacao(importacao_id):
    """Executa o worker de importação em um processo separado."""

    comando = [
        sys.executable,
        "-m",
        "app.workers.importar_catalogo",
        "--importacao-id",
        str(importacao_id)
    ]

    return subprocess.Popen(
        comando,
        cwd=DIRETORIO_BACKEND,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


inventario_importacoes_bp = Blueprint(
    "inventario_importacoes",
    __name__
)


def resposta_erro(mensagem, status):
    return jsonify({
        "success": False,
        "message": mensagem
    }), status


@inventario_importacoes_bp.post(
    "/<int:inventario_id>/importacao"
)
@requer_acesso("importacao.iniciar")
def iniciar_importacao(inventario_id):
    """Solicita a importação do catálogo Oracle."""

    try:
        importacao = solicitar_importacao(
            inventario_id=inventario_id,
            usuario_id=current_user.id
        )

        return jsonify({
            "success": True,
            "message": "Solicitação de importação registrada. Aguardando processamento.",
            "importacao": importacao.to_dict()
        }), 202

    except InventarioImportacaoServiceError as erro:
        mensagem = str(erro)

        status = (
            404
            if mensagem == "Inventário não encontrado."
            else 400
        )

        return resposta_erro(mensagem, status)

    except Exception:
        logger.exception(
            "Erro na solicitação de importação do inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível solicitar a importação.",
            500
        )


@inventario_importacoes_bp.get(
    "/<int:inventario_id>/importacao"
)
@requer_acesso("importacao.visualizar")
def consultar_importacao(inventario_id):
    """Consulta o andamento da importação."""

    try:
        importacao = obter_importacao(inventario_id)

        return jsonify({
            "success": True,
            "importacao": importacao.to_dict()
        }), 200

    except InventarioImportacaoServiceError as erro:
        mensagem = str(erro)

        status = (
            404
            if mensagem == "Nenhuma importação foi solicitada para este inventário."
            else 400
        )

        return resposta_erro(mensagem, status)

    except Exception:
        logger.exception(
            "Erro ao consultar importação do inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível consultar a importação.",
            500
        )


@inventario_importacoes_bp.post(
    "/<int:inventario_id>/importacao/processar"
)
@requer_acesso("importacao.iniciar")
def processar_importacao(inventario_id):
    """Dispara o processamento da importação solicitada."""

    try:
        importacao = obter_importacao(inventario_id)

    except InventarioImportacaoServiceError as erro:
        return resposta_erro(str(erro), 404)

    except Exception:
        logger.exception(
            "Erro ao localizar importação do inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível localizar a importação.",
            500
        )

    if importacao.status == "CONCLUIDA":
        return resposta_erro(
            "A importação deste inventário já foi concluída.",
            409
        )

    if importacao.status == "EXECUTANDO":
        return resposta_erro(
            "A importação já está em processamento.",
            409
        )

    try:
        if importacao.status == "ERRO":
            importacao.status = "PENDENTE"
            importacao.mensagem_erro = None

            db.session.commit()

        iniciar_worker_importacao(importacao.id)

        return jsonify({
            "success": True,
            "message": "Processamento da importação iniciado.",
            "importacao": importacao.to_dict()
        }), 202

    except Exception:
        db.session.rollback()

        logger.exception(
            "Erro ao iniciar importação do inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível iniciar o processamento da importação.",
            500
        )
