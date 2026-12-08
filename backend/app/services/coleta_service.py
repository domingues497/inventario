
from decimal import Decimal, InvalidOperation

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import (
    Usuario,
    InventarioColeta,
    InventarioColetaItem,
)


def _formatar_quantidade(valor):
    """
    Formata a quantidade para o arquivo TXT.

    Usa ponto como separador decimal e remove zeros à direita.
    """
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, TypeError):
        return "0"

    return format(numero.normalize(), "f")


def _coleta_aberta_do_operador(operador_id):
    return db.session.execute(
        select(InventarioColeta)
        .where(
            InventarioColeta.operador_id == operador_id,
            InventarioColeta.status == "ABERTA"
        )
        .order_by(InventarioColeta.id.desc())
        .limit(1)
    ).scalar_one_or_none()


def abrir_coleta(operador_id):
    """
    Abre (ou reaproveita) a coleta avulsa do operador.

    Quando o operador já possui uma coleta ABERTA, ela é
    reaproveitada. Caso contrário, uma nova coleta é criada,
    gerando um novo id (base do arquivo arq{id}.txt).

    É seguro para chamadas concorrentes: o índice único
    parcial garante no máximo uma coleta ABERTA por operador.
    """

    if not operador_id:
        raise ValueError("Operador não informado.")

    coleta = _coleta_aberta_do_operador(operador_id)

    if coleta is None:
        try:
            coleta = InventarioColeta(
                operador_id=operador_id,
                status="ABERTA"
            )

            db.session.add(coleta)
            db.session.commit()

        except IntegrityError:
            # Duas requisições tentaram criar a coleta ao mesmo
            # tempo. Reaproveita a que já foi gravada.
            db.session.rollback()
            coleta = _coleta_aberta_do_operador(operador_id)

            if coleta is None:
                raise

    return consultar_coleta(coleta.id)


def consultar_coleta(coleta_id, operador_id=None):
    """
    Retorna a coleta, seus itens e os totais da coleta.

    Quando operador_id é informado, garante que a coleta
    pertence ao operador.
    """

    coleta = db.session.get(InventarioColeta, coleta_id)

    if not coleta:
        raise ValueError("Coleta não encontrada.")

    if (
        operador_id is not None
        and coleta.operador_id != operador_id
    ):
        raise ValueError("Esta coleta pertence a outro operador.")

    itens = db.session.execute(
        select(InventarioColetaItem)
        .where(InventarioColetaItem.coleta_id == coleta.id)
        .order_by(
            InventarioColetaItem.lida_em.desc(),
            InventarioColetaItem.id.desc()
        )
    ).scalars().all()

    total_unidades = db.session.scalar(
        select(
            func.coalesce(func.sum(InventarioColetaItem.quantidade), 0)
        ).where(
            InventarioColetaItem.coleta_id == coleta.id,
            InventarioColetaItem.status == "ATIVA"
        )
    ) or Decimal("0")

    # Itens distintos: conta cada código lido uma única vez, mesmo
    # que tenha sido registrado várias vezes na coleta.
    total_distintos = db.session.scalar(
        select(
            func.count(
                func.distinct(InventarioColetaItem.codigo_lido)
            )
        ).where(
            InventarioColetaItem.coleta_id == coleta.id,
            InventarioColetaItem.status == "ATIVA"
        )
    ) or 0

    # Registros: quantidade de leituras ativas (cada bipe/pesagem).
    total_registros = db.session.scalar(
        select(func.count()).where(
            InventarioColetaItem.coleta_id == coleta.id,
            InventarioColetaItem.status == "ATIVA"
        )
    ) or 0

    return {
        "success": True,
        "coleta": coleta.to_dict(),
        "total_distintos": total_distintos,
        "total_registros": total_registros,
        "total_unidades": str(total_unidades),
        "itens": [item.to_dict() for item in itens]
    }


def registrar_item(
    coleta_id,
    codigo,
    operador_id,
    tipo_leitura="UNITARIA",
    quantidade=1
):
    """
    Registra um item na coleta avulsa.

    Não consulta catálogo e não informa tipo de código: apenas
    guarda o código lido e a quantidade. Leitura UNITARIA
    representa uma unidade; BALANCA usa o peso informado (kg).
    """

    codigo = str(codigo or "").strip()

    if not codigo:
        raise ValueError("Informe um código válido.")

    if len(codigo) > 50:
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
        coleta = db.session.execute(
            select(InventarioColeta)
            .where(InventarioColeta.id == coleta_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not coleta:
            raise ValueError("Coleta não encontrada.")

        if coleta.status != "ABERTA":
            raise ValueError(
                "Esta coleta está finalizada e não aceita novos registros."
            )

        item = InventarioColetaItem(
            coleta_id=coleta.id,
            operador_id=operador_id,
            codigo_lido=codigo,
            quantidade=quantidade,
            tipo_leitura=tipo_leitura,
            status="ATIVA"
        )

        db.session.add(item)
        db.session.flush()

        total_unidades = db.session.scalar(
            select(
                func.coalesce(
                    func.sum(InventarioColetaItem.quantidade), 0
                )
            ).where(
                InventarioColetaItem.coleta_id == coleta.id,
                InventarioColetaItem.status == "ATIVA"
            )
        ) or Decimal("0")

        db.session.commit()

        return {
            "success": True,
            "message": "Registro efetuado com sucesso.",
            "item": item.to_dict(),
            "total_unidades": str(total_unidades)
        }

    except Exception:
        db.session.rollback()
        raise


def desfazer_ultimo_item(coleta_id, operador_id):
    """
    Cancela o último registro ativo da coleta.

    Preserva o registro e altera seu status para DESFEITA.
    """

    try:
        coleta = db.session.execute(
            select(InventarioColeta)
            .where(InventarioColeta.id == coleta_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not coleta:
            raise ValueError("Coleta não encontrada.")

        if coleta.status != "ABERTA":
            raise ValueError(
                "Esta coleta está finalizada e não pode ser alterada."
            )

        item = db.session.execute(
            select(InventarioColetaItem)
            .where(
                InventarioColetaItem.coleta_id == coleta.id,
                InventarioColetaItem.status == "ATIVA"
            )
            .order_by(
                InventarioColetaItem.lida_em.desc(),
                InventarioColetaItem.id.desc()
            )
            .limit(1)
            .with_for_update(of=InventarioColetaItem)
        ).scalar_one_or_none()

        if not item:
            raise ValueError(
                "Não existem registros ativos para cancelar."
            )

        item.status = "DESFEITA"
        item.alterada_por = operador_id
        item.alterada_em = func.now()
        item.motivo = "Cancelado pelo operador"

        db.session.commit()

        return {
            "success": True,
            "message": "Último registro cancelado com sucesso.",
            "item": item.to_dict()
        }

    except Exception:
        db.session.rollback()
        raise


def finalizar_coleta(coleta_id, operador_id):
    """
    Finaliza a coleta avulsa.

    O próximo acesso do operador ao módulo criará uma
    nova coleta, com um novo id.
    """

    try:
        coleta = db.session.execute(
            select(InventarioColeta)
            .where(InventarioColeta.id == coleta_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not coleta:
            raise ValueError("Coleta não encontrada.")

        if coleta.status != "ABERTA":
            raise ValueError("Esta coleta já está finalizada.")

        coleta.status = "FINALIZADA"
        coleta.finalizada_em = func.now()

        db.session.commit()

        return {
            "success": True,
            "message": (
                f"Coleta {coleta.id} finalizada com sucesso."
            ),
            "coleta": coleta.to_dict()
        }

    except Exception:
        db.session.rollback()
        raise


def relatorio_coleta(coleta_id):
    """
    Consolida a coleta por código lido.

    Somente registros ATIVA entram no relatório. O agrupamento
    é feito pelo código efetivamente lido.
    """

    coleta = db.session.get(InventarioColeta, coleta_id)

    if not coleta:
        raise ValueError("Coleta não encontrada.")

    operador = db.session.get(Usuario, coleta.operador_id)

    resultados = db.session.execute(
        select(
            InventarioColetaItem.codigo_lido.label("codigo_lido"),
            func.coalesce(
                func.sum(InventarioColetaItem.quantidade), 0
            ).label("quantidade")
        )
        .where(
            InventarioColetaItem.coleta_id == coleta.id,
            InventarioColetaItem.status == "ATIVA"
        )
        .group_by(InventarioColetaItem.codigo_lido)
        .having(func.sum(InventarioColetaItem.quantidade) > 0)
        .order_by(InventarioColetaItem.codigo_lido)
    ).all()

    itens = []
    total_unidades = Decimal("0")

    for codigo_lido, quantidade in resultados:
        quantidade = Decimal(str(quantidade))
        total_unidades += quantidade

        itens.append({
            "codigo_lido": codigo_lido,
            "quantidade": str(quantidade),
            "quantidade_txt": _formatar_quantidade(quantidade)
        })

    return {
        "success": True,
        "coleta": {
            "id": coleta.id,
            "status": coleta.status,
            "aberta_em": (
                coleta.aberta_em.isoformat()
                if coleta.aberta_em else None
            ),
            "operador": (
                operador.nome if operador else None
            )
        },
        "total_produtos": len(itens),
        "total_unidades": str(total_unidades),
        "itens": itens
    }


def gerar_txt_coleta(coleta_id, nome_arquivo=None):
    """
    Gera o conteúdo TXT da coleta avulsa.

    Formato: uma linha por código com codigo,quantidade,
    separador vírgula e decimal ponto. Mantém arq{id}.txt
    como padrão quando nenhum nome personalizado é informado.
    """

    relatorio = relatorio_coleta(coleta_id)

    linhas = []

    for item in relatorio["itens"]:
        codigo = item["codigo_lido"]

        if not codigo:
            continue

        linhas.append(
            f"{codigo},{item['quantidade_txt']}"
        )

    conteudo = "\n".join(linhas)

    if conteudo:
        conteudo += "\n"

    if nome_arquivo is None:
        nome_arquivo = f"arq{coleta_id}.txt"
    else:
        nome_arquivo = str(nome_arquivo).strip()
        if not nome_arquivo:
            raise ValueError("Informe o nome do arquivo.")
        # Evita caminhos e caracteres incompatíveis em nomes de arquivo.
        nome_arquivo = nome_arquivo.replace("\\", "_").replace("/", "_")
        nome_arquivo = "".join(
            caractere for caractere in nome_arquivo
            if caractere.isalnum() or caractere in " ._-()"
        ).strip(" .")
        if not nome_arquivo:
            raise ValueError("O nome do arquivo informado é inválido.")
        if not nome_arquivo.lower().endswith(".txt"):
            nome_arquivo += ".txt"
        if len(nome_arquivo) > 120:
            raise ValueError("O nome do arquivo deve ter no máximo 120 caracteres.")

    return nome_arquivo, conteudo, relatorio


def listar_coletas():
    """
    Lista as coletas avulsas, da mais recente para a mais antiga,
    com a quantidade de registros ativos e o operador.
    """

    coletas = db.session.execute(
        select(InventarioColeta)
        .order_by(InventarioColeta.id.desc())
    ).scalars().all()

    itens_por_coleta = dict(
        db.session.execute(
            select(
                InventarioColetaItem.coleta_id,
                func.count()
            )
            .where(InventarioColetaItem.status == "ATIVA")
            .group_by(InventarioColetaItem.coleta_id)
        ).all()
    )

    # Momento do último registro ativo de cada coleta.
    ultimo_por_coleta = dict(
        db.session.execute(
            select(
                InventarioColetaItem.coleta_id,
                func.max(InventarioColetaItem.lida_em)
            )
            .where(InventarioColetaItem.status == "ATIVA")
            .group_by(InventarioColetaItem.coleta_id)
        ).all()
    )

    operadores = dict(
        db.session.execute(
            select(Usuario.id, Usuario.nome)
        ).all()
    )

    lista = []

    for coleta in coletas:
        ultimo_registro = ultimo_por_coleta.get(coleta.id)

        lista.append({
            "id": coleta.id,
            "status": coleta.status,
            "operador_id": coleta.operador_id,
            "operador": operadores.get(coleta.operador_id),
            "total_itens": itens_por_coleta.get(coleta.id, 0),
            "ultimo_registro_em": (
                ultimo_registro.isoformat()
                if ultimo_registro else None
            ),
            "aberta_em": (
                coleta.aberta_em.isoformat()
                if coleta.aberta_em else None
            ),
            "finalizada_em": (
                coleta.finalizada_em.isoformat()
                if coleta.finalizada_em else None
            )
        })

    return {
        "success": True,
        "total": len(lista),
        "coletas": lista
    }


def buscar_itens_por_codigo(termo, limite=500):
    """
    Localiza leituras das coletas avulsas cujo código lido contenha
    o termo informado (busca parcial, sem diferenciar maiúsculas).

    Para cada registro encontrado, retorna também o registro lido
    imediatamente antes e o imediatamente depois DENTRO DA MESMA
    COLETA (vizinhos por ordem de leitura). Os registros mais
    recentes vêm primeiro.
    """

    termo = (termo or "").strip()

    if not termo:
        raise ValueError("Informe o código para a busca.")

    # Escapa os curingas do LIKE para que o texto seja tratado como
    # literal (ex.: um código contendo "_" ou "%").
    termo_like = (
        termo.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )

    padrao = f"%{termo_like}%"

    # Coletas que possuem ao menos um registro com o código pesquisado.
    coletas_com_codigo = (
        select(InventarioColetaItem.coleta_id)
        .where(
            InventarioColetaItem.codigo_lido.ilike(
                padrao,
                escape="\\"
            )
        )
        .distinct()
    )

    # Ordem de leitura dentro de cada coleta: por data/hora (e id como
    # desempate). LAG/LEAD fornecem os vizinhos na mesma coleta.
    ordem_leitura = [
        InventarioColetaItem.lida_em,
        InventarioColetaItem.id
    ]

    base = (
        select(
            InventarioColetaItem.id.label("id"),
            InventarioColetaItem.coleta_id.label("coleta_id"),
            InventarioColetaItem.operador_id.label("operador_id"),
            InventarioColetaItem.codigo_lido.label("codigo_lido"),
            InventarioColetaItem.quantidade.label("quantidade"),
            InventarioColetaItem.tipo_leitura.label("tipo_leitura"),
            InventarioColetaItem.status.label("status"),
            InventarioColetaItem.lida_em.label("lida_em"),
            func.lag(InventarioColetaItem.codigo_lido)
            .over(
                partition_by=InventarioColetaItem.coleta_id,
                order_by=ordem_leitura
            )
            .label("anterior_codigo"),
            func.lag(InventarioColetaItem.lida_em)
            .over(
                partition_by=InventarioColetaItem.coleta_id,
                order_by=ordem_leitura
            )
            .label("anterior_em"),
            func.lead(InventarioColetaItem.codigo_lido)
            .over(
                partition_by=InventarioColetaItem.coleta_id,
                order_by=ordem_leitura
            )
            .label("seguinte_codigo"),
            func.lead(InventarioColetaItem.lida_em)
            .over(
                partition_by=InventarioColetaItem.coleta_id,
                order_by=ordem_leitura
            )
            .label("seguinte_em"),
        )
        .where(InventarioColetaItem.coleta_id.in_(coletas_com_codigo))
        .subquery()
    )

    consulta = (
        select(
            base.c.id,
            base.c.coleta_id,
            base.c.operador_id,
            base.c.codigo_lido,
            base.c.quantidade,
            base.c.tipo_leitura,
            base.c.status,
            base.c.lida_em,
            base.c.anterior_codigo,
            base.c.anterior_em,
            base.c.seguinte_codigo,
            base.c.seguinte_em,
            InventarioColeta.status.label("coleta_status"),
            Usuario.nome.label("operador")
        )
        .select_from(base)
        .join(
            InventarioColeta,
            InventarioColeta.id == base.c.coleta_id
        )
        .outerjoin(
            Usuario,
            Usuario.id == base.c.operador_id
        )
        .where(
            base.c.codigo_lido.ilike(padrao, escape="\\")
        )
        .order_by(base.c.lida_em.desc())
        .limit(limite)
    )

    def _iso(valor):
        return valor.isoformat() if valor else None

    def _vizinho(codigo, momento):
        if not codigo:
            return None

        return {
            "codigo_lido": codigo,
            "lida_em": _iso(momento)
        }

    registros = []

    for linha in db.session.execute(consulta).all():
        registros.append({
            "id": linha.id,
            "coleta_id": linha.coleta_id,
            "coleta_status": linha.coleta_status,
            "operador_id": linha.operador_id,
            "operador": linha.operador,
            "codigo_lido": linha.codigo_lido,
            "quantidade": str(linha.quantidade),
            "tipo_leitura": linha.tipo_leitura,
            "status": linha.status,
            "lida_em": _iso(linha.lida_em),
            "anterior": _vizinho(
                linha.anterior_codigo,
                linha.anterior_em
            ),
            "seguinte": _vizinho(
                linha.seguinte_codigo,
                linha.seguinte_em
            )
        })

    return {
        "success": True,
        "termo": termo,
        "total": len(registros),
        "registros": registros
    }
