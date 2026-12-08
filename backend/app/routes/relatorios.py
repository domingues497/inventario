from flask import Blueprint, Response, jsonify, request
from flask_login import current_user

from app.extensions import db
from app.services.autorizacao_service import (
    requer_permissao,
    verificar_escopo,
)
from app.services.relatorio_service import (
    gerar_txt_primeira_contagem,
    relatorio_primeira_contagem,
)
from app.services.coleta_service import (
    buscar_itens_por_codigo,
    gerar_txt_coleta,
    listar_coletas,
    relatorio_coleta,
)


relatorios_bp = Blueprint("relatorios", __name__)


def _setor_id_requisicao():
    """
    Lê o parâmetro opcional setor_id da query string.

    Quando ausente, o relatório consolida todos os setores
    do inventário.
    """
    return request.args.get("setor_id", type=int)


def _autorizar_escopo(inventario_id, setor_id):
    """
    Valida o escopo do usuário para o inventário e setor solicitados.
    """
    return verificar_escopo(
        usuario_id=current_user.id,
        inventario_id=inventario_id,
        setor_id=setor_id
    )


@relatorios_bp.route(
    "/primeira-contagem/<int:inventario_id>",
    methods=["GET"]
)
@requer_permissao("relatorios.visualizar")
def relatorio_primeira_contagem_rota(inventario_id):
    """
    Retorna o relatório da primeira contagem de um inventário.

    Parâmetro opcional: setor_id (query string).
    """

    setor_id = _setor_id_requisicao()

    try:
        if not _autorizar_escopo(inventario_id, setor_id):
            return jsonify({
                "success": False,
                "message": "Você não possui acesso a este inventário ou setor."
            }), 403

        resultado = relatorio_primeira_contagem(inventario_id, setor_id)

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
            "message": "Erro ao gerar o relatório da primeira contagem."
        }), 500


@relatorios_bp.route(
    "/primeira-contagem/<int:inventario_id>/txt",
    methods=["GET"]
)
@requer_permissao("relatorios.exportar")
def exportar_primeira_contagem_txt(inventario_id):
    """
    Exporta a primeira contagem em arquivo TXT.

    Formato: uma linha por produto com codigo,quantidade,
    separador vírgula, decimal ponto e encoding UTF-8 sem BOM.
    """

    setor_id = _setor_id_requisicao()

    try:
        if not _autorizar_escopo(inventario_id, setor_id):
            return jsonify({
                "success": False,
                "message": "Você não possui acesso a este inventário ou setor."
            }), 403

        nome_arquivo, conteudo, _ = gerar_txt_primeira_contagem(
            inventario_id,
            setor_id
        )

        resposta = Response(conteudo.encode("utf-8"))

        resposta.headers["Content-Type"] = "text/plain; charset=utf-8"
        resposta.headers["Content-Disposition"] = (
            f'attachment; filename="{nome_arquivo}"'
        )

        return resposta

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro ao exportar a primeira contagem."
        }), 500


@relatorios_bp.route("/coletas", methods=["GET"])
@requer_permissao("relatorios.visualizar")
def listar_coletas_rota():
    """
    Lista as coletas avulsas para a tela de relatórios.
    """

    try:
        resultado = listar_coletas()
        return jsonify(resultado), 200

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro ao listar as coletas."
        }), 500


@relatorios_bp.route(
    "/coletas/por-codigo",
    methods=["GET"]
)
@requer_permissao("relatorios.visualizar")
def buscar_coleta_por_codigo_rota():
    """
    Localiza itens das coletas avulsas pelo código lido.

    Parâmetro: codigo (query string) — busca parcial.
    """

    termo = request.args.get("codigo", "")

    try:
        resultado = buscar_itens_por_codigo(termo)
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
            "message": "Erro ao buscar registros pelo código."
        }), 500


@relatorios_bp.route(
    "/coletas/<int:coleta_id>",
    methods=["GET"]
)
@requer_permissao("relatorios.visualizar")
def relatorio_coleta_rota(coleta_id):
    """
    Retorna o consolidado da coleta avulsa.
    """

    try:
        resultado = relatorio_coleta(coleta_id)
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
            "message": "Erro ao gerar o relatório da coleta."
        }), 500


@relatorios_bp.route(
    "/coletas/<int:coleta_id>/txt",
    methods=["GET"]
)
@requer_permissao("relatorios.exportar")
def exportar_coleta_txt(coleta_id):
    """
    Exporta a coleta avulsa em arquivo TXT (arq{id}.txt).

    Formato: codigo,quantidade por linha.
    """

    try:
        nome_arquivo, conteudo, _ = gerar_txt_coleta(coleta_id)

        resposta = Response(conteudo.encode("utf-8"))

        resposta.headers["Content-Type"] = "text/plain; charset=utf-8"
        resposta.headers["Content-Disposition"] = (
            f'attachment; filename="{nome_arquivo}"'
        )

        return resposta

    except ValueError as erro:
        return jsonify({
            "success": False,
            "message": str(erro)
        }), 400

    except Exception:
        db.session.rollback()

        return jsonify({
            "success": False,
            "message": "Erro ao exportar a coleta."
        }), 500
