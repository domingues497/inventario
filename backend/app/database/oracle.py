import os
import oracledb

from dotenv import load_dotenv

load_dotenv()


def get_oracle_connection():

    user = os.getenv("ORACLE_USER")
    password = os.getenv("ORACLE_PASSWORD")
    dsn = os.getenv("ORACLE_DSN")

    if not user or not password or not dsn:
        raise RuntimeError(
            "Configurações de conexão Oracle incompletas."
        )

    connection = oracledb.connect(
        user=user,
        password=password,
        dsn=dsn
    )

    return connection
