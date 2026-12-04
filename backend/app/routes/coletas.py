
from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from flask_login import current_user, login_required

from app.extensions import db
from app.services.balanca_service import consultar_peso

from app.services.coleta_service import (
    abrir_coleta,
    consultar_coleta,
    registrar_item,
    desfazer_ultimo_item,
    finalizar_coleta,
    gerar_txt_coleta,
)
from app.services.email_service import enviar_arquivo_coleta


coletas_bp = Blueprint("coletas", __name__)


@coletas_bp.route("/", methods=["POST"])
@login_required
def abrir_coleta_rota():
    """
    Abre (ou reaproveita) a coleta avulsa do operador logado.

    Não exige inventário nem setor.
    """

    try:
        resultado = abrir_coleta(operador_id=current_user.id)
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
            "message": "Erro ao abrir a coleta."
        }), 500


@coletas_bp.route("/<int:coleta_id>", methods=["GET"])
@login_required
def consultar_coleta_rota(coleta_id):
    """
    Retorna a coleta e seus registros.
    """

    try:
        resultado = consultar_coleta(
            coleta_id=coleta_id,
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
            "message": "Erro ao consultar a coleta."
        }), 500


@coletas_bp.route("/<int:coleta_id>/itens", methods=["POST"])
@login_required
def registrar_item_rota(coleta_id):
    """
    Registra um item na coleta.

    Para leitura UNITARIA, aceita 'quantidade' (multiplicador,
    padrão 1). Para leitura BALANCA, consulta a balança; se não
    estiver estável (ou indisponível), retorna
    PESO_MANUAL_NECESSARIO para o operador informar o peso.
    """

    dados = request.get_json(silent=True) or {}

    codigo = str(dados.get("codigo") or "").strip()
    tipo_leitura = str(
        dados.get("tipo_leitura") or "UNITARIA"
    ).strip().upper()
    peso_manual = dados.get("peso_manual")

    if not codigo:
        return jsonify({
            "success": False,
            "message": "Informe o código do produto."
        }), 400

    if tipo_leitura not in ("UNITARIA", "BALANCA"):
        return jsonify({
            "success": False,
            "message": "Tipo de leitura inválido."
        }), 400

    quantidade = Decimal("1")

    if tipo_leitura == "BALANCA":
        if peso_manual is not None and str(peso_manual).strip() != "":
            try:
                quantidade = Decimal(
                    str(peso_manual).strip().replace(",", ".")
                )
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
                    "message": (
                        "A balança não retornou um peso estável "
                        f"({resultado_balanca.get('status')}). "
                        "Informe o peso manualmente."
                    )
                }), 200

            quantidade = resultado_balanca["peso"]

    else:
        quantidade_informada = dados.get("quantidade")

        if (
            quantidade_informada is not None
            and str(quantidade_informada).strip() != ""
        ):
            try:
                quantidade = Decimal(
                    str(quantidade_informada).strip().replace(",", ".")
                )

            except (InvalidOperation, ValueError):
                return jsonify({
                    "success": False,
                    "message": "Quantidade inválida."
                }), 400

            if quantidade <= 0:
                return jsonify({
                    "success": False,
                    "message": (
                        "A quantidade deve ser maior que zero."
                    )
                }), 400

    try:
        resultado = registrar_item(
            coleta_id=coleta_id,
            codigo=codigo,
            operador_id=current_user.id,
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
            "message": "Erro interno ao registrar o item."
        }), 500


@coletas_bp.route(
    "/<int:coleta_id>/itens/desfazer-ultimo",
    methods=["POST"]
)
@login_required
def desfazer_ultimo_item_rota(coleta_id):
    """
    Cancela o último registro ativo da coleta.
    """

    try:
        resultado = desfazer_ultimo_item(
            coleta_id=coleta_id,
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
            "message": "Erro interno ao cancelar o registro."
        }), 500


@coletas_bp.route(
    "/<int:coleta_id>/finalizar",
    methods=["POST"]
)
@login_required
def finalizar_coleta_rota(coleta_id):
    """
    Finaliza a coleta. O próximo acesso cria uma nova coleta.
    """

    dados = request.get_json(silent=True) or {}
    nome_arquivo = str(dados.get("nome_arquivo") or "").strip()
    if not nome_arquivo:
        return jsonify({
            "success": False,
            "message": "Informe o nome do arquivo para finalizar a coleta."
        }), 400

    try:
        # Gera o conteúdo antes da finalização para validar a coleta e o nome.
        nome_arquivo, conteudo, _ = gerar_txt_coleta(coleta_id, nome_arquivo)
        resultado = finalizar_coleta(
            coleta_id=coleta_id,
            operador_id=current_user.id
        )

        try:
            destinatarios = enviar_arquivo_coleta(
                nome_arquivo=nome_arquivo,
                conteudo=conteudo,
                coleta_id=coleta_id,
            )
            resultado["email_enviado"] = True
            resultado["destinatarios"] = destinatarios
            resultado["nome_arquivo"] = nome_arquivo
            resultado["message"] = (
                f"Coleta {coleta_id} finalizada e arquivo enviado por e-mail."
            )
        except Exception as erro_email:
            # A coleta já foi finalizada. Não reportar falha de finalização
            # por uma indisponibilidade isolada do serviço de e-mail.
            app_logger = __import__("logging").getLogger(__name__)
            app_logger.exception("Falha ao enviar arquivo da coleta %s", coleta_id)
            resultado["email_enviado"] = False
            resultado["nome_arquivo"] = nome_arquivo
            resultado["message"] = (
                f"Coleta {coleta_id} finalizada, mas o e-mail não foi enviado. "
                "Verifique a configuração SMTP ou solicite o reenvio."
            )
            resultado["email_erro"] = str(erro_email)[:250]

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
            "message": "Erro interno ao finalizar a coleta."
        }), 500
