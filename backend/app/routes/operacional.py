
import logging

from flask import Blueprint, jsonify
from flask_login import current_user
from sqlalchemy import text

from app.extensions import db
from app.services.autorizacao_service import requer_permissao


logger = logging.getLogger(__name__)

operacional_bp = Blueprint("operacional", __name__)


@operacional_bp.get("/inventarios-setores")
@requer_permissao("contagem.visualizar")
def listar_inventarios_setores():
    """
    Lista operacional de inventários e setores autorizados ao usuário.

    Contrato:

        GET /api/v1/operacional/inventarios-setores

        {
            "success": true,
            "total": 2,
            "inventarios": [
                {
                    "id": 1,
                    "codigo": "INV-2026-01",
                    "descricao": "Inventário anual",
                    "status": "ABERTO",
                    "setores": [
                        {"id": 10, "codigo": "S01", "nome": "Mercearia"}
                    ]
                }
            ]
        }

    Regras de escopo:
    - GLOBAL: todos os inventários abertos e seus setores ativos.
    - INVENTARIO: somente os inventários autorizados e seus setores ativos.
    - SETOR: somente o inventário e o setor expressamente autorizados.

    Somente inventários em situação ABERTO são retornados, pois são
    os únicos operáveis para contagem. Setores inativos e associações
    inativas são desconsiderados.
    """

    try:
        linhas = db.session.execute(
            text("""
                SELECT
                    i.id AS inventario_id,
                    i.codigo AS inventario_codigo,
                    i.descricao AS inventario_descricao,
                    i.status AS inventario_status,
                    s.id AS setor_id,
                    s.codigo AS setor_codigo,
                    s.nome AS setor_nome
                FROM inventario.inventarios i

                JOIN inventario.inventario_setores ins
                    ON ins.inventario_id = i.id
                   AND ins.ativo = TRUE

                JOIN inventario.setores s
                    ON s.id = ins.setor_id
                   AND s.ativo = TRUE

                WHERE i.status = 'ABERTO'
                  AND EXISTS (
                        SELECT 1
                        FROM inventario.usuario_escopos ue
                        WHERE ue.usuario_id = :usuario_id
                          AND (
                                ue.tipo_escopo = 'GLOBAL'
                                OR (
                                    ue.tipo_escopo = 'INVENTARIO'
                                    AND ue.inventario_id = i.id
                                )
                                OR (
                                    ue.tipo_escopo = 'SETOR'
                                    AND ue.inventario_id = i.id
                                    AND ue.setor_id = s.id
                                )
                          )
                  )

                ORDER BY i.codigo, s.nome
            """),
            {"usuario_id": current_user.id}
        ).mappings().all()

        inventarios = {}
        ordem = []

        for linha in linhas:
            inventario_id = linha["inventario_id"]

            if inventario_id not in inventarios:
                inventarios[inventario_id] = {
                    "id": inventario_id,
                    "codigo": linha["inventario_codigo"],
                    "descricao": linha["inventario_descricao"],
                    "status": linha["inventario_status"],
                    "setores": []
                }
                ordem.append(inventario_id)

            inventarios[inventario_id]["setores"].append({
                "id": linha["setor_id"],
                "codigo": linha["setor_codigo"],
                "nome": linha["setor_nome"]
            })

        lista = [inventarios[inventario_id] for inventario_id in ordem]

        return jsonify({
            "success": True,
            "total": len(lista),
            "inventarios": lista
        }), 200

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao listar inventários e setores operacionais."
        )

        return jsonify({
            "success": False,
            "message": (
                "Não foi possível listar os inventários e setores "
                "autorizados."
            )
        }), 500
