from app.database.oracle import get_oracle_connection

try:
    connection = get_oracle_connection()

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
