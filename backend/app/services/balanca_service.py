
import socket
from decimal import Decimal, InvalidOperation

IP = "172.25.200.19"
PORTA = 23

STX = b"\x02"
ETX = b"\x03"
ENQ = b"\x05"

TIMEOUT_CONEXAO = 5
TIMEOUT_RESPOSTA = 5


def interpretar_resposta(dados):
    if not dados.startswith(STX) or not dados.endswith(ETX):
        raise ValueError("Formato de resposta da balança inválido.")

    conteudo = dados[1:-1].decode("ascii")

    if len(conteudo) != 7:
        raise ValueError(
            f"Tamanho inesperado da resposta: {conteudo!r}"
        )

    sinal = conteudo[0]
    valor = conteudo[1:]

    # Estados especiais: a balança preenche a mensagem com a letra de estado,
    # podendo ocupar inclusive a posição do sinal. Por isso são verificados
    # antes da validação do sinal.
    if sinal == "I" or valor == "IIIIII":
        return "INSTAVEL", None

    if sinal == "N" or valor == "NNNNNN":
        return "NEGATIVO", None

    if sinal == "S" or valor == "SSSSSS":
        return "SOBRECARGA", None

    if sinal not in (" ", "-"):
        raise ValueError(f"Sinal inválido: {sinal!r}")

    try:
        peso = Decimal(valor)

        if sinal == "-":
            peso = -peso

    except InvalidOperation:
        raise ValueError(f"Peso inválido: {conteudo!r}")

    if peso < 0:
        return "NEGATIVO", None

    return "ESTAVEL", peso


def consultar_peso():
    """
    Consulta a balança via TCP.

    Retorna:
        {
            "status": "ESTAVEL",
            "peso": Decimal("0.4092"),
            "unidade": "kg"
        }

    Não registra dados no banco.
    """

    try:
        with socket.create_connection(
            (IP, PORTA),
            timeout=TIMEOUT_CONEXAO
        ) as conexao:

            conexao.settimeout(TIMEOUT_RESPOSTA)

            conexao.sendall(ENQ)

            resposta = bytearray()

            while len(resposta) < 64:
                bloco = conexao.recv(64)

                if not bloco:
                    break

                resposta.extend(bloco)

                if ETX in bloco:
                    break

            if not resposta:
                raise TimeoutError(
                    "A balança não respondeu."
                )

            status, peso = interpretar_resposta(
                bytes(resposta)
            )

            return {
                "status": status,
                "peso": peso,
                "unidade": "kg"
            }

    except socket.timeout:
        raise TimeoutError(
            "Tempo esgotado na comunicação com a balança."
        )

    except ConnectionRefusedError:
        raise ConnectionError(
            "A balança recusou a conexão TCP."
        )

    except OSError as erro:
        raise ConnectionError(
            f"Falha na comunicação com a balança: {erro}"
        )
