from app.database.oracle import get_oracle_connection


TAMANHO_LOTE = 1000


SQL_CATALOGO = """
    SELECT
        ITEMAGRO.ITEM,
        ITEMAGRO_U.CODITEMCOOPERA AS COD_COOPERA,
        ITEMAGRO_U.ALMOXARIFADO,
        ITEMAGRO_U.CODIGOVELOZ AS CODIGO_VELOZ,
        ITEMAGRO.DESCRICAO,
        ITEMAGRO.NROCODBAR AS COD_BARRAS,
        ITEMAGRO.ATIVO,
        ITEMAGRO.UNIDADE,
        ITEMAGRO.GRUPO,
        ITEMGRUPO.DESCRICAO AS DESC_GRUPO
    FROM VIASOFT.ITEMAGRO ITEMAGRO
    LEFT JOIN VIASOFT.ITEMAGRO_U ITEMAGRO_U
        ON ITEMAGRO.ITEM = ITEMAGRO_U.ITEM
    LEFT JOIN VIASOFT.ITEMGRUPO ITEMGRUPO
        ON ITEMAGRO.GRUPO = ITEMGRUPO.GRUPO
    WHERE ITEMAGRO.ITEM > :ultimo_item
    ORDER BY ITEMAGRO.ITEM ASC
"""


def normalizar_codigo(valor):
    if valor is None:
        return None

    valor = str(valor).strip()

    if not valor or valor == "0":
        return None

    return valor


def converter_registro(registro):
    return {
        "codigo_oracle": str(int(registro[0])),
        "codigo_coopera": normalizar_codigo(registro[1]),
        "almoxarifado": normalizar_codigo(registro[2]),
        "codigo_veloz": normalizar_codigo(registro[3]),
        "descricao": registro[4].strip() if registro[4] else "",
        "codigo_barras": normalizar_codigo(registro[5]),
        "ativo_oracle": registro[6],
        "unidade": registro[7],
        "grupo_oracle": normalizar_codigo(registro[8]),
        "descricao_grupo": registro[9].strip() if registro[9] else None,
    }


def ler_lote_oracle(ultimo_item=0, tamanho_lote=TAMANHO_LOTE):
    connection = None
    cursor = None

    try:
        connection = get_oracle_connection()
        cursor = connection.cursor()

        cursor.arraysize = tamanho_lote

        cursor.execute(
            SQL_CATALOGO,
            ultimo_item=ultimo_item
        )

        registros = cursor.fetchmany(tamanho_lote)

        return [
            converter_registro(registro)
            for registro in registros
        ]

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
