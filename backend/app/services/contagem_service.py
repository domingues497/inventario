from decimal import Decimal, InvalidOperation

from sqlalchemy import select, func, or_, exists

from app.extensions import db

from app.models import (
    Inventario,
    Setor,
    InventarioSetor,
    InventarioAuditoria,
    InventarioContagem,
    InventarioContagemItem,
    InventarioLeitura,
    InventarioProduto,
    InventarioCodigoBarras,
    InventarioRecontagemProduto,
)


def _auditar(
    inventario_id,
    usuario_id,
    operacao,
    entidade,
    entidade_id=None,
    detalhes=None
):
    db.session.add(
        InventarioAuditoria(
            inventario_id=inventario_id,
            usuario_id=usuario_id,
            operacao=operacao,
            entidade=entidade,
            entidade_id=entidade_id,
            detalhes=detalhes or {}
        )
    )


def _validar_setor_ativo(inventario_id, setor_id):
    setor = db.session.execute(
        select(Setor).where(
            Setor.id == setor_id,
            Setor.ativo.is_(True)
        )
    ).scalar_one_or_none()

    if not setor:
        raise ValueError("Setor inexistente ou inativo.")

    associacao = db.session.execute(
        select(InventarioSetor).where(
            InventarioSetor.inventario_id == inventario_id,
            InventarioSetor.setor_id == setor_id,
            InventarioSetor.ativo.is_(True)
        )
    ).scalar_one_or_none()

    if not associacao:
        raise ValueError(
            "O setor não está associado ativamente a este inventário."
        )

    return setor


def _validar_inventario_aberto(inventario_id, bloquear=False):
    consulta = select(Inventario).where(
        Inventario.id == inventario_id
    )

    if bloquear:
        consulta = consulta.with_for_update()

    inventario = db.session.execute(
        consulta
    ).scalar_one_or_none()

    if not inventario:
        raise ValueError("Inventário não encontrado.")

    if inventario.status != "ABERTO":
        raise ValueError(
            "O inventário não está aberto para contagem."
        )

    return inventario

def _localizar_produtos_por_codigo(
    inventario_id,
    codigo,
    tipo_codigo
):
    """
    Localiza produtos por código de barras, Coopera ou Veloz.
    Não mistura os tipos de identificação.
    """

    tipo_codigo = str(tipo_codigo or "").strip().upper()
    codigo = str(codigo or "").strip()

    if tipo_codigo == "BARCODE":
        consulta = (
            select(InventarioProduto)
            .join(
                InventarioCodigoBarras,
                InventarioCodigoBarras.produto_id
                == InventarioProduto.id
            )
            .where(
                InventarioProduto.inventario_id == inventario_id,
                InventarioCodigoBarras.inventario_id == inventario_id,
                InventarioCodigoBarras.codigo_barras == codigo
            )
        )

    elif tipo_codigo == "COOPERA":
        consulta = select(InventarioProduto).where(
            InventarioProduto.inventario_id == inventario_id,
            InventarioProduto.codigo_coopera == codigo
        )

    elif tipo_codigo == "VELOZ":
        consulta = select(InventarioProduto).where(
            InventarioProduto.inventario_id == inventario_id,
            InventarioProduto.codigo_veloz == codigo
        )

    else:
        raise ValueError(
            "Tipo de código inválido. Utilize BARCODE, COOPERA ou VELOZ."
        )

    return db.session.execute(
        consulta.order_by(InventarioProduto.id)
    ).scalars().unique().all()

def iniciar_primeira_contagem(
    inventario_id,
    setor_id,
    operador_id,
    observacao=None
):
    """
    Inicia a primeira contagem de um setor.

    Só permite uma primeira contagem por setor e inventário.
    """

    try:
        inventario = _validar_inventario_aberto(
            inventario_id,
            bloquear=True
        )

        setor = _validar_setor_ativo(
            inventario_id,
            setor_id
        )

        existente = db.session.execute(
            select(InventarioContagem).where(
                InventarioContagem.inventario_id == inventario_id,
                InventarioContagem.setor_id == setor_id,
                InventarioContagem.tipo == "PRIMEIRA"
            )
        ).scalar_one_or_none()

        if existente:
            raise ValueError(
                "Já existe uma primeira contagem para este setor."
            )

        contagem = InventarioContagem(
            inventario_id=inventario_id,
            setor_id=setor_id,
            contagem_origem_id=None,
            tipo="PRIMEIRA",
            numero_etapa=1,
            status="ABERTA",
            operador_id=operador_id,
            observacao=observacao
        )

        db.session.add(contagem)
        db.session.flush()

        _auditar(
            inventario_id=inventario_id,
            usuario_id=operador_id,
            operacao="CONTAGEM_INICIADA",
            entidade="INVENTARIO_CONTAGEM",
            entidade_id=contagem.id,
            detalhes={
                "tipo": "PRIMEIRA",
                "setor_id": setor_id,
                "setor": setor.nome,
                "inventario": inventario.codigo
            }
        )

        db.session.commit()

        return {
            "success": True,
            "message": "Primeira contagem iniciada.",
            "contagem": contagem.to_dict()
        }

    except Exception:
        db.session.rollback()
        raise


def registrar_leitura(
    contagem_id,
    codigo_barras,
    operador_id,
    tipo_codigo,
    produto_id=None,
    tipo_leitura="UNITARIA",
    quantidade=1
):
    """
    Registra uma leitura física individual.

    Se o código estiver duplicado, exige produto_id.
    Se um código de barras não existir na primeira contagem, cria produto provisório.
    Cada leitura UNITARIA ativa representa uma unidade.
    Leitura BALANCA registra a quantidade em peso (kg).
    """

    codigo_barras = str(codigo_barras or "").strip()
    
    tipo_codigo = str(tipo_codigo or "").strip().upper()

    if tipo_codigo not in ("BARCODE", "COOPERA", "VELOZ"):
       raise ValueError(
            "Tipo de código inválido. Utilize BARCODE, COOPERA ou VELOZ."
       )

    if not codigo_barras:
        raise ValueError("Informe um código válido.")

    if len(codigo_barras) > 50:
        raise ValueError(
            "O código informado ultrapassa 50 caracteres."
        )

    tipo_leitura = str(tipo_leitura or "UNITARIA").strip().upper()

    if tipo_leitura not in ("UNITARIA", "BALANCA"):
        raise ValueError("Tipo de leitura inválido.")

    try:
        quantidade = Decimal(str(quantidade))
    except (InvalidOperation, TypeError):
        raise ValueError("Quantidade inválida.")

    if quantidade <= 0:
        raise ValueError("A quantidade deve ser maior que zero.")

    try:
        # Serializa as leituras da mesma contagem.
        contagem = db.session.execute(
            select(InventarioContagem)
            .where(InventarioContagem.id == contagem_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not contagem:
            raise ValueError("Contagem não encontrada.")

        if contagem.status != "ABERTA":
            raise ValueError(
                "Esta contagem não está aberta."
            )

        _validar_inventario_aberto(
            contagem.inventario_id
        )

        _validar_setor_ativo(
            contagem.inventario_id,
            contagem.setor_id
        )

        # Localiza produtos conforme o tipo de código informado.
        produtos = _localizar_produtos_por_codigo(
            inventario_id=contagem.inventario_id,
            codigo=codigo_barras,
            tipo_codigo=tipo_codigo
        )

        # Código desconhecido: cria cadastro provisório.
        if not produtos:
            if contagem.tipo == "RECONTAGEM":
                raise ValueError(
                    "Código não cadastrado. "
                    "Na recontagem, somente produtos previamente "
                    "selecionados pelo gestor podem ser conferidos."
                )


            if tipo_codigo != "BARCODE":
                raise ValueError(
                    f"Código {tipo_codigo} não cadastrado no inventário. "
                    "Verifique o código informado."
                )

            if produto_id is not None:
                raise ValueError(
                    "O produto selecionado não corresponde ao código lido."
                )

            produto = InventarioProduto(
                inventario_id=contagem.inventario_id,
                codigo_oracle=None,
                descricao=(
                    "PRODUTO NÃO CADASTRADO - "
                    + codigo_barras
                ),
                cadastrado_oracle=False,
                origem_cadastro="NAO_CADASTRADO",
                importacao_id=None
            )

            db.session.add(produto)
            db.session.flush()

            codigo = InventarioCodigoBarras(
                inventario_id=contagem.inventario_id,
                produto_id=produto.id,
                codigo_barras=codigo_barras,
                importacao_id=None,
                origem="LEITURA"
            )

            db.session.add(codigo)
            db.session.flush()

            _auditar(
                inventario_id=contagem.inventario_id,
                usuario_id=operador_id,
                operacao="PRODUTO_NAO_CADASTRADO_CRIADO",
                entidade="INVENTARIO_PRODUTO",
                entidade_id=produto.id,
                detalhes={
                    "codigo_barras": codigo_barras,
                    "tipo_codigo": tipo_codigo,
                    "descricao": produto.descricao,
                    "contagem_id": contagem.id
                }
            )

        # Código duplicado: exige seleção explícita.
        elif len(produtos) > 1 and produto_id is None:
            resposta = {
                "success": True,
                "status": "SELECAO_NECESSARIA",
                "message": (
                    "Este código está associado a mais de um produto. "
                    "Selecione o produto correto."
                ),
                "codigo": codigo_barras,
                "tipo_codigo": tipo_codigo,
                "produtos": [
                    {
                        "produto_id": p.id,
                        "item_oracle": p.codigo_oracle,
                        "codigo_coopera": p.codigo_coopera,
                        "codigo_veloz": p.codigo_veloz,
                        "descricao": p.descricao,
                        "codigo": codigo_barras,
                        "tipo_codigo": tipo_codigo,
                        "unidade": p.unidade,
                        "grupo": p.grupo_oracle,
                        "descricao_grupo": p.descricao_grupo
                    }
                    for p in produtos
                ]
            }

            db.session.rollback()
            return resposta

        else:
            if produto_id is not None:
                produto = next(
                    (
                        p for p in produtos
                        if p.id == produto_id
                    ),
                    None
                )

                if produto is None:
                    raise ValueError(
                        "O produto selecionado não corresponde "
                        "ao código de barras."
                    )
            else:
                produto = produtos[0]

        # Na recontagem, somente produtos selecionados
        # pelo gestor podem receber leituras.
        if contagem.tipo == "RECONTAGEM":
            produto_selecionado = db.session.execute(
                select(InventarioRecontagemProduto.id).where(
                    InventarioRecontagemProduto.contagem_id
                    == contagem.id,
                    InventarioRecontagemProduto.produto_id
                    == produto.id
                )
            ).scalar_one_or_none()

            if produto_selecionado is None:
                raise ValueError(
                    "Este produto não foi selecionado para "
                    "esta etapa de recontagem."
                )

        # Procura ou cria o item da contagem.
        item = db.session.execute(
            select(InventarioContagemItem).where(
                InventarioContagemItem.contagem_id == contagem.id,
                InventarioContagemItem.produto_id == produto.id
            ).with_for_update()
        ).scalar_one_or_none()

        if item is None:
            item = InventarioContagemItem(
                contagem_id=contagem.id,
                inventario_id=contagem.inventario_id,
                setor_id=contagem.setor_id,
                produto_id=produto.id
            )

            db.session.add(item)
            db.session.flush()

        # Leitura UNITARIA representa uma unidade; BALANCA usa o peso informado.
        leitura = InventarioLeitura(
            contagem_item_id=item.id,
            operador_id=operador_id,
            codigo_lido=codigo_barras,
            quantidade=quantidade,
            tipo_leitura=tipo_leitura,
            status="ATIVA"
        )

        db.session.add(leitura)
        db.session.flush()

        _auditar(
            inventario_id=contagem.inventario_id,
            usuario_id=operador_id,
            operacao="LEITURA_REGISTRADA",
            entidade="INVENTARIO_LEITURA",
            entidade_id=leitura.id,
            detalhes={
                "contagem_id": contagem.id,
                "contagem_item_id": item.id,
                "produto_id": produto.id,
                "codigo": codigo_barras,
                "tipo_codigo": tipo_codigo,
                "tipo_leitura": tipo_leitura,
                "quantidade": str(quantidade)
            }
        )

        quantidade = db.session.scalar(
            select(func.coalesce(func.sum(InventarioLeitura.quantidade), 0)).where(
                InventarioLeitura.contagem_item_id == item.id,
                InventarioLeitura.status == "ATIVA"
            )
        )

        db.session.commit()

        return {
            "success": True,
            "status": "LEITURA_REGISTRADA",
            "message": "Leitura registrada com sucesso.",
            "leitura": leitura.to_dict(),
            "produto": {
                "id": produto.id,
                "codigo_oracle": produto.codigo_oracle,
                "codigo_coopera": produto.codigo_coopera,
                "codigo_veloz": produto.codigo_veloz,
                "descricao": produto.descricao,
                "unidade": produto.unidade,
                "grupo": produto.grupo_oracle,
                "descricao_grupo": produto.descricao_grupo,
                "cadastrado_oracle": produto.cadastrado_oracle
            },
            "quantidade_contada": str(quantidade)
        }

    except Exception:
        db.session.rollback()
        raise


def consultar_contagem(contagem_id):
    """
    Retorna os produtos da contagem e suas quantidades ativas.
    Na recontagem, considera todos os produtos selecionados pelo gestor,
    inclusive aqueles que ainda não receberam nenhuma leitura.
    """

    contagem = db.session.execute(
        select(InventarioContagem).where(
            InventarioContagem.id == contagem_id
        )
    ).scalar_one_or_none()

    if not contagem:
        raise ValueError("Contagem não encontrada.")

    if contagem.tipo == "RECONTAGEM":
        resultados = db.session.execute(
            select(
                InventarioContagemItem,
                InventarioProduto,
                func.coalesce(func.sum(InventarioLeitura.quantidade), 0).label("quantidade")
            )
            .select_from(InventarioRecontagemProduto)
            .join(
                InventarioProduto,
                (
                    InventarioProduto.id
                    == InventarioRecontagemProduto.produto_id
                )
                & (
                    InventarioProduto.inventario_id
                    == InventarioRecontagemProduto.inventario_id
                )
            )
            .outerjoin(
                InventarioContagemItem,
                (
                    InventarioContagemItem.contagem_id
                    == InventarioRecontagemProduto.contagem_id
                )
                & (
                    InventarioContagemItem.produto_id
                    == InventarioRecontagemProduto.produto_id
                )
            )
            .outerjoin(
                InventarioLeitura,
                (
                    InventarioLeitura.contagem_item_id
                    == InventarioContagemItem.id
                )
                & (InventarioLeitura.status == "ATIVA")
            )
            .where(
                InventarioRecontagemProduto.contagem_id == contagem_id
            )
            .group_by(
                InventarioContagemItem.id,
                InventarioProduto.id
            )
            .order_by(InventarioProduto.descricao)
        ).all()

    else:
        # Mantém o comportamento original da primeira contagem.
        resultados = db.session.execute(
            select(
                InventarioContagemItem,
                InventarioProduto,
                func.coalesce(func.sum(InventarioLeitura.quantidade), 0).label("quantidade")
            )
            .join(
                InventarioProduto,
                InventarioProduto.id
                == InventarioContagemItem.produto_id
            )
            .outerjoin(
                InventarioLeitura,
                (
                    InventarioLeitura.contagem_item_id
                    == InventarioContagemItem.id
                )
                & (InventarioLeitura.status == "ATIVA")
            )
            .where(
                InventarioContagemItem.contagem_id == contagem_id
            )
            .group_by(
                InventarioContagemItem.id,
                InventarioProduto.id
            )
            .order_by(InventarioProduto.descricao)
        ).all()

    produtos = []
    total_unidades = Decimal("0")

    for item, produto, quantidade in resultados:
        total_unidades += quantidade

        codigos = db.session.execute(
            select(InventarioCodigoBarras.codigo_barras)
            .where(
                InventarioCodigoBarras.inventario_id == contagem.inventario_id,
                InventarioCodigoBarras.produto_id == produto.id
            )
            .order_by(InventarioCodigoBarras.codigo_barras)
        ).scalars().all()

        leituras = []

        if item is not None:
            leituras = db.session.execute(
                select(InventarioLeitura)
                .where(
                    InventarioLeitura.contagem_item_id == item.id,
                    InventarioLeitura.status == "ATIVA"
                )
                .order_by(
                    InventarioLeitura.lida_em.desc(),
                    InventarioLeitura.id.desc()
                )
            ).scalars().all()

        produtos.append({
            "contagem_item_id": item.id if item else None,
            "produto_id": produto.id,
            "codigo_oracle": produto.codigo_oracle,
            "codigo_coopera": produto.codigo_coopera,
            "codigo_veloz": produto.codigo_veloz,
            "descricao": produto.descricao,
            "codigos_barras": codigos,
            "unidade": produto.unidade,
            "grupo": produto.grupo_oracle,
            "descricao_grupo": produto.descricao_grupo,
            "cadastrado_oracle": produto.cadastrado_oracle,
            "quantidade": str(quantidade),
            "leituras": [leitura.to_dict() for leitura in leituras]
        })

    return {
        "success": True,
        "contagem": contagem.to_dict(),
        "total_produtos": len(produtos),
        "total_unidades": str(total_unidades),
        "produtos": produtos
    }

def desfazer_ultima_leitura(contagem_id, operador_id):
    """
    Desfaz a leitura ativa mais recente de uma contagem.
    Preserva o registro e altera seu status para DESFEITA.
    """

    try:
        contagem = db.session.execute(
            select(InventarioContagem)
            .where(InventarioContagem.id == contagem_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not contagem:
            raise ValueError("Contagem não encontrada.")

        if contagem.status != "ABERTA":
            raise ValueError("Esta contagem não está aberta.")

        _validar_inventario_aberto(contagem.inventario_id)
        _validar_setor_ativo(
            contagem.inventario_id,
            contagem.setor_id
        )

        leitura = db.session.execute(
            select(InventarioLeitura)
            .join(
                InventarioContagemItem,
                InventarioContagemItem.id
                == InventarioLeitura.contagem_item_id
            )
            .where(
                InventarioContagemItem.contagem_id == contagem.id,
                InventarioLeitura.status == "ATIVA"
            )
            .order_by(
                InventarioLeitura.lida_em.desc(),
                InventarioLeitura.id.desc()
            )
            .limit(1)
            .with_for_update(of=InventarioLeitura)
        ).scalar_one_or_none()

        if not leitura:
            raise ValueError(
                "Não existem leituras ativas para desfazer."
            )

        item = db.session.get(
            InventarioContagemItem,
            leitura.contagem_item_id
        )

        leitura.status = "DESFEITA"
        leitura.alterada_por = operador_id
        leitura.alterada_em = func.now()
        leitura.motivo = "Desfeita pelo operador"

        quantidade = db.session.scalar(
            select(func.coalesce(func.sum(InventarioLeitura.quantidade), 0)).where(
                InventarioLeitura.contagem_item_id == item.id,
                InventarioLeitura.status == "ATIVA"
            )
        )

        _auditar(
            inventario_id=contagem.inventario_id,
            usuario_id=operador_id,
            operacao="LEITURA_DESFEITA",
            entidade="INVENTARIO_LEITURA",
            entidade_id=leitura.id,
            detalhes={
                "contagem_id": contagem.id,
                "contagem_item_id": item.id,
                "produto_id": item.produto_id,
                "codigo_lido": leitura.codigo_lido,
                "quantidade_restante": str(quantidade)
            }
        )

        db.session.commit()

        return {
            "success": True,
            "message": "Última leitura desfeita com sucesso.",
            "leitura": leitura.to_dict(),
            "quantidade_contada": str(quantidade)
        }

    except Exception:
        db.session.rollback()
        raise


def remover_leitura(
    contagem_id,
    leitura_id,
    operador_id,
    motivo
):
    """
    Remove logicamente uma leitura específica.
    Exige justificativa e preserva o histórico.
    """

    motivo = str(motivo or "").strip()

    if not motivo:
        raise ValueError(
            "Informe a justificativa para remover a leitura."
        )

    if len(motivo) > 2000:
        raise ValueError(
            "A justificativa ultrapassa 2000 caracteres."
        )

    try:
        contagem = db.session.execute(
            select(InventarioContagem)
            .where(InventarioContagem.id == contagem_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not contagem:
            raise ValueError("Contagem não encontrada.")

        if contagem.status != "ABERTA":
            raise ValueError("Esta contagem não está aberta.")

        _validar_inventario_aberto(contagem.inventario_id)
        _validar_setor_ativo(
            contagem.inventario_id,
            contagem.setor_id
        )

        leitura = db.session.execute(
            select(InventarioLeitura)
            .join(
                InventarioContagemItem,
                InventarioContagemItem.id
                == InventarioLeitura.contagem_item_id
            )
            .where(
                InventarioContagemItem.contagem_id == contagem.id,
                InventarioLeitura.id == leitura_id,
                InventarioLeitura.status == "ATIVA"
            )
            .with_for_update(of=InventarioLeitura)
        ).scalar_one_or_none()

        if not leitura:
            raise ValueError(
                "Leitura ativa não encontrada nesta contagem."
            )

        item = db.session.get(
            InventarioContagemItem,
            leitura.contagem_item_id
        )

        leitura.status = "REMOVIDA"
        leitura.alterada_por = operador_id
        leitura.alterada_em = func.now()
        leitura.motivo = motivo

        quantidade = db.session.scalar(
            select(func.coalesce(func.sum(InventarioLeitura.quantidade), 0)).where(
                InventarioLeitura.contagem_item_id == item.id,
                InventarioLeitura.status == "ATIVA"
            )
        )

        _auditar(
            inventario_id=contagem.inventario_id,
            usuario_id=operador_id,
            operacao="LEITURA_REMOVIDA",
            entidade="INVENTARIO_LEITURA",
            entidade_id=leitura.id,
            detalhes={
                "contagem_id": contagem.id,
                "contagem_item_id": item.id,
                "produto_id": item.produto_id,
                "codigo_lido": leitura.codigo_lido,
                "motivo": motivo,
                "quantidade_restante": str(quantidade)
            }
        )

        db.session.commit()

        return {
            "success": True,
            "message": "Leitura removida com sucesso.",
            "leitura": leitura.to_dict(),
            "quantidade_contada": str(quantidade)
        }

    except Exception:
        db.session.rollback()
        raise


def finalizar_primeira_contagem(contagem_id, operador_id):
    """
    Finaliza uma primeira contagem, preservando todas as leituras
    e registrando a operação na auditoria.
    """

    try:
        contagem = db.session.execute(
            select(InventarioContagem)
            .where(
                InventarioContagem.id == contagem_id,
                InventarioContagem.tipo == "PRIMEIRA"
            )
            .with_for_update()
        ).scalar_one_or_none()

        if not contagem:
            raise ValueError("Primeira contagem não encontrada.")

        if contagem.status != "ABERTA":
            raise ValueError(
                "Somente contagens abertas podem ser finalizadas."
            )

        _validar_inventario_aberto(contagem.inventario_id)

        _validar_setor_ativo(
            contagem.inventario_id,
            contagem.setor_id
        )

        contagem.status = "FINALIZADA"
        contagem.finalizada_em = func.now()

        _auditar(
            inventario_id=contagem.inventario_id,
            usuario_id=operador_id,
            operacao="CONTAGEM_FINALIZADA",
            entidade="INVENTARIO_CONTAGEM",
            entidade_id=contagem.id,
            detalhes={
                "tipo": contagem.tipo,
                "numero_etapa": contagem.numero_etapa,
                "setor_id": contagem.setor_id,
                "operador_id": operador_id
            }
        )

        db.session.commit()

        return {
            "success": True,
            "message": "Primeira contagem finalizada com sucesso.",
            "contagem": contagem.to_dict()
        }

    except Exception:
        db.session.rollback()
        raise

def listar_recontagens(inventario_id, setor_id):
    """
    Lista as recontagens de um setor, da etapa mais recente
    para a mais antiga.
    """

    recontagens = db.session.execute(
        select(InventarioContagem).where(
            InventarioContagem.inventario_id == inventario_id,
            InventarioContagem.setor_id == setor_id,
            InventarioContagem.tipo == "RECONTAGEM"
        ).order_by(
            InventarioContagem.numero_etapa.desc()
        )
    ).scalars().all()

    return {
        "success": True,
        "total": len(recontagens),
        "recontagens": [
            contagem.to_dict() for contagem in recontagens
        ]
    }


def listar_produtos_para_recontagem(
    inventario_id,
    setor_id,
    busca=None,
    pagina=1,
    por_pagina=50
):
    """
    Lista os produtos disponíveis para recontagem em um setor.

    Considera somente os produtos que possuem leitura ativa na
    primeira contagem do setor, aplicando o mesmo critério do
    relatório. A primeira contagem precisa estar finalizada.
    """

    pagina = max(int(pagina), 1)
    por_pagina = min(max(int(por_pagina), 1), 100)

    contagem_origem = db.session.execute(
        select(InventarioContagem).where(
            InventarioContagem.inventario_id == inventario_id,
            InventarioContagem.setor_id == setor_id,
            InventarioContagem.tipo == "PRIMEIRA"
        )
    ).scalar_one_or_none()

    if not contagem_origem:
        raise ValueError(
            "Não existe primeira contagem para este setor."
        )

    if contagem_origem.status != "FINALIZADA":
        raise ValueError(
            "A primeira contagem precisa estar finalizada "
            "para iniciar a recontagem."
        )

    filtros = [
        InventarioContagemItem.contagem_id == contagem_origem.id,
        InventarioProduto.inventario_id == inventario_id
    ]

    termo = (busca or "").strip()

    if termo:
        padrao = f"%{termo}%"

        filtros.append(
            or_(
                InventarioProduto.descricao.ilike(padrao),
                InventarioProduto.codigo_oracle.ilike(padrao),
                InventarioProduto.codigo_coopera.ilike(padrao),
                InventarioProduto.codigo_veloz.ilike(padrao),
                exists(
                    select(1).where(
                        InventarioCodigoBarras.inventario_id
                        == inventario_id,
                        InventarioCodigoBarras.produto_id
                        == InventarioProduto.id,
                        InventarioCodigoBarras.codigo_barras.ilike(padrao)
                    )
                )
            )
        )

    consolidado = (
        select(
            InventarioProduto.id.label("produto_id"),
            func.coalesce(
                func.sum(InventarioLeitura.quantidade), 0
            ).label("quantidade")
        )
        .select_from(InventarioContagemItem)
        .join(
            InventarioProduto,
            InventarioProduto.id == InventarioContagemItem.produto_id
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
        .group_by(InventarioProduto.id)
        .having(func.sum(InventarioLeitura.quantidade) > 0)
        .subquery()
    )

    total = db.session.scalar(
        select(func.count()).select_from(consolidado)
    ) or 0

    resultados = db.session.execute(
        select(InventarioProduto, consolidado.c.quantidade)
        .join(
            consolidado,
            consolidado.c.produto_id == InventarioProduto.id
        )
        .order_by(
            InventarioProduto.descricao.asc(),
            InventarioProduto.id.asc()
        )
        .offset((pagina - 1) * por_pagina)
        .limit(por_pagina)
    ).all()

    produtos_ids = [produto.id for produto, _ in resultados]

    codigos_por_produto = {}

    if produtos_ids:
        linhas = db.session.execute(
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

        for produto_id, codigo in linhas:
            codigos_por_produto.setdefault(produto_id, []).append(
                codigo
            )

    produtos = []

    for produto, quantidade in resultados:
        codigos_barras = codigos_por_produto.get(produto.id, [])

        produtos.append({
            "produto_id": produto.id,
            "codigo_principal": (
                produto.codigo_oracle
                or produto.codigo_coopera
                or produto.codigo_veloz
                or (codigos_barras[0] if codigos_barras else None)
            ),
            "codigo_oracle": produto.codigo_oracle,
            "codigo_coopera": produto.codigo_coopera,
            "codigo_veloz": produto.codigo_veloz,
            "codigos_barras": codigos_barras,
            "descricao": produto.descricao,
            "unidade": produto.unidade,
            "grupo": produto.grupo_oracle,
            "descricao_grupo": produto.descricao_grupo,
            "cadastrado_oracle": produto.cadastrado_oracle,
            "quantidade_primeira": str(quantidade)
        })

    return {
        "success": True,
        "contagem_origem_id": contagem_origem.id,
        "total": total,
        "pagina": pagina,
        "por_pagina": por_pagina,
        "total_paginas": (total + por_pagina - 1) // por_pagina,
        "produtos": produtos
    }


def iniciar_recontagem(
    contagem_origem_id,
    operador_id,
    produto_ids,
    observacao=None
):
    """
    Cria uma etapa de recontagem e registra os produtos
    selecionados pelo gestor, preservando o histórico.
    """

    try:
        if not isinstance(produto_ids, list) or not produto_ids:
            raise ValueError(
                "Selecione pelo menos um produto para a recontagem."
            )

        ids_normalizados = []

        for produto_id in produto_ids:
            if isinstance(produto_id, bool):
                raise ValueError("ID de produto inválido.")

            try:
                produto_id = int(produto_id)
            except (ValueError, TypeError):
                raise ValueError("ID de produto inválido.")

            if produto_id <= 0:
                raise ValueError("ID de produto inválido.")

            ids_normalizados.append(produto_id)

        # Remove IDs repetidos sem alterar a ordem da seleção.
        ids_normalizados = list(dict.fromkeys(ids_normalizados))

        origem = db.session.execute(
            select(InventarioContagem)
            .where(
                InventarioContagem.id == contagem_origem_id,
                InventarioContagem.tipo == "PRIMEIRA"
            )
            .with_for_update()
        ).scalar_one_or_none()

        if not origem:
            raise ValueError(
                "Primeira contagem de origem não encontrada."
            )

        if origem.status != "FINALIZADA":
            raise ValueError(
                "A primeira contagem precisa estar finalizada."
            )

        inventario = _validar_inventario_aberto(
            origem.inventario_id,
            bloquear=True
        )

        setor = _validar_setor_ativo(
            origem.inventario_id,
            origem.setor_id
        )

        recontagem_aberta = db.session.execute(
            select(InventarioContagem).where(
                InventarioContagem.contagem_origem_id == origem.id,
                InventarioContagem.tipo == "RECONTAGEM",
                InventarioContagem.status == "ABERTA"
            )
        ).scalar_one_or_none()

        if recontagem_aberta:
            raise ValueError(
                "Já existe uma recontagem aberta para este setor."
            )

        # Todos os produtos precisam pertencer ao inventário de origem.
        produtos_validos = db.session.execute(
            select(InventarioProduto.id).where(
                InventarioProduto.inventario_id == origem.inventario_id,
                InventarioProduto.id.in_(ids_normalizados)
            )
        ).scalars().all()

        ids_validos = set(produtos_validos)
        ids_invalidos = [
            produto_id
            for produto_id in ids_normalizados
            if produto_id not in ids_validos
        ]

        if ids_invalidos:
            raise ValueError(
                "Existem produtos que não pertencem a este inventário: "
                + ", ".join(map(str, ids_invalidos))
            )

        maior_etapa = db.session.scalar(
            select(
                func.max(InventarioContagem.numero_etapa)
            ).where(
                InventarioContagem.contagem_origem_id == origem.id,
                InventarioContagem.tipo == "RECONTAGEM"
            )
        )

        proxima_etapa = (maior_etapa or 1) + 1

        recontagem = InventarioContagem(
            inventario_id=origem.inventario_id,
            setor_id=origem.setor_id,
            contagem_origem_id=origem.id,
            tipo="RECONTAGEM",
            numero_etapa=proxima_etapa,
            status="ABERTA",
            operador_id=operador_id,
            observacao=observacao
        )

        db.session.add(recontagem)
        db.session.flush()

        # Registra cada produto selecionado pelo gestor.
        selecoes = [
            InventarioRecontagemProduto(
                contagem_id=recontagem.id,
                inventario_id=origem.inventario_id,
                setor_id=origem.setor_id,
                produto_id=produto_id,
                solicitado_por=operador_id,
                observacao=observacao
            )
            for produto_id in ids_normalizados
        ]

        db.session.add_all(selecoes)
        db.session.flush()

        _auditar(
            inventario_id=origem.inventario_id,
            usuario_id=operador_id,
            operacao="RECONTAGEM_INICIADA",
            entidade="INVENTARIO_CONTAGEM",
            entidade_id=recontagem.id,
            detalhes={
                "contagem_origem_id": origem.id,
                "numero_etapa": proxima_etapa,
                "setor_id": origem.setor_id,
                "setor": setor.nome,
                "inventario": inventario.codigo,
                "solicitado_por": operador_id,
                "total_produtos_selecionados": len(ids_normalizados),
                "produto_ids": ids_normalizados
            }
        )

        db.session.commit()

        return {
            "success": True,
            "message": (
                f"Recontagem da etapa {proxima_etapa} iniciada "
                f"com {len(ids_normalizados)} produtos selecionados."
            ),
            "contagem": recontagem.to_dict(),
            "total_produtos_selecionados": len(ids_normalizados),
            "produto_ids": ids_normalizados
        }

    except Exception:
        db.session.rollback()
        raise


def cancelar_recontagem(contagem_id, usuario_id, justificativa):
    """
    Cancela uma recontagem aberta, preservando produtos,
    leituras e histórico. Exige justificativa e registra auditoria.
    """

    justificativa = str(justificativa or "").strip()

    if not justificativa:
        raise ValueError(
            "A justificativa do cancelamento é obrigatória."
        )

    if len(justificativa) > 2000:
        raise ValueError(
            "A justificativa ultrapassa 2000 caracteres."
        )

    if not usuario_id:
        raise ValueError(
            "Usuário responsável pelo cancelamento não informado."
        )

    try:
        contagem = db.session.execute(
            select(InventarioContagem)
            .where(
                InventarioContagem.id == contagem_id,
                InventarioContagem.tipo == "RECONTAGEM"
            )
            .with_for_update()
        ).scalar_one_or_none()

        if not contagem:
            raise ValueError("Recontagem não encontrada.")

        if contagem.status != "ABERTA":
            raise ValueError(
                "Somente recontagens abertas podem ser canceladas."
            )

        _validar_inventario_aberto(
            contagem.inventario_id,
            bloquear=True
        )

        status_anterior = contagem.status
        contagem.status = "CANCELADA"

        _auditar(
            inventario_id=contagem.inventario_id,
            usuario_id=usuario_id,
            operacao="RECONTAGEM_CANCELADA",
            entidade="INVENTARIO_CONTAGEM",
            entidade_id=contagem.id,
            detalhes={
                "contagem_id": contagem.id,
                "contagem_origem_id": contagem.contagem_origem_id,
                "numero_etapa": contagem.numero_etapa,
                "status_anterior": status_anterior,
                "status_novo": "CANCELADA",
                "justificativa": justificativa,
                "cancelado_por": usuario_id
            }
        )

        db.session.commit()

        return {
            "success": True,
            "message": (
                f"Recontagem da etapa {contagem.numero_etapa} "
                "cancelada com sucesso."
            ),
            "contagem": contagem.to_dict()
        }

    except Exception:
        db.session.rollback()
        raise


def finalizar_recontagem(contagem_id, operador_id):
    """
    Finaliza uma recontagem, preservando as leituras
    e registrando a operação na auditoria.
    """

    try:
        contagem = db.session.execute(
            select(InventarioContagem)
            .where(
                InventarioContagem.id == contagem_id,
                InventarioContagem.tipo == "RECONTAGEM"
            )
            .with_for_update()
        ).scalar_one_or_none()

        if not contagem:
            raise ValueError("Recontagem não encontrada.")

        if contagem.status != "ABERTA":
            raise ValueError(
                "Somente recontagens abertas podem ser finalizadas."
            )

        origem = db.session.execute(
            select(InventarioContagem).where(
                InventarioContagem.id == contagem.contagem_origem_id,
                InventarioContagem.tipo == "PRIMEIRA"
            )
        ).scalar_one_or_none()

        if not origem or origem.status != "FINALIZADA":
            raise ValueError(
                "A primeira contagem de origem não está finalizada."
            )

        _validar_inventario_aberto(
            contagem.inventario_id
        )

        _validar_setor_ativo(
            contagem.inventario_id,
            contagem.setor_id
        )

        contagem.status = "FINALIZADA"
        contagem.finalizada_em = func.now()

        _auditar(
            inventario_id=contagem.inventario_id,
            usuario_id=operador_id,
            operacao="RECONTAGEM_FINALIZADA",
            entidade="INVENTARIO_CONTAGEM",
            entidade_id=contagem.id,
            detalhes={
                "tipo": contagem.tipo,
                "numero_etapa": contagem.numero_etapa,
                "contagem_origem_id": contagem.contagem_origem_id,
                "setor_id": contagem.setor_id,
                "operador_id": operador_id
            }
        )

        db.session.commit()

        return {
            "success": True,
            "message": "Recontagem finalizada com sucesso.",
            "contagem": contagem.to_dict()
        }

    except Exception:
        db.session.rollback()
        raise
