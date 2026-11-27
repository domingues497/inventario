
import socket
from decimal import Decimal, InvalidOperation

IP = "172.25.200.19"
PORTA = 23

STX = b"\x02"
ETX = b"\x03"
ENQ = b"\x05"




def interpretar_resposta(dados):
    print("\nResposta hexadecimal:", dados.hex(" "))
    print("Resposta bruta:", repr(dados))

    if not dados.startswith(STX) or not dados.endswith(ETX):
        raise ValueError("Formato de resposta inválido.")

    # Preserva o espaço inicial, que representa peso positivo.
    conteudo = dados[1:-1].decode("ascii")

    if len(conteudo) != 7:
        raise ValueError(
            f"Tamanho inesperado da resposta: {conteudo!r}"
        )

    sinal = conteudo[0]
    valor = conteudo[1:]

    if sinal not in (" ", "-"):
        raise ValueError(f"Sinal inválido: {sinal!r}")

    if valor == "IIIIII":
        return "INSTAVEL", None

    if valor == "NNNNNN":
        return "NEGATIVO", None

    if valor == "SSSSSS":
        return "SOBRECARGA", None

    try:
        peso = Decimal(valor)

        if sinal == "-":
            peso = -peso

    except InvalidOperation:
        raise ValueError(f"Peso inválido: {conteudo!r}")

    if peso < 0:
        return "NEGATIVO", None

    return "ESTAVEL", peso



def testar_balanca():
    print("Conectando à balança...")
    print(f"Destino: {IP}:{PORTA}")

    with socket.create_connection(
        (IP, PORTA),
        timeout=5
    ) as conexao:

        conexao.settimeout(5)

        print("Conexão TCP estabelecida.")

        # Solicita uma leitura de peso líquido.
        conexao.sendall(ENQ)

        print("Comando ENQ enviado.")
        print("Aguardando resposta...")

        resposta = bytearray()

        while len(resposta) < 64:
            bloco = conexao.recv(64)

            if not bloco:
                break

            resposta.extend(bloco)

            if ETX in bloco:
                break

        if not resposta:
            raise TimeoutError("A balança não respondeu.")

        status, peso = interpretar_resposta(bytes(resposta))

        print("\nResultado:")

        if status == "ESTAVEL":
            print("Status: PESO ESTÁVEL")
            print(f"Peso: {peso} kg")

        else:
            print("Status:", status)
            print("Nenhuma pesagem será registrada.")


if __name__ == "__main__":
    try:
        testar_balanca()

    except Exception as erro:
        print("\nERRO NA COMUNICAÇÃO:")
        print(type(erro).__name__, erro)
