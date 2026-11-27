
import logging

from flask import Blueprint, jsonify
from flask_login import current_user
from sqlalchemy import text

from app import db
from app.services.autorizacao_service import requer_permissao


logger = logging.getLogger(__name__)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("")
@requer_permissao("inventario.visualizar")
def obter_dashboard():
    """
    Retorna indicadores e gráficos do dashboard respeitando os escopos
    GLOBAL, INVENTARIO e SETOR do usuário autenticado.
    """

    try:
        usuario_id = current_user.id

        resultado = db.session.execute(
            text("""
                WITH escopos AS (
                    SELECT
                        tipo_escopo,
                        inventario_id,
                        setor_id
                    FROM inventario.usuario_escopos
                    WHERE usuario_id = :usuario_id
                ),

                inventarios_completos AS (
                    SELECT i.id
                    FROM inventario.inventarios i
                    WHERE EXISTS (
                        SELECT 1
                        FROM escopos e
                        WHERE e.tipo_escopo = 'GLOBAL'
                           OR (
                                e.tipo_escopo = 'INVENTARIO'
                                AND e.inventario_id = i.id
                           )
                    )
                ),

                setores_autorizados AS (
                    SELECT DISTINCT
                        ins.inventario_id,
                        ins.setor_id
                    FROM inventario.inventario_setores ins
                    JOIN escopos e
                      ON e.tipo_escopo = 'SETOR'
                     AND e.inventario_id = ins.inventario_id
                     AND e.setor_id = ins.setor_id
                    WHERE ins.ativo = TRUE
                ),

                produtos_acessiveis AS (
                    SELECT
                        p.inventario_id,
                        p.id AS produto_id
                    FROM inventario.inventario_produtos p
                    WHERE EXISTS (
                        SELECT 1
                        FROM inventarios_completos ic
                        WHERE ic.id = p.inventario_id
                    )

                    UNION

                    SELECT
                        ci.inventario_id,
                        ci.produto_id
                    FROM inventario.inventario_contagem_itens ci
                    JOIN setores_autorizados sa
                      ON sa.inventario_id = ci.inventario_id
                     AND sa.setor_id = ci.setor_id
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM inventarios_completos ic
                        WHERE ic.id = ci.inventario_id
                    )
                ),

                contagens_acessiveis AS (
                    SELECT c.id
                    FROM inventario.inventario_contagens c
                    WHERE EXISTS (
                        SELECT 1
                        FROM inventarios_completos ic
                        WHERE ic.id = c.inventario_id
                    )

                    UNION

                    SELECT c.id
                    FROM inventario.inventario_contagens c
                    JOIN setores_autorizados sa
                      ON sa.inventario_id = c.inventario_id
                     AND sa.setor_id = c.setor_id
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM inventarios_completos ic
                        WHERE ic.id = c.inventario_id
                    )
                ),

                indicadores AS (
                    SELECT
                        (
                            SELECT COUNT(*)
                            FROM inventarios_completos
                        ) AS total_inventarios,

                        (
                            SELECT COUNT(*)
                            FROM produtos_acessiveis
                        ) AS total_produtos,

                        (
                            SELECT COUNT(*)
                            FROM inventario.inventarios i
                            JOIN inventarios_completos ic
                              ON ic.id = i.id
                            WHERE i.status = 'FINALIZADO'
                        ) AS inventarios_finalizados,

                        (
                            SELECT COUNT(*)
                            FROM inventario.inventarios i
                            JOIN inventarios_completos ic
                              ON ic.id = i.id
                            WHERE i.status = 'ABERTO'
                        ) AS inventarios_abertos,

                        (
                            SELECT COUNT(*)
                            FROM inventario.inventario_contagens c
                            JOIN contagens_acessiveis ca
                              ON ca.id = c.id
                            WHERE c.status = 'ABERTA'
                        ) AS contagens_abertas,

                        (
                            SELECT COALESCE(SUM(l.quantidade), 0)
                            FROM inventario.inventario_leituras l
                            JOIN inventario.inventario_contagem_itens ci
                              ON ci.id = l.contagem_item_id
                            JOIN contagens_acessiveis ca
                              ON ca.id = ci.contagem_id
                            WHERE l.status = 'ATIVA'
                        ) AS unidades_lidas
                )

                SELECT *
                FROM indicadores
            """),
            {"usuario_id": usuario_id}
        ).mappings().one()

        # Gráfico 1: inventários por status
        status_resultado = db.session.execute(
            text("""
                SELECT
                    status,
                    COUNT(*) AS quantidade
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
                GROUP BY status
            """),
            {"usuario_id": usuario_id}
        ).mappings().all()

        status_contagens = {
            "RASCUNHO": 0,
            "ABERTO": 0,
            "FINALIZADO": 0,
            "CANCELADO": 0
        }

        for item in status_resultado:
            status_contagens[item["status"]] = int(item["quantidade"])

        # Gráfico 2: evolução dos últimos seis meses
        evolucao_resultado = db.session.execute(
            text("""
                WITH meses AS (
                    SELECT
                        generate_series(
                            date_trunc('month', CURRENT_DATE) - INTERVAL '5 months',
                            date_trunc('month', CURRENT_DATE),
                            INTERVAL '1 month'
                        ) AS mes
                ),

                totais AS (
                    SELECT
                        date_trunc('month', i.criado_em) AS mes,
                        COUNT(*) AS quantidade
                    FROM inventario.inventarios i
                    WHERE i.criado_em >= (
                        date_trunc('month', CURRENT_DATE) - INTERVAL '5 months'
                    )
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
                            )
                      )
                    GROUP BY date_trunc('month', i.criado_em)
                )

                SELECT
                    TO_CHAR(m.mes, 'YYYY-MM') AS mes,
                    TO_CHAR(m.mes, 'TMMon') AS mes_nome,
                    COALESCE(t.quantidade, 0) AS quantidade
                FROM meses m
                LEFT JOIN totais t
                  ON t.mes = m.mes
                ORDER BY m.mes
            """),
            {"usuario_id": usuario_id}
        ).mappings().all()

        recentes = db.session.execute(
            text("""
                SELECT
                    i.id,
                    i.codigo,
                    i.descricao,
                    i.status,
                    i.criado_em,
                    i.aberto_em,
                    i.finalizado_em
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
                ORDER BY
                    COALESCE(i.aberto_em, i.criado_em) DESC,
                    i.id DESC
                LIMIT 5
            """),
            {"usuario_id": usuario_id}
        ).mappings().all()

        return jsonify({
            "success": True,

            "indicadores": {
                "total_inventarios": resultado["total_inventarios"],
                "total_produtos": resultado["total_produtos"],
                "inventarios_finalizados": resultado["inventarios_finalizados"],
                "inventarios_abertos": resultado["inventarios_abertos"],
                "contagens_abertas": resultado["contagens_abertas"],
                "unidades_lidas": float(resultado["unidades_lidas"])
            },

            "graficos": {
                "inventarios_por_status": [
                    {
                        "status": status,
                        "quantidade": quantidade
                    }
                    for status, quantidade in status_contagens.items()
                ],

                "evolucao_mensal": [
                    {
                        "mes": item["mes"],
                        "mes_nome": item["mes_nome"],
                        "quantidade": int(item["quantidade"])
                    }
                    for item in evolucao_resultado
                ]
            },

            "inventarios_recentes": [
                {
                    "id": item["id"],
                    "codigo": item["codigo"],
                    "descricao": item["descricao"],
                    "status": item["status"],
                    "criado_em": (
                        item["criado_em"].isoformat()
                        if item["criado_em"] else None
                    ),
                    "aberto_em": (
                        item["aberto_em"].isoformat()
                        if item["aberto_em"] else None
                    ),
                    "finalizado_em": (
                        item["finalizado_em"].isoformat()
                        if item["finalizado_em"] else None
                    )
                }
                for item in recentes
            ]
        }), 200

    except Exception:
        db.session.rollback()

        logger.exception(
            "Erro ao carregar dashboard do usuário %s.",
            current_user.id
        )

        return jsonify({
            "success": False,
            "message": "Não foi possível carregar os indicadores do dashboard."
        }), 500

