from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from flask_login import current_user
from sqlalchemy import select

from app.extensions import db
from app.models import InventarioContagem
from app.services.autorizacao_service import requer_acesso
from app.services.balanca_service import consultar_peso

from app.services.contagem_service import (
    iniciar_primeira_contagem,
    iniciar_recontagem,
    registrar_leitura,
    consultar_contagem,
    desfazer_ultima_leitura,
    remover_leitura,
    finalizar_primeira_contagem,
    finalizar_recontagem,
    cancelar_recontagem,
    listar_recontagens,
    listar_produtos_para_recontagem
)


contagens_bp = Blueprint("contagens", __name__)




@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/<int:contagem_id>/recontagem/cancelar",
    methods=["POST"]
)
@requer_acesso(
    "recontagem.executar",
    exige_inventario=True,
    exige_setor=True
)
def cancelar_recontagem_rota(
    inventario_id,
    setor_id,
    contagem_id
):
    contagem = _validar_contagem_rota(
        inventario_id,
        setor_id,
        contagem_id
    )

    if not contagem:
        return jsonify({
            "success": False,
            "message": "Contagem não encontrada neste inventário e setor."
        }), 404

    if contagem.tipo != "RECONTAGEM":
        return jsonify({
            "success": False,
            "message": "Esta rota aceita somente recontagens."
        }), 400

    dados = request.get_json(silent=True) or {}
    motivo = dados.get("motivo")

    if not motivo or not str(motivo).strip():
        return jsonify({
            "success": False,
            "message": "Informe a justificativa do cancelamento."
        }), 400

    try:
        resultado = cancelar_recontagem(
            contagem_id=contagem_id,
            usuario_id=current_user.id,
            justificativa=motivo
        )

        return jsonify(resultado), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao cancelar a recontagem."
        }), 500




def _validar_contagem_rota(inventario_id, setor_id, contagem_id):
    """
    Garante que a contagem pertence ao inventário e setor
    informados na URL.
    """
    contagem = db.session.execute(
        select(InventarioContagem).where(
            InventarioContagem.id == contagem_id,
            InventarioContagem.inventario_id == inventario_id,
            InventarioContagem.setor_id == setor_id
        )
    ).scalar_one_or_none()

    return contagem


@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/produtos",
    methods=["GET"]
)
@requer_acesso(
    "recontagem.executar",
    exige_inventario=True,
    exige_setor=True
)
def listar_produtos_recontagem(inventario_id, setor_id):
    try:
        resultado = listar_produtos_para_recontagem(
            inventario_id=inventario_id,
            setor_id=setor_id,
            busca=request.args.get("busca"),
            pagina=request.args.get("pagina", default=1, type=int),
            por_pagina=request.args.get(
                "por_pagina",
                default=50,
                type=int
            )
        )

        return jsonify(resultado), 200

    except (ValueError, TypeError) as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro ao consultar produtos do inventário."
        }), 500


@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/recontagens",
    methods=["GET"]
)
@requer_acesso(
    "recontagem.visualizar",
    exige_inventario=True,
    exige_setor=True
)
def listar_recontagens_rota(inventario_id, setor_id):
    try:
        resultado = listar_recontagens(
            inventario_id=inventario_id,
            setor_id=setor_id
        )

        return jsonify(resultado), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro ao listar as recontagens do setor."
        }), 500


@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/primeira",
    methods=["GET"]
)
@requer_acesso(
    "contagem.visualizar",
    exige_inventario=True,
    exige_setor=True
)
def consultar_primeira_existente(inventario_id, setor_id):
    try:
        contagem = db.session.execute(
            select(InventarioContagem).where(
                InventarioContagem.inventario_id == inventario_id,
                InventarioContagem.setor_id == setor_id,
                InventarioContagem.tipo == "PRIMEIRA"
            )
        ).scalar_one_or_none()

        return jsonify({
            "success": True,
            "contagem": contagem.to_dict() if contagem else None
        }), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro ao consultar a primeira contagem."
        }), 500


@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/primeira",
    methods=["POST"]
)
@requer_acesso(
    "contagem.executar",
    exige_inventario=True,
    exige_setor=True
)
def iniciar_primeira(inventario_id, setor_id):
    dados = request.get_json(silent=True) or {}

    try:
        resultado = iniciar_primeira_contagem(
            inventario_id=inventario_id,
            setor_id=setor_id,
            operador_id=current_user.id,
            observacao=dados.get("observacao")
        )

        return jsonify(resultado), 201

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao iniciar a contagem."
        }), 500


@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/<int:contagem_id>/leituras",
    methods=["POST"]
)
@requer_acesso(
    "contagem.executar",
    exige_inventario=True,
    exige_setor=True
)


def registrar_leitura_rota(
    inventario_id,
    setor_id,
    contagem_id
):
    contagem = _validar_contagem_rota(
        inventario_id,
        setor_id,
        contagem_id
    )

    if not contagem:
        return jsonify({
            "success": False,
            "message": "Contagem não encontrada neste inventário e setor."
        }), 404

    dados = request.get_json(silent=True) or {}

    codigo = str(dados.get("codigo") or "").strip()
    tipo_codigo = str(dados.get("tipo_codigo") or "").strip().upper()
    tipo_leitura = str(dados.get("tipo_leitura") or "").strip().upper()
    produto_id = dados.get("produto_id")
    peso_manual = dados.get("peso_manual")

    if not codigo:
        return jsonify({
            "success": False,
            "message": "Informe o código do produto."
        }), 400

    if tipo_codigo not in ("BARCODE", "COOPERA", "VELOZ"):
        return jsonify({
            "success": False,
            "message": "Tipo de código inválido para contagem convencional."
        }), 400

    # Código Veloz é pesado: a leitura sempre usa a balança.
    if tipo_codigo == "VELOZ":
        tipo_leitura = "BALANCA"

    if tipo_leitura not in ("UNITARIA", "BALANCA"):
        return jsonify({
            "success": False,
            "message": "Tipo de leitura inválido para contagem."
        }), 400

    quantidade = Decimal("1")

    if tipo_leitura == "BALANCA":
        if peso_manual is not None and str(peso_manual).strip() != "":
            try:
                quantidade = Decimal(str(peso_manual).strip().replace(",", "."))
            except (InvalidOperation, ValueError):
                return jsonify({
                    "success": False,
                    "message": "Peso manual inválido."
                }), 400

            if quantidade <= 0:
                return jsonify({
                    "success": False,
                    "message": "O peso informado deve ser maior que zero."
                }), 400

        else:
            try:
                resultado_balanca = consultar_peso()

            except Exception as erro:
                return jsonify({
                    "success": True,
                    "status": "PESO_MANUAL_NECESSARIO",
                    "codigo": codigo,
                    "tipo_codigo": tipo_codigo,
                    "message": (
                        f"Não foi possível ler a balança ({erro}). "
                        "Informe o peso manualmente."
                    )
                }), 200

            if (
                resultado_balanca.get("status") != "ESTAVEL"
                or resultado_balanca.get("peso") is None
            ):
                return jsonify({
                    "success": True,
                    "status": "PESO_MANUAL_NECESSARIO",
                    "codigo": codigo,
                    "tipo_codigo": tipo_codigo,
                    "message": (
                        "A balança não retornou um peso estável "
                        f"({resultado_balanca.get('status')}). "
                        "Informe o peso manualmente."
                    )
                }), 200

            quantidade = resultado_balanca["peso"]

    try:
        resultado = registrar_leitura(
            contagem_id=contagem_id,
            codigo_barras=codigo,
            operador_id=current_user.id,
            tipo_codigo=tipo_codigo,
            produto_id=produto_id,
            tipo_leitura=tipo_leitura,
            quantidade=quantidade
        )

        return jsonify(resultado), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao registrar a leitura."
        }), 500




@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/<int:contagem_id>",
    methods=["GET"]
)
@requer_acesso(
    "contagem.visualizar",
    exige_inventario=True,
    exige_setor=True
)
def consultar_contagem_rota(
    inventario_id,
    setor_id,
    contagem_id
):
    contagem = _validar_contagem_rota(
        inventario_id,
        setor_id,
        contagem_id
    )

    if not contagem:
        return jsonify({
            "success": False,
            "message": "Contagem não encontrada neste inventário e setor."
        }), 404

    try:
        resultado = consultar_contagem(contagem_id)
        return jsonify(resultado), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao consultar a contagem."
        }), 500


@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/<int:contagem_id>/leituras/desfazer-ultima",
    methods=["POST"]
)
@requer_acesso(
    "contagem.leitura_desfazer",
    exige_inventario=True,
    exige_setor=True
)
def desfazer_ultima_leitura_rota(
    inventario_id,
    setor_id,
    contagem_id
):
    contagem = _validar_contagem_rota(
        inventario_id,
        setor_id,
        contagem_id
    )

    if not contagem:
        return jsonify({
            "success": False,
            "message": "Contagem não encontrada neste inventário e setor."
        }), 404

    try:
        resultado = desfazer_ultima_leitura(
            contagem_id=contagem_id,
            operador_id=current_user.id
        )

        return jsonify(resultado), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao desfazer a leitura."
        }), 500


@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/<int:contagem_id>/leituras/<int:leitura_id>/remover",
    methods=["POST"]
)
@requer_acesso(
    "contagem.leitura_remover",
    exige_inventario=True,
    exige_setor=True
)
def remover_leitura_rota(
    inventario_id,
    setor_id,
    contagem_id,
    leitura_id
):
    contagem = _validar_contagem_rota(
        inventario_id,
        setor_id,
        contagem_id
    )

    if not contagem:
        return jsonify({
            "success": False,
            "message": "Contagem não encontrada neste inventário e setor."
        }), 404

    dados = request.get_json(silent=True) or {}
    motivo = dados.get("motivo")

    if not motivo or not str(motivo).strip():
        return jsonify({
            "success": False,
            "message": "Informe a justificativa para remover a leitura."
        }), 400

    try:
        resultado = remover_leitura(
            contagem_id=contagem_id,
            leitura_id=leitura_id,
            operador_id=current_user.id,
            motivo=motivo
        )

        return jsonify(resultado), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao remover a leitura."
        }), 500



@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/<int:contagem_id>/finalizar",
    methods=["POST"]
)
@requer_acesso(
    "contagem.executar",
    exige_inventario=True,
    exige_setor=True
)
def finalizar_primeira_rota(
    inventario_id,
    setor_id,
    contagem_id
):
    contagem = _validar_contagem_rota(
        inventario_id,
        setor_id,
        contagem_id
    )

    if not contagem:
        return jsonify({
            "success": False,
            "message": "Contagem não encontrada neste inventário e setor."
        }), 404

    try:
        resultado = finalizar_primeira_contagem(
            contagem_id=contagem_id,
            operador_id=current_user.id
        )

        return jsonify(resultado), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao finalizar a primeira contagem."
        }), 500

@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/<int:contagem_origem_id>/recontagens",
    methods=["POST"]
)
@requer_acesso(
    "recontagem.executar",
    exige_inventario=True,
    exige_setor=True
)
def iniciar_recontagem_rota(
    inventario_id,
    setor_id,
    contagem_origem_id
):
    contagem = _validar_contagem_rota(
        inventario_id,
        setor_id,
        contagem_origem_id
    )

    if not contagem:
        return jsonify({
            "success": False,
            "message": "Contagem de origem não encontrada neste inventário e setor."
        }), 404

    if contagem.tipo != "PRIMEIRA":
        return jsonify({
            "success": False,
            "message": "A origem da recontagem deve ser uma primeira contagem."
        }), 400

    dados = request.get_json(silent=True) or {}

    try:
        resultado = iniciar_recontagem(
            contagem_origem_id=contagem_origem_id,
            operador_id=current_user.id,
            produto_ids=dados.get("produto_ids"),
            observacao=dados.get("observacao")
        )

        return jsonify(resultado), 201

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao iniciar a recontagem."
        }), 500

@contagens_bp.route(
    "/<int:inventario_id>/setores/<int:setor_id>/contagens/<int:contagem_id>/recontagem/finalizar",
    methods=["POST"]
)
@requer_acesso(
    "recontagem.finalizar",
    exige_inventario=True,
    exige_setor=True
)
def finalizar_recontagem_rota(
    inventario_id,
    setor_id,
    contagem_id
):
    contagem = _validar_contagem_rota(
        inventario_id,
        setor_id,
        contagem_id
    )

    if not contagem:
        return jsonify({
            "success": False,
            "message": "Contagem não encontrada neste inventário e setor."
        }), 404

    if contagem.tipo != "RECONTAGEM":
        return jsonify({
            "success": False,
            "message": "Esta rota aceita somente recontagens."
        }), 400

    try:
        resultado = finalizar_recontagem(
            contagem_id=contagem_id,
            operador_id=current_user.id
        )

        return jsonify(resultado), 200

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro interno ao finalizar a recontagem."
        }), 500
