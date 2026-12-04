import logging
import smtplib
from email.message import EmailMessage

from flask import current_app


logger = logging.getLogger(__name__)


def _destinatarios():
    """
    Lê SMTP_TO (endereços separados por vírgula).

    Quando não informado, envia para o próprio remetente (SMTP_FROM),
    garantindo que o envio funcione sem configuração extra.
    """

    bruto = current_app.config.get("SMTP_TO") or ""

    lista = [
        endereco.strip()
        for endereco in str(bruto).split(",")
        if endereco.strip()
    ]

    if not lista:
        remetente = current_app.config.get("SMTP_FROM")

        if remetente:
            lista = [remetente]

    return lista


def enviar_arquivo_coleta(nome_arquivo, conteudo, coleta_id=None):
    """
    Envia o TXT da coleta como anexo por e-mail.

    Retorna a lista de destinatários utilizados. Lança exceção quando
    o SMTP não está configurado ou o servidor recusa o envio; a rota
    da coleta trata essa falha sem impedir a finalização.
    """

    host = current_app.config.get("SMTP_HOST")
    porta = int(current_app.config.get("SMTP_PORT") or 587)
    usuario = current_app.config.get("SMTP_USERNAME")
    senha = current_app.config.get("SMTP_PASSWORD")
    remetente = current_app.config.get("SMTP_FROM") or usuario
    timeout = int(current_app.config.get("SMTP_TIMEOUT") or 30)

    if not host or not remetente:
        raise RuntimeError(
            "SMTP não configurado. Defina SMTP_HOST, SMTP_USERNAME, "
            "SMTP_PASSWORD e SMTP_FROM."
        )

    destinatarios = _destinatarios()

    if not destinatarios:
        raise RuntimeError(
            "Nenhum destinatário configurado. Defina SMTP_TO."
        )

    referencia = f" {coleta_id}" if coleta_id is not None else ""

    mensagem = EmailMessage()
    mensagem["Subject"] = f"Coleta avulsa{referencia}"
    mensagem["From"] = remetente
    mensagem["To"] = ", ".join(destinatarios)
    mensagem.set_content(
        f"Segue em anexo o arquivo da coleta avulsa{referencia}."
    )
    mensagem.add_attachment(
        conteudo.encode("utf-8"),
        maintype="text",
        subtype="plain",
        filename=nome_arquivo
    )

    if porta == 465:
        servidor = smtplib.SMTP_SSL(host, porta, timeout=timeout)
        servidor.ehlo()
    else:
        servidor = smtplib.SMTP(host, porta, timeout=timeout)
        servidor.ehlo()
        servidor.starttls()
        servidor.ehlo()

    try:
        if usuario and senha:
            servidor.login(usuario, senha)

        servidor.send_message(mensagem)

    finally:
        servidor.quit()

    logger.info(
        "Arquivo %s da coleta %s enviado para %s.",
        nome_arquivo,
        coleta_id,
        destinatarios
    )

    return destinatarios
