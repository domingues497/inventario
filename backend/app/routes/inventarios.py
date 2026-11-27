
import logging

from flask import Blueprint, jsonify, request
from flask_login import current_user
from sqlalchemy import text, select

from app.extensions import db
from app.models import Inventario
from app.services.inventario_service import (
    InventarioServiceError,
    criar_inventario,
    obter_inventario,
    editar_inventario,
    abrir_inventario,
    finalizar_inventario,
    cancelar_inventario
)
from app.services.inventario_setor_service import (
    InventarioSetorServiceError,
    listar_setores_inventario,
    associar_setores,
    desassociar_setor
)
from app.services.autorizacao_service import (
    requer_permissao,
    requer_acesso
)


logger = logging.getLogger(__name__)

inventarios_bp = Blueprint("inventarios", __name__)


def resposta_erro(mensagem, status):
    return jsonify({
        "success": False,
        "message": mensagem
    }), status


def obter_json():
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return None

    return dados


@inventarios_bp.get("")
@requer_permissao("inventario.visualizar")
def listar():
    """
    Lista somente inventários com acesso integral do usuário.

    Escopos aceitos:
    - GLOBAL
    - INVENTARIO

    O escopo SETOR não concede acesso integral.
    """

    try:
        resultado = db.session.execute(
            text("""
                SELECT i.id
                FROM inventario.inventarios i
                WHERE EXISTS (
                    SELECT 1
                    FROM inventario.usuario_escopos ue
                    WHERE ue.usuario_id = :usuario_id
                      AND (
                            ue.tipo_escopo = 'GLOBAL'
                            OR (
                                ue.tipo_escopo = 'INVENTARIO'
                                AND ue.inventario_id = i.id
                            )
                      )
                )
                ORDER BY i.criado_em DESC, i.id DESC
            """),
            {"usuario_id": current_user.id}
        ).scalars().all()

        if not resultado:
            return jsonify({
                "success": True,
                "total": 0,
                "inventarios": []
            }), 200

        inventarios = db.session.execute(
            select(Inventario).where(
                Inventario.id.in_(resultado)
            ).order_by(
                Inventario.criado_em.desc(),
                Inventario.id.desc()
            )
        ).scalars().all()

        return jsonify({
            "success": True,
            "total": len(inventarios),
            "inventarios": [
                item.to_dict() for item in inventarios
            ]
        }), 200

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao listar inventários.")

        return resposta_erro(
            "Não foi possível listar os inventários.",
            500
        )


@inventarios_bp.get("/<int:inventario_id>")
@requer_acesso("inventario.visualizar")
def consultar(inventario_id):
    """Consulta um inventário com validação de escopo."""

    try:
        inventario = obter_inventario(inventario_id)

        return jsonify({
            "success": True,
            "inventario": inventario.to_dict()
        }), 200

    except InventarioServiceError as erro:
        return resposta_erro(str(erro), 404)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao consultar inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível consultar o inventário.",
            500
        )


@inventarios_bp.post("")
@requer_permissao("inventario.criar")
def criar():
    """
    Cria inventário.

    O usuário criador é sempre obtido da sessão autenticada.
    Não aceita usuario_id enviado pelo frontend.
    """

    dados = obter_json()

    if dados is None:
        return resposta_erro(
            "Envie um objeto JSON válido.",
            400
        )

    try:
        inventario = criar_inventario(
            codigo=dados.get("codigo"),
            descricao=dados.get("descricao"),
            observacao=dados.get("observacao"),
            setor_ids=dados.get("setor_ids"),
            usuario_id=current_user.id
        )

        return jsonify({
            "success": True,
            "message": "Inventário criado com sucesso.",
            "inventario": inventario.to_dict()
        }), 201

    except InventarioServiceError as erro:
        return resposta_erro(str(erro), 400)

    except Exception:
        db.session.rollback()
        logger.exception("Erro na rota de criação de inventário.")

        return resposta_erro(
            "Não foi possível criar o inventário.",
            500
        )


@inventarios_bp.put("/<int:inventario_id>")
@requer_acesso("inventario.editar")
def editar(inventario_id):
    """Edita descrição e observação de inventário em RASCUNHO."""

    dados = obter_json()

    if dados is None:
        return resposta_erro(
            "Envie um objeto JSON válido.",
            400
        )

    campos_permitidos = {"descricao", "observacao"}

    if not campos_permitidos.intersection(dados.keys()):
        return resposta_erro(
            "Informe pelo menos um campo para alteração.",
            400
        )

    campos_invalidos = set(dados.keys()) - campos_permitidos

    if campos_invalidos:
        return resposta_erro(
            "Campos não permitidos: " + ", ".join(sorted(campos_invalidos)),
            400
        )

    try:
        inventario = editar_inventario(
            inventario_id=inventario_id,
            descricao=dados.get("descricao"),
            observacao=dados.get("observacao")
        )

        return jsonify({
            "success": True,
            "message": "Inventário atualizado com sucesso.",
            "inventario": inventario.to_dict()
        }), 200

    except InventarioServiceError as erro:
        mensagem = str(erro)

        status = 404 if mensagem == "Inventário não encontrado." else 400

        return resposta_erro(mensagem, status)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao editar inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível editar o inventário.",
            500
        )


@inventarios_bp.post("/<int:inventario_id>/abrir")
@requer_acesso("inventario.editar")
def abrir(inventario_id):
    """Abre inventário em RASCUNHO."""

    try:
        inventario = abrir_inventario(inventario_id)

        return jsonify({
            "success": True,
            "message": "Inventário aberto com sucesso.",
            "inventario": inventario.to_dict()
        }), 200

    except InventarioServiceError as erro:
        mensagem = str(erro)

        status = 404 if mensagem == "Inventário não encontrado." else 400

        return resposta_erro(mensagem, status)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao abrir inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível abrir o inventário.",
            500
        )


@inventarios_bp.post("/<int:inventario_id>/finalizar")
@requer_acesso("inventario.finalizar")
def finalizar(inventario_id):
    """Finaliza inventário aberto."""

    try:
        inventario = finalizar_inventario(inventario_id)

        return jsonify({
            "success": True,
            "message": "Inventário finalizado com sucesso.",
            "inventario": inventario.to_dict()
        }), 200

    except InventarioServiceError as erro:
        mensagem = str(erro)

        status = 404 if mensagem == "Inventário não encontrado." else 400

        return resposta_erro(mensagem, status)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao finalizar inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível finalizar o inventário.",
            500
        )


# ============================================================
# ASSOCIAÇÃO DE SETORES AO INVENTÁRIO
# ============================================================

@inventarios_bp.get("/<int:inventario_id>/setores")
@requer_acesso("inventario.visualizar")
def listar_setores(inventario_id):
    """Lista as associações de setores de um inventário."""

    try:
        setores = listar_setores_inventario(inventario_id)

        return jsonify({
            "success": True,
            "total": len(setores),
            "setores": setores
        }), 200

    except InventarioSetorServiceError as erro:
        return resposta_erro(str(erro), 404)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao listar setores do inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível listar os setores do inventário.",
            500
        )


@inventarios_bp.post("/<int:inventario_id>/setores")
@requer_acesso("inventario.editar")
def associar_setores_rota(inventario_id):
    """Associa ou reativa setores em inventário RASCUNHO."""

    dados = obter_json()

    if dados is None:
        return resposta_erro(
            "Envie um objeto JSON válido.",
            400
        )

    campos_invalidos = set(dados.keys()) - {"setor_ids"}

    if campos_invalidos:
        return resposta_erro(
            "Campos não permitidos: " + ", ".join(sorted(campos_invalidos)),
            400
        )

    if "setor_ids" not in dados:
        return resposta_erro(
            "Informe a lista setor_ids.",
            400
        )

    if not isinstance(dados["setor_ids"], list):
        return resposta_erro(
            "setor_ids deve ser uma lista.",
            400
        )

    try:
        resultado = associar_setores(
            inventario_id=inventario_id,
            setor_ids=dados["setor_ids"]
        )

        return jsonify({
            "success": True,
            "message": "Operação de associação concluída.",
            "resultado": resultado
        }), 200

    except InventarioSetorServiceError as erro:
        mensagem = str(erro)
        status = 404 if mensagem == "Inventário não encontrado." else 400

        return resposta_erro(mensagem, status)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao associar setores ao inventário %s.",
            inventario_id
        )

        return resposta_erro(
            "Não foi possível associar os setores ao inventário.",
            500
        )


@inventarios_bp.delete("/<int:inventario_id>/setores/<int:setor_id>")
@requer_acesso("inventario.editar")
def remover_setor(inventario_id, setor_id):
    """Desativa a associação de um setor com um inventário."""

    try:
        resultado = desassociar_setor(
            inventario_id=inventario_id,
            setor_id=setor_id
        )

        return jsonify({
            "success": True,
            "message": "Setor desassociado com sucesso.",
            "resultado": resultado
        }), 200

    except InventarioSetorServiceError as erro:
        mensagem = str(erro)

        if mensagem == "Inventário não encontrado.":
            status = 404
        elif mensagem == "O setor não está associado a este inventário.":
            status = 404
        else:
            status = 400

        return resposta_erro(mensagem, status)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao desassociar setor %s do inventário %s.",
            setor_id,
            inventario_id
        )

        return resposta_erro(
            "Não foi possível desassociar o setor.",
            500
        )


# ============================================================
# CANCELAMENTO CONTROLADO DO INVENTÁRIO
# ============================================================

@inventarios_bp.post("/<int:inventario_id>/cancelar")
@requer_acesso("inventario.cancelar")
def cancelar(inventario_id):
    """Cancela inventário com justificativa e registro de auditoria."""

    dados = obter_json()

    if dados is None:
        return resposta_erro("Envie um objeto JSON válido.", 400)

    campos_invalidos = set(dados.keys()) - {"justificativa"}

    if campos_invalidos:
        return resposta_erro(
            "Campos não permitidos: " + ", ".join(sorted(campos_invalidos)),
            400
        )

    justificativa = dados.get("justificativa")

    if not isinstance(justificativa, str) or not justificativa.strip():
        return resposta_erro(
            "A justificativa do cancelamento é obrigatória.",
            400
        )

    try:
        inventario = cancelar_inventario(
            inventario_id=inventario_id,
            usuario_id=current_user.id,
            justificativa=justificativa
        )

        return jsonify({
            "success": True,
            "message": "Inventário cancelado com sucesso.",
            "inventario": inventario.to_dict()
        }), 200

    except InventarioServiceError as erro:
        mensagem = str(erro)
        status = 404 if mensagem == "Inventário não encontrado." else 400
        return resposta_erro(mensagem, status)

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao cancelar inventário %s.", inventario_id)
        return resposta_erro(
            "Não foi possível cancelar o inventário.",
            500
        )
