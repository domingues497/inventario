import argparse
import os

import oracledb

from app.database.oracle import get_oracle_connection


def conectar(usuario, senha, dsn):
    """
    Conecta ao Oracle. Quando algum parâmetro é informado na linha de
    comando, usa os valores passados (completando o que faltar com o
    .env); sem parâmetros, usa apenas as configurações do .env.
    """

    if usuario or senha or dsn:
        usuario = usuario or os.getenv("ORACLE_USER")
        senha = senha or os.getenv("ORACLE_PASSWORD")
        dsn = dsn or os.getenv("ORACLE_DSN")

        if not usuario or not senha or not dsn:
            raise RuntimeError(
                "Configure ORACLE_USER, ORACLE_PASSWORD e ORACLE_DSN, "
                "ou informe usuário, senha e DSN nos argumentos."
            )

        return oracledb.connect(user=usuario, password=senha, dsn=dsn)

    return get_oracle_connection()


def main():
    parser = argparse.ArgumentParser(
        description="Testa a conexão com o Oracle."
    )
    parser.add_argument("-u", "--user", help="Usuário Oracle")
    parser.add_argument("-p", "--password", help="Senha do usuário")
    parser.add_argument("-d", "--dsn", help="DSN do Oracle")
    argumentos = parser.parse_args()

    try:
        connection = conectar(
            argumentos.user,
            argumentos.password,
            argumentos.dsn
        )

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                SYS_CONTEXT('USERENV', 'SESSION_USER'),
                SYS_CONTEXT('USERENV', 'CURRENT_SCHEMA'),
                SYS_CONTEXT('USERENV', 'SERVICE_NAME')
            FROM DUAL
        """)

        resultado = cursor.fetchone()

        print("CONEXÃO ORACLE REALIZADA COM SUCESSO")
        print("Usuário:", resultado[0])
        print("Schema atual:", resultado[1])
        print("Service Name:", resultado[2])

        cursor.close()
        connection.close()

    except Exception as erro:
        print("ERRO NA CONEXÃO ORACLE:")
        print(str(erro))


if __name__ == "__main__":
    main()
