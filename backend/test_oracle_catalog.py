from app.database.oracle import get_oracle_connection

SQL = """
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
    ORDER BY ITEMAGRO.ITEM ASC
"""

connection = None
cursor = None

try:
    connection = get_oracle_connection()
    cursor = connection.cursor()

    print("CONSULTANDO CATÁLOGO VIASOFT...")

    cursor.execute(f"""
        SELECT COUNT(*)
        FROM ({SQL})
    """)

    total = cursor.fetchone()[0]

    print(f"Total de produtos encontrados: {total}")

    cursor.execute(SQL)

    print("\nPRIMEIROS 5 PRODUTOS:")

    for row in cursor.fetchmany(5):
        print(row)

    print("\nPRODUTOS COM CÓDIGO VELOZ:")

    cursor.execute("""
        SELECT
            ITEM,
            CODITEMCOOPERA,
            CODIGOVELOZ
        FROM VIASOFT.ITEMAGRO_U
        WHERE CODIGOVELOZ IS NOT NULL
          AND CODIGOVELOZ <> 0
    """)

    for row in cursor.fetchall():
        print(row)

    print("\nCONSULTA DO CATÁLOGO CONCLUÍDA COM SUCESSO")

except Exception as erro:
    print("\nERRO AO CONSULTAR CATÁLOGO:")
    print(str(erro))
    raise

finally:
    if cursor:
        cursor.close()

    if connection:
        connection.close()
