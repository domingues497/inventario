from sqlalchemy import select, func, or_, exists

from app.extensions import db
from app.models import InventarioProduto, InventarioCodigoBarras


def listar_produtos_inventario(
    inventario_id,
    busca=None,
    pagina=1,
    por_pagina=50
):
    """
    Pesquisa todos os produtos cadastrados no inventário.

    Permite pesquisa por:
    - Descrição
    - Código Oracle
    - Código Coopera
    - Código Veloz
    - Código de barras

    Retorna os resultados paginados.
    """

    pagina = max(int(pagina), 1)
    por_pagina = min(max(int(por_pagina), 1), 100)

    filtros = [
        InventarioProduto.inventario_id == inventario_id
    ]

    termo = (busca or "").strip()

    if termo:
        padrao = f"%{termo}%"

        possui_codigo_barras = exists(
            select(1).where(
                InventarioCodigoBarras.produto_id
                == InventarioProduto.id,
                InventarioCodigoBarras.inventario_id
                == InventarioProduto.inventario_id,
                InventarioCodigoBarras.codigo_barras.ilike(padrao)
            )
        )

        filtros.append(
            or_(
                InventarioProduto.descricao.ilike(padrao),
                InventarioProduto.codigo_oracle.ilike(padrao),
                InventarioProduto.codigo_coopera.ilike(padrao),
                InventarioProduto.codigo_veloz.ilike(padrao),
                possui_codigo_barras
            )
        )

    total = db.session.scalar(
        select(func.count(InventarioProduto.id)).where(*filtros)
    ) or 0

    produtos = db.session.execute(
        select(InventarioProduto)
        .where(*filtros)
        .order_by(
            InventarioProduto.descricao.asc(),
            InventarioProduto.id.asc()
        )
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
    ).scalars().all()

    produtos_ids = [produto.id for produto in produtos]

    codigos_por_produto = {}

    if produtos_ids:
        codigos = db.session.execute(
            select(
                InventarioCodigoBarras.produto_id,
                InventarioCodigoBarras.codigo_barras
            ).where(
                InventarioCodigoBarras.inventario_id == inventario_id,
                InventarioCodigoBarras.produto_id.in_(produtos_ids)
            ).order_by(
                InventarioCodigoBarras.codigo_barras
            )
        ).all()

        for produto_id, codigo_barras in codigos:
            codigos_por_produto.setdefault(produto_id, []).append(
                codigo_barras
            )

    resultado = []

    for produto in produtos:
        resultado.append({
            "id": produto.id,
            "descricao": produto.descricao,
            "codigo_oracle": produto.codigo_oracle,
            "codigo_coopera": produto.codigo_coopera,
            "codigo_veloz": produto.codigo_veloz,
            "unidade": produto.unidade,
            "almoxarifado": produto.almoxarifado,
            "grupo_oracle": produto.grupo_oracle,
            "descricao_grupo": produto.descricao_grupo,
            "codigos_barras": codigos_por_produto.get(
                produto.id, []
            )
        })

    return {
        "success": True,
        "total": total,
        "pagina": pagina,
        "por_pagina": por_pagina,
        "total_paginas": (total + por_pagina - 1) // por_pagina,
        "produtos": resultado
    }
