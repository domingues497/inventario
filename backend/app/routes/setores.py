import logging

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.services.setor_service import (
    SetorServiceError,
    listar_setores,
    obter_setor,
    criar_setor,
    editar_setor,
    alterar_status_setor
)
from app.services.autorizacao_service import requer_permissao


logger = logging.getLogger(__name__)

setores_bp = Blueprint("setores", __name__)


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


@setores_bp.get("")
@requer_permissao("setores.visualizar")
def listar():
    """Lista os setores do catálogo global."""

    parametro = request.args.get("apenas_ativos")

    apenas_ativos = False

    if parametro is not None:
        valor = parametro.strip().lower()

        if valor not in ("true", "false"):
            return resposta_erro(
                "O parâmetro apenas_ativos deve ser true ou false.",
                400
            )

        apenas_ativos = valor == "true"

    try:
        setores = listar_setores(apenas_ativos=apenas_ativos)

        return jsonify({
            "success": True,
            "total": len(setores),
            "setores": [
                setor.to_dict() for setor in setores
            ]
        }), 200

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao listar setores.")

        return resposta_erro(
            "Não foi possível listar os setores.",
            500
        )


@setores_bp.get("/<int:setor_id>")
@requer_permissao("setores.visualizar")
def consultar(setor_id):
    """Consulta um setor pelo identificador."""

    try:
        setor = obter_setor(setor_id)

        return jsonify({
            "success": True,
            "setor": setor.to_dict()
        }), 200

    except SetorServiceError as erro:
        return resposta_erro(str(erro), 404)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao consultar setor %s.",
            setor_id
        )

        return resposta_erro(
            "Não foi possível consultar o setor.",
            500
        )


@setores_bp.post("")
@requer_permissao("setores.gerenciar")
def criar():
    """Cria um setor no catálogo global."""

    dados = obter_json()

    if dados is None:
        return resposta_erro(
            "Envie um objeto JSON válido.",
            400
        )

    campos_permitidos = {"codigo", "nome"}

    campos_invalidos = set(dados.keys()) - campos_permitidos

    if campos_invalidos:
        return resposta_erro(
            "Campos não permitidos: "
            + ", ".join(sorted(campos_invalidos)),
            400
        )

    try:
        setor = criar_setor(
            codigo=dados.get("codigo"),
            nome=dados.get("nome")
        )

        return jsonify({
            "success": True,
            "message": "Setor criado com sucesso.",
            "setor": setor.to_dict()
        }), 201

    except SetorServiceError as erro:
        return resposta_erro(str(erro), 400)

    except Exception:
        db.session.rollback()
        logger.exception("Erro na rota de criação de setor.")

        return resposta_erro(
            "Não foi possível criar o setor.",
            500
        )


@setores_bp.put("/<int:setor_id>")
@requer_permissao("setores.gerenciar")
def editar(setor_id):
    """Edita o código e/ou nome de um setor."""

    dados = obter_json()

    if dados is None:
        return resposta_erro(
            "Envie um objeto JSON válido.",
            400
        )

    campos_permitidos = {"codigo", "nome"}

    if not campos_permitidos.intersection(dados.keys()):
        return resposta_erro(
            "Informe pelo menos um campo para alteração.",
            400
        )

    campos_invalidos = set(dados.keys()) - campos_permitidos

    if campos_invalidos:
        return resposta_erro(
            "Campos não permitidos: "
            + ", ".join(sorted(campos_invalidos)),
            400
        )

    try:
        setor = editar_setor(
            setor_id=setor_id,
            codigo=dados.get("codigo"),
            nome=dados.get("nome")
        )

        return jsonify({
            "success": True,
            "message": "Setor atualizado com sucesso.",
            "setor": setor.to_dict()
        }), 200

    except SetorServiceError as erro:
        mensagem = str(erro)

        status = (
            404 if mensagem == "Setor não encontrado."
            else 400
        )

        return resposta_erro(mensagem, status)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao editar setor %s.",
            setor_id
        )

        return resposta_erro(
            "Não foi possível editar o setor.",
            500
        )


@setores_bp.patch("/<int:setor_id>/status")
@requer_permissao("setores.gerenciar")
def alterar_status(setor_id):
    """Ativa ou desativa um setor."""

    dados = obter_json()

    if dados is None:
        return resposta_erro(
            "Envie um objeto JSON válido.",
            400
        )

    campos_invalidos = set(dados.keys()) - {"ativo"}

    if campos_invalidos:
        return resposta_erro(
            "Campos não permitidos: "
            + ", ".join(sorted(campos_invalidos)),
            400
        )

    if "ativo" not in dados:
        return resposta_erro(
            "Informe o campo ativo.",
            400
        )

    if not isinstance(dados["ativo"], bool):
        return resposta_erro(
            "O campo ativo deve ser verdadeiro ou falso.",
            400
        )

    try:
        setor = alterar_status_setor(
            setor_id=setor_id,
            ativo=dados["ativo"]
        )

        mensagem = (
            "Setor ativado com sucesso."
            if setor.ativo
            else "Setor desativado com sucesso."
        )

        return jsonify({
            "success": True,
            "message": mensagem,
            "setor": setor.to_dict()
        }), 200

    except SetorServiceError as erro:
        mensagem = str(erro)

        status = (
            404 if mensagem == "Setor não encontrado."
            else 400
        )

        return resposta_erro(mensagem, status)

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao alterar status do setor %s.",
            setor_id
        )

        return resposta_erro(
            "Não foi possível alterar o status do setor.",
            500
        )
