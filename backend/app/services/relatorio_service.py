from datetime import datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy import select, func

from app.extensions import db
from app.models import (
    Inventario,
    Setor,
    InventarioContagem,
    InventarioContagemItem,
    InventarioLeitura,
    InventarioProduto,
)


def _formatar_quantidade(valor):
    """
    Formata a quantidade para o arquivo TXT.

    Usa ponto como separador decimal e remove zeros à direita,
    conforme definido para a exportação.
    """
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, TypeError):
        return "0"

    return format(numero.normalize(), "f")


def relatorio_primeira_contagem(inventario_id, setor_id=None):
    """
    Monta o relatório da primeira contagem de um inventário.

    Quando setor_id é informado, restringe ao setor.
    Caso contrário, consolida todos os setores do inventário.

    O relatório é agrupado pelo código efetivamente lido na contagem
    (código de barras, Coopera ou Veloz), nunca pelo código Oracle.
    Assim, um mesmo produto lido por tipos de código diferentes gera
    linhas distintas, cada uma somando apenas as suas próprias leituras.
    """

    inventario = db.session.get(Inventario, inventario_id)

    if not inventario:
        raise ValueError("Inventário não encontrado.")

    setor = None

    if setor_id is not None:
        setor = db.session.get(Setor, setor_id)

        if not setor:
            raise ValueError("Setor não encontrado.")

    filtros = [
        InventarioContagem.inventario_id == inventario_id,
        InventarioContagem.tipo == "PRIMEIRA",
    ]

    if setor_id is not None:
        filtros.append(InventarioContagem.setor_id == setor_id)

    consolidado = (
        select(
            InventarioLeitura.codigo_lido.label("codigo_lido"),
            func.min(
                InventarioContagemItem.produto_id
            ).label("produto_id"),
            func.coalesce(
                func.sum(InventarioLeitura.quantidade), 0
            ).label("quantidade"),
        )
        .select_from(InventarioContagem)
        .join(
            InventarioContagemItem,
            InventarioContagemItem.contagem_id == InventarioContagem.id
        )
        .join(
            InventarioLeitura,
            (
                InventarioLeitura.contagem_item_id
                == InventarioContagemItem.id
            )
            & (InventarioLeitura.status == "ATIVA")
        )
        .where(*filtros)
        .group_by(InventarioLeitura.codigo_lido)
        .having(func.sum(InventarioLeitura.quantidade) > 0)
        .subquery()
    )

    resultados = db.session.execute(
        select(
            InventarioProduto,
            consolidado.c.codigo_lido,
            consolidado.c.quantidade,
        )
        .join(
            consolidado,
            consolidado.c.produto_id == InventarioProduto.id
        )
        .order_by(
            InventarioProduto.descricao,
            consolidado.c.codigo_lido
        )
    ).all()

    produtos = []
    total_unidades = Decimal("0")

    for produto, codigo_lido, quantidade in resultados:
        quantidade = Decimal(str(quantidade))
        total_unidades += quantidade

        produtos.append({
            "produto_id": produto.id,
            "codigo_lido": codigo_lido,
            "codigo_principal": codigo_lido,
            "descricao": produto.descricao,
            "unidade": produto.unidade,
            "grupo": produto.grupo_oracle,
            "descricao_grupo": produto.descricao_grupo,
            "cadastrado_oracle": produto.cadastrado_oracle,
            "quantidade": str(quantidade),
            "quantidade_txt": _formatar_quantidade(quantidade),
        })

    return {
        "success": True,
        "inventario": {
            "id": inventario.id,
            "codigo": inventario.codigo,
            "descricao": inventario.descricao,
            "status": inventario.status,
        },
        "setor": (
            {
                "id": setor.id,
                "codigo": setor.codigo,
                "nome": setor.nome,
            }
            if setor
            else None
        ),
        "total_produtos": len(produtos),
        "total_unidades": str(total_unidades),
        "produtos": produtos,
    }


def gerar_txt_primeira_contagem(inventario_id, setor_id=None):
    """
    Gera o conteúdo TXT da primeira contagem.

    Cada linha contém o código principal do produto e a quantidade
    consolidada, separados por vírgula, com ponto como separador
    decimal. O arquivo não possui cabeçalho.
    """

    relatorio = relatorio_primeira_contagem(inventario_id, setor_id)

    linhas = []

    for produto in relatorio["produtos"]:
        codigo = produto["codigo_principal"]

        if not codigo:
            continue

        linhas.append(
            f"{codigo},{produto['quantidade_txt']}"
        )

    conteudo = "\n".join(linhas)

    if conteudo:
        conteudo += "\n"

    momento = datetime.now().strftime("%Y%m%d_%H%M%S")

    partes = [
        "primeira_contagem",
        str(relatorio["inventario"]["codigo"] or inventario_id),
    ]

    if relatorio["setor"]:
        partes.append(str(relatorio["setor"]["codigo"] or setor_id))

    partes.append(momento)

    nome_arquivo = "_".join(partes) + ".txt"

    return nome_arquivo, conteudo, relatorio
