
import logging

from sqlalchemy import select, text, func

from app.extensions import db
from app.models import (
    Inventario,
    Setor,
    InventarioSetor,
    InventarioAuditoria
)


logger = logging.getLogger(__name__)


class InventarioServiceError(Exception):
    """Erro controlado nas operações de inventário."""


def _obter_geral():
    """
    Obtém o setor global GERAL.
    Se não existir, cria o cadastro.
    Não reativa automaticamente um setor GERAL inativo.
    """

    db.session.execute(
        text("""
            INSERT INTO inventario.setores
                (codigo, nome, ativo)
            VALUES
                ('GERAL', 'Geral', TRUE)
            ON CONFLICT (codigo) DO NOTHING
        """)
    )

    setor = db.session.execute(
        select(Setor).where(Setor.codigo == "GERAL")
    ).scalar_one_or_none()

    if setor is None:
        raise InventarioServiceError(
            "Não foi possível localizar ou criar o setor GERAL."
        )

    if not setor.ativo:
        raise InventarioServiceError(
            "O setor GERAL está inativo. Ative-o antes de criar o inventário."
        )

    return setor


def _associar_setores(inventario_id, setor_ids=None):
    """
    Associa setores ativos ao inventário.

    Quando nenhum setor é informado, utiliza o setor global GERAL.
    """

    if not setor_ids:
        setores = [_obter_geral()]

    else:
        try:
            ids = list(dict.fromkeys(int(item) for item in setor_ids))
        except (TypeError, ValueError):
            raise InventarioServiceError(
                "A lista de setores contém identificadores inválidos."
            )

        if not ids or any(item <= 0 for item in ids):
            raise InventarioServiceError(
                "Informe pelo menos um setor válido."
            )

        setores = db.session.execute(
            select(Setor).where(
                Setor.id.in_(ids),
                Setor.ativo.is_(True)
            )
        ).scalars().all()

        encontrados = {setor.id for setor in setores}

        if encontrados != set(ids):
            raise InventarioServiceError(
                "Um ou mais setores não existem ou estão inativos."
            )

    for setor in setores:
        associacao = InventarioSetor(
            inventario_id=inventario_id,
            setor_id=setor.id,
            ativo=True
        )
        db.session.add(associacao)

    return setores


def _conceder_escopo_criador(inventario_id, usuario_id):
    """
    Concede automaticamente o escopo INVENTARIO ao criador.

    A restrição única parcial do PostgreSQL impede duplicidade.
    """

    db.session.execute(
        text("""
            INSERT INTO inventario.usuario_escopos (
                usuario_id,
                tipo_escopo,
                inventario_id,
                setor_id,
                criado_por
            )
            VALUES (
                :usuario_id,
                'INVENTARIO',
                :inventario_id,
                NULL,
                :criado_por
            )
            ON CONFLICT (usuario_id, inventario_id)
            WHERE tipo_escopo = 'INVENTARIO'
            DO NOTHING
        """),
        {
            "usuario_id": usuario_id,
            "inventario_id": inventario_id,
            "criado_por": usuario_id
        }
    )


def criar_inventario(
    codigo,
    descricao,
    usuario_id,
    observacao=None,
    setor_ids=None
):
    """
    Cria inventário em RASCUNHO.

    Criação, associação dos setores e concessão do escopo
    ao criador acontecem na mesma transação.
    """

    codigo = (codigo or "").strip().upper()
    descricao = (descricao or "").strip()
    observacao = observacao.strip() if observacao else None

    if not codigo:
        raise InventarioServiceError(
            "O código do inventário é obrigatório."
        )

    if len(codigo) > 30:
        raise InventarioServiceError(
            "O código deve possuir no máximo 30 caracteres."
        )

    if not descricao:
        raise InventarioServiceError(
            "A descrição do inventário é obrigatória."
        )

    if len(descricao) > 200:
        raise InventarioServiceError(
            "A descrição deve possuir no máximo 200 caracteres."
        )

    if not usuario_id:
        raise InventarioServiceError(
            "Usuário responsável não informado."
        )

    try:
        inventario = Inventario(
            codigo=codigo,
            descricao=descricao,
            status="RASCUNHO",
            criado_por=usuario_id,
            observacao=observacao
        )

        db.session.add(inventario)
        db.session.flush()

        _associar_setores(
            inventario_id=inventario.id,
            setor_ids=setor_ids
        )

        _conceder_escopo_criador(
            inventario_id=inventario.id,
            usuario_id=usuario_id
        )

        db.session.commit()

        return inventario

    except InventarioServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()
        logger.exception("Erro ao criar inventário.")

        raise InventarioServiceError(
            "Não foi possível criar o inventário."
        )


def listar_inventarios():
    """Lista inventários por data de criação, do mais recente ao mais antigo."""

    return db.session.execute(
        select(Inventario).order_by(
            Inventario.criado_em.desc(),
            Inventario.id.desc()
        )
    ).scalars().all()


def obter_inventario(inventario_id):
    """Obtém um inventário pelo identificador."""

    inventario = db.session.get(Inventario, inventario_id)

    if inventario is None:
        raise InventarioServiceError(
            "Inventário não encontrado."
        )

    return inventario


def editar_inventario(
    inventario_id,
    descricao=None,
    observacao=None
):
    """Edita os dados do inventário somente enquanto estiver em RASCUNHO."""

    try:
        inventario = db.session.execute(
            select(Inventario)
            .where(Inventario.id == inventario_id)
            .with_for_update()
        ).scalar_one_or_none()

        if inventario is None:
            raise InventarioServiceError(
                "Inventário não encontrado."
            )

        if inventario.status != "RASCUNHO":
            raise InventarioServiceError(
                "Somente inventários em RASCUNHO podem ser editados."
            )

        if descricao is not None:
            descricao = descricao.strip()

            if not descricao:
                raise InventarioServiceError(
                    "A descrição não pode ficar vazia."
                )

            if len(descricao) > 200:
                raise InventarioServiceError(
                    "A descrição deve possuir no máximo 200 caracteres."
                )

            inventario.descricao = descricao

        if observacao is not None:
            inventario.observacao = observacao.strip() or None

        db.session.commit()

        return inventario

    except InventarioServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao editar inventário %s.",
            inventario_id
        )

        raise InventarioServiceError(
            "Não foi possível editar o inventário."
        )


def abrir_inventario(inventario_id):
    """
    Abre inventário em RASCUNHO.

    Requisitos:
    - Importação Oracle concluída.
    - Pelo menos um setor ativo associado.
    """

    try:
        inventario = db.session.execute(
            select(Inventario)
            .where(Inventario.id == inventario_id)
            .with_for_update()
        ).scalar_one_or_none()

        if inventario is None:
            raise InventarioServiceError(
                "Inventário não encontrado."
            )

        if inventario.status != "RASCUNHO":
            raise InventarioServiceError(
                "Somente inventários em RASCUNHO podem ser abertos."
            )

        importacao = db.session.execute(
            text("""
                SELECT status
                FROM inventario.inventario_importacoes
                WHERE inventario_id = :inventario_id
            """),
            {"inventario_id": inventario_id}
        ).scalar_one_or_none()

        if importacao is None:
            raise InventarioServiceError(
                "Solicite e conclua a importação do catálogo antes de abrir o inventário."
            )

        if importacao != "CONCLUIDA":
            raise InventarioServiceError(
                f"A importação do catálogo ainda não foi concluída. Status atual: {importacao}."
            )

        quantidade_setores = db.session.execute(
            select(func.count())
            .select_from(InventarioSetor)
            .where(
                InventarioSetor.inventario_id == inventario_id,
                InventarioSetor.ativo.is_(True)
            )
        ).scalar_one()

        if quantidade_setores == 0:
            raise InventarioServiceError(
                "Associe pelo menos um setor ativo antes de abrir o inventário."
            )

        inventario.status = "ABERTO"
        inventario.aberto_em = func.current_timestamp()

        db.session.commit()

        return inventario

    except InventarioServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()

        logger.exception(
            "Erro ao abrir inventário %s.",
            inventario_id
        )

        raise InventarioServiceError(
            "Não foi possível abrir o inventário."
        )


def finalizar_inventario(inventario_id):
    """Finaliza um inventário aberto."""

    try:
        inventario = db.session.execute(
            select(Inventario)
            .where(Inventario.id == inventario_id)
            .with_for_update()
        ).scalar_one_or_none()

        if inventario is None:
            raise InventarioServiceError(
                "Inventário não encontrado."
            )

        if inventario.status != "ABERTO":
            raise InventarioServiceError(
                "Somente inventários ABERTOS podem ser finalizados."
            )

        inventario.status = "FINALIZADO"
        inventario.finalizado_em = func.current_timestamp()

        db.session.commit()

        return inventario

    except InventarioServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()
        logger.exception(
            "Erro ao finalizar inventário %s.",
            inventario_id
        )

        raise InventarioServiceError(
            "Não foi possível finalizar o inventário."
        )


def cancelar_inventario(inventario_id, usuario_id, justificativa):
    """
    Cancela inventário em RASCUNHO ou ABERTO.

    A alteração do status e o registro de auditoria
    são realizados na mesma transação.
    """

    justificativa = (justificativa or "").strip()

    if not justificativa:
        raise InventarioServiceError(
            "A justificativa do cancelamento é obrigatória."
        )

    if not usuario_id:
        raise InventarioServiceError(
            "Usuário responsável pelo cancelamento não informado."
        )

    try:
        inventario = db.session.execute(
            select(Inventario)
            .where(Inventario.id == inventario_id)
            .with_for_update()
        ).scalar_one_or_none()

        if inventario is None:
            raise InventarioServiceError(
                "Inventário não encontrado."
            )

        if inventario.status not in ("RASCUNHO", "ABERTO"):
            raise InventarioServiceError(
                "Somente inventários em RASCUNHO ou ABERTO podem ser cancelados."
            )

        status_anterior = inventario.status

        inventario.status = "CANCELADO"

        auditoria = InventarioAuditoria(
            inventario_id=inventario.id,
            usuario_id=usuario_id,
            operacao="CANCELAMENTO",
            entidade="INVENTARIO",
            entidade_id=inventario.id,
            detalhes={
                "status_anterior": status_anterior,
                "status_novo": "CANCELADO",
                "justificativa": justificativa
            }
        )

        db.session.add(auditoria)

        db.session.commit()

        return inventario

    except InventarioServiceError:
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()

        logger.exception(
            "Erro ao cancelar inventário %s.",
            inventario_id
        )

        raise InventarioServiceError(
            "Não foi possível cancelar o inventário."
        )
