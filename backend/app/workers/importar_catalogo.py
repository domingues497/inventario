
import argparse
import json
import logging
from datetime import datetime, timezone

from sqlalchemy import text

from app import create_app
from app.extensions import db
from app.database.oracle_catalog import ler_lote_oracle
from app.models import (
    Inventario,
    InventarioImportacao,
    InventarioImportacaoErro,
)

TAMANHO_LOTE = 1000
ADVISORY_LOCK_NAMESPACE = 741258

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logger = logging.getLogger(__name__)


class ErroImportacao(Exception):
    pass


def obter_total_oracle():
    """
    Retorna a quantidade total de registros da consulta de catálogo.
    """

    from app.database.oracle import get_oracle_connection

    conexao = get_oracle_connection()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            SELECT COUNT(*)
            FROM VIASOFT.ITEMAGRO ITEMAGRO
            LEFT JOIN VIASOFT.ITEMAGRO_U ITEMAGRO_U
                ON ITEMAGRO.ITEM = ITEMAGRO_U.ITEM
            LEFT JOIN VIASOFT.ITEMGRUPO ITEMGRUPO
                ON ITEMAGRO.GRUPO = ITEMGRUPO.GRUPO
        """)

        return int(cursor.fetchone()[0])

    finally:
        cursor.close()
        conexao.close()


def adquirir_lock(importacao_id):
    """
    Impede a execução simultânea da mesma importação.
    """

    resultado = db.session.execute(
        text("""
            SELECT pg_try_advisory_lock(
                :namespace,
                :importacao_id
            )
        """),
        {
            "namespace": ADVISORY_LOCK_NAMESPACE,
            "importacao_id": importacao_id,
        },
    ).scalar()

    db.session.commit()

    return resultado


def liberar_lock(importacao_id):
    try:
        db.session.execute(
            text("""
                SELECT pg_advisory_unlock(
                    :namespace,
                    :importacao_id
                )
            """),
            {
                "namespace": ADVISORY_LOCK_NAMESPACE,
                "importacao_id": importacao_id,
            },
        )
        db.session.commit()

    except Exception:
        db.session.rollback()
        logger.exception("Falha ao liberar advisory lock.")


def registrar_erro(
    importacao_id,
    produto,
    tipo,
    mensagem,
):
    db.session.add(
        InventarioImportacaoErro(
            importacao_id=importacao_id,
            tipo=tipo,
            codigo_oracle=produto.get("codigo_oracle"),
            codigo_barras=produto.get("codigo_barras"),
            mensagem=mensagem,
            dados_origem=json.loads(
                json.dumps(produto, default=str)
            ),
        )
    )


def validar_produto(produto):
    if not produto.get("codigo_oracle"):
        return "Código Oracle não informado."

    descricao = produto.get("descricao")

    if not descricao or not descricao.strip():
        return "Descrição do produto não informada."

    if len(descricao) > 250:
        return "Descrição excede 250 caracteres."

    if len(produto.get("codigo_oracle", "")) > 50:
        return "Código Oracle excede 50 caracteres."

    if len(produto.get("codigo_barras") or "") > 50:
        return "Código de barras excede 50 caracteres."

    return None


def importar_lote(
    importacao_id,
    inventario_id,
    lote,
):
    """
    Importa um lote inteiro em uma transação PostgreSQL.
    """

    importados = 0
    erros = 0
    sem_codigo = 0

    for produto in lote:

        mensagem_validacao = validar_produto(produto)

        if mensagem_validacao:
            registrar_erro(
                importacao_id,
                produto,
                "VALIDACAO",
                mensagem_validacao,
            )
            erros += 1
            continue

        try:
            resultado = db.session.execute(
                text("""
                    INSERT INTO inventario.inventario_produtos (
                        inventario_id,
                        codigo_oracle,
                        descricao,
                        cadastrado_oracle,
                        importacao_id,
                        origem_cadastro,
                        codigo_coopera,
                        almoxarifado,
                        codigo_veloz,
                        ativo_oracle,
                        unidade,
                        grupo_oracle,
                        descricao_grupo
                    )
                    VALUES (
                        :inventario_id,
                        :codigo_oracle,
                        :descricao,
                        TRUE,
                        :importacao_id,
                        'ORACLE',
                        :codigo_coopera,
                        :almoxarifado,
                        :codigo_veloz,
                        :ativo_oracle,
                        :unidade,
                        :grupo_oracle,
                        :descricao_grupo
                    )
                    ON CONFLICT (
                        inventario_id,
                        codigo_oracle
                    )
                    DO NOTHING
                    RETURNING id
                """),
                {
                    "inventario_id": inventario_id,
                    "codigo_oracle": produto["codigo_oracle"],
                    "descricao": produto["descricao"],
                    "importacao_id": importacao_id,
                    "codigo_coopera": produto["codigo_coopera"],
                    "almoxarifado": produto["almoxarifado"],
                    "codigo_veloz": produto["codigo_veloz"],
                    "ativo_oracle": produto["ativo_oracle"],
                    "unidade": produto["unidade"],
                    "grupo_oracle": produto["grupo_oracle"],
                    "descricao_grupo": produto["descricao_grupo"],
                },
            )

            produto_id = resultado.scalar_one_or_none()

            if produto_id is None:
                raise ErroImportacao(
                    "Produto Oracle já existe no inventário."
                )

            codigo_barras = produto.get("codigo_barras")

            if codigo_barras:
                db.session.execute(
                    text("""
                        INSERT INTO inventario.inventario_codigos_barras (
                            inventario_id,
                            produto_id,
                            codigo_barras,
                            importacao_id,
                            origem
                        )
                        VALUES (
                            :inventario_id,
                            :produto_id,
                            :codigo_barras,
                            :importacao_id,
                            'ORACLE'
                        )
                    """),
                    {
                        "inventario_id": inventario_id,
                        "produto_id": produto_id,
                        "codigo_barras": codigo_barras,
                        "importacao_id": importacao_id,
                    },
                )
            else:
                sem_codigo += 1

            importados += 1

        except ErroImportacao as exc:
            registrar_erro(
                importacao_id,
                produto,
                "DUPLICIDADE",
                str(exc),
            )
            erros += 1

        except Exception as exc:
            # Erros SQL podem deixar a transação inválida.
            # A exceção será tratada fora do lote, com rollback.
            raise ErroImportacao(
                f"Falha ao gravar ITEM {produto['codigo_oracle']}: {exc}"
            ) from exc

    ultimo_item = int(lote[-1]["codigo_oracle"])

    resultado = db.session.execute(
        text("""
            UPDATE inventario.inventario_importacoes
            SET
                total_importado = total_importado + :importados,
                total_erros = total_erros + :erros,
                total_sem_codigo = total_sem_codigo + :sem_codigo,
                lote_atual = lote_atual + 1,
                ultimo_item_oracle = :ultimo_item,
                atualizado_em = CURRENT_TIMESTAMP
            WHERE id = :importacao_id
              AND status = 'EXECUTANDO'
        """),
        {
            "importados": importados,
            "erros": erros,
            "sem_codigo": sem_codigo,
            "ultimo_item": ultimo_item,
            "importacao_id": importacao_id,
        },
    )

    if resultado.rowcount != 1:
        raise ErroImportacao(
            "Não foi possível atualizar o checkpoint da importação."
        )

    db.session.commit()

    logger.info(
        "Lote concluído | Importação=%s | Registros=%s | "
        "Importados=%s | Erros=%s | Sem código=%s | Último ITEM=%s",
        importacao_id,
        len(lote),
        importados,
        erros,
        sem_codigo,
        ultimo_item,
    )


def executar_importacao(importacao_id):
    if not adquirir_lock(importacao_id):
        raise ErroImportacao(
            "Já existe um worker executando esta importação."
        )

    try:
        importacao = db.session.execute(
            text("""
                SELECT
                    id,
                    inventario_id,
                    status,
                    total_oracle,
                    ultimo_item_oracle
                FROM inventario.inventario_importacoes
                WHERE id = :id
                FOR UPDATE
            """),
            {"id": importacao_id},
        ).mappings().one_or_none()

        if importacao is None:
            raise ErroImportacao("Importação não encontrada.")

        if importacao["status"] in ("CONCLUIDA", "ERRO"):
            raise ErroImportacao(
                f"Importação está no status {importacao['status']}."
            )

        inventario = db.session.get(
            Inventario,
            importacao["inventario_id"],
        )

        if inventario is None or inventario.status != "RASCUNHO":
            raise ErroImportacao(
                "O inventário precisa estar em RASCUNHO."
            )

        total_oracle = obter_total_oracle()

        if importacao["status"] == "PENDENTE":
            db.session.execute(
                text("""
                    UPDATE inventario.inventario_importacoes
                    SET
                        status = 'EXECUTANDO',
                        inicio_em = CURRENT_TIMESTAMP,
                        total_oracle = :total,
                        atualizado_em = CURRENT_TIMESTAMP
                    WHERE id = :id
                """),
                {
                    "total": total_oracle,
                    "id": importacao_id,
                },
            )
            db.session.commit()

        else:
            if importacao["total_oracle"] != total_oracle:
                raise ErroImportacao(
                    "O total de registros Oracle mudou desde o início. "
                    "A retomada automática foi bloqueada."
                )

            db.session.execute(
                text("""
                    UPDATE inventario.inventario_importacoes
                    SET atualizado_em = CURRENT_TIMESTAMP
                    WHERE id = :id
                """),
                {"id": importacao_id},
            )
            db.session.commit()

        ultimo_item = importacao["ultimo_item_oracle"] or 0

        while True:

            inventario = db.session.get(
                Inventario,
                importacao["inventario_id"],
            )

            if inventario is None or inventario.status != "RASCUNHO":
                raise ErroImportacao(
                    "Inventário deixou de estar em RASCUNHO."
                )

            lote = ler_lote_oracle(
                ultimo_item=ultimo_item,
                tamanho_lote=TAMANHO_LOTE,
            )

            if not lote:
                break

            importar_lote(
                importacao_id,
                importacao["inventario_id"],
                lote,
            )

            ultimo_item = int(lote[-1]["codigo_oracle"])

        estado_final = db.session.execute(
            text("""
                SELECT
                    total_oracle,
                    total_importado,
                    total_erros,
                    ultimo_item_oracle
                FROM inventario.inventario_importacoes
                WHERE id = :id
                FOR UPDATE
            """),
            {"id": importacao_id},
        ).mappings().one()

        processados = (
            estado_final["total_importado"]
            + estado_final["total_erros"]
        )

        if processados != estado_final["total_oracle"]:
            raise ErroImportacao(
                f"Contagem inconsistente: esperado "
                f"{estado_final['total_oracle']}, processado {processados}."
            )

        db.session.execute(
            text("""
                UPDATE inventario.inventario_importacoes
                SET
                    status = 'CONCLUIDA',
                    finalizado_em = CURRENT_TIMESTAMP,
                    atualizado_em = CURRENT_TIMESTAMP
                WHERE id = :id
            """),
            {"id": importacao_id},
        )

        db.session.commit()

        logger.info(
            "Importação %s concluída com sucesso.",
            importacao_id,
        )

    finally:
        liberar_lock(importacao_id)


def main():
    parser = argparse.ArgumentParser(
        description="Importação do catálogo Oracle para o PostgreSQL."
    )

    parser.add_argument(
        "--importacao-id",
        type=int,
        required=True,
    )

    args = parser.parse_args()

    app = create_app()

    with app.app_context():
        try:
            executar_importacao(args.importacao_id)

        except Exception as exc:
            db.session.rollback()

            logger.exception(
                "Falha na importação %s.",
                args.importacao_id,
            )

            db.session.execute(
                text("""
                    UPDATE inventario.inventario_importacoes
                    SET
                        status = 'ERRO',
                        mensagem_erro = :mensagem,
                        finalizado_em = CURRENT_TIMESTAMP,
                        atualizado_em = CURRENT_TIMESTAMP
                    WHERE id = :id
                      AND status <> 'CONCLUIDA'
                """),
                {
                    "mensagem": str(exc)[:4000],
                    "id": args.importacao_id,
                },
            )

            db.session.commit()

            raise

        finally:
            db.session.remove()


if __name__ == "__main__":
    main()
