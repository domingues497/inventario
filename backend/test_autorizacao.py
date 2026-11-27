
import uuid

from app import create_app
from app.extensions import db
from app.services.autorizacao_service import (
    verificar_permissao,
    verificar_escopo
)
from sqlalchemy import text


app = create_app()


def executar_teste(nome, resultado, esperado):
    aprovado = resultado == esperado
    status = "APROVADO" if aprovado else "REPROVADO"

    print(
        f"[{status}] {nome} | "
        f"Obtido: {resultado} | Esperado: {esperado}"
    )

    if not aprovado:
        raise AssertionError(f"Falha no teste: {nome}")


with app.app_context():

    usuario_id = 1
    identificador = uuid.uuid4().hex[:10].upper()

    print("\n" + "=" * 75)
    print("TESTES AUTOMATIZADOS - CONTROLE DE ACESSO")
    print("=" * 75)

    try:
        db.session.begin()

        # ----------------------------------------------------
        # 1. CONFERIR USUARIO DE TESTE
        # ----------------------------------------------------

        usuario = db.session.execute(
            text("""
                SELECT id, ativo
                FROM inventario.usuarios
                WHERE id = :id
            """),
            {"id": usuario_id}
        ).mappings().one()

        if not usuario["ativo"]:
            raise RuntimeError("O usuário de teste está inativo.")

        perfis_existentes = db.session.execute(
            text("""
                SELECT COUNT(*)
                FROM inventario.usuario_perfis
                WHERE usuario_id = :id
            """),
            {"id": usuario_id}
        ).scalar_one()

        escopos_existentes = db.session.execute(
            text("""
                SELECT COUNT(*)
                FROM inventario.usuario_escopos
                WHERE usuario_id = :id
            """),
            {"id": usuario_id}
        ).scalar_one()

        if perfis_existentes or escopos_existentes:
            raise RuntimeError(
                "O usuário de teste já possui perfis ou escopos. "
                "Abortando para preservar os dados existentes."
            )

        # ----------------------------------------------------
        # 2. CRIAR INVENTARIOS TEMPORARIOS
        # ----------------------------------------------------

        inventario_a = db.session.execute(
            text("""
                INSERT INTO inventario.inventarios
                    (codigo, descricao, status, criado_por)
                VALUES
                    (:codigo, 'TESTE AUTORIZACAO A',
                     'RASCUNHO', :usuario_id)
                RETURNING id
            """),
            {
                "codigo": f"TESTE-A-{identificador}",
                "usuario_id": usuario_id
            }
        ).scalar_one()

        inventario_b = db.session.execute(
            text("""
                INSERT INTO inventario.inventarios
                    (codigo, descricao, status, criado_por)
                VALUES
                    (:codigo, 'TESTE AUTORIZACAO B',
                     'RASCUNHO', :usuario_id)
                RETURNING id
            """),
            {
                "codigo": f"TESTE-B-{identificador}",
                "usuario_id": usuario_id
            }
        ).scalar_one()

        # ----------------------------------------------------
        # 3. CRIAR SETORES TEMPORARIOS
        # ----------------------------------------------------

        setor_a = db.session.execute(
            text("""
                INSERT INTO inventario.setores
                    (codigo, nome, ativo)
                VALUES
                    (:codigo, 'SETOR TESTE A', TRUE)
                RETURNING id
            """),
            {"codigo": f"TESTE-SA-{identificador}"}
        ).scalar_one()

        setor_b = db.session.execute(
            text("""
                INSERT INTO inventario.setores
                    (codigo, nome, ativo)
                VALUES
                    (:codigo, 'SETOR TESTE B', TRUE)
                RETURNING id
            """),
            {"codigo": f"TESTE-SB-{identificador}"}
        ).scalar_one()

        # Setor A pertence aos dois inventários.
        # Setor B pertence somente ao inventário A.

        for inv_id, sec_id in [
            (inventario_a, setor_a),
            (inventario_a, setor_b),
            (inventario_b, setor_a)
        ]:
            db.session.execute(
                text("""
                    INSERT INTO inventario.inventario_setores
                        (inventario_id, setor_id, ativo)
                    VALUES
                        (:inventario_id, :setor_id, TRUE)
                """),
                {
                    "inventario_id": inv_id,
                    "setor_id": sec_id
                }
            )

        # ----------------------------------------------------
        # 4. TESTE SEM ESCOPO
        # ----------------------------------------------------

        print("\n--- SEM ESCOPO ---")

        executar_teste(
            "Sem escopo não acessa inventário",
            verificar_escopo(
                usuario_id, inventario_a
            ),
            False
        )

        # ----------------------------------------------------
        # 5. TESTE GLOBAL
        # ----------------------------------------------------

        print("\n--- ESCOPO GLOBAL ---")

        db.session.execute(
            text("""
                INSERT INTO inventario.usuario_escopos
                    (usuario_id, tipo_escopo, criado_por)
                VALUES
                    (:usuario_id, 'GLOBAL', :usuario_id)
            """),
            {"usuario_id": usuario_id}
        )

        executar_teste(
            "GLOBAL acessa inventário A",
            verificar_escopo(usuario_id, inventario_a),
            True
        )

        executar_teste(
            "GLOBAL acessa inventário B",
            verificar_escopo(usuario_id, inventario_b),
            True
        )

        executar_teste(
            "GLOBAL acessa setor A",
            verificar_escopo(
                usuario_id, inventario_a, setor_a
            ),
            True
        )

        executar_teste(
            "GLOBAL acessa setor B",
            verificar_escopo(
                usuario_id, inventario_a, setor_b
            ),
            True
        )

        # ----------------------------------------------------
        # 6. TESTE INVENTARIO
        # ----------------------------------------------------

        print("\n--- ESCOPO INVENTARIO ---")

        db.session.execute(
            text("""
                DELETE FROM inventario.usuario_escopos
                WHERE usuario_id = :usuario_id
            """),
            {"usuario_id": usuario_id}
        )

        db.session.execute(
            text("""
                INSERT INTO inventario.usuario_escopos
                    (usuario_id, tipo_escopo,
                     inventario_id, criado_por)
                VALUES
                    (:usuario_id, 'INVENTARIO',
                     :inventario_id, :usuario_id)
            """),
            {
                "usuario_id": usuario_id,
                "inventario_id": inventario_a
            }
        )

        executar_teste(
            "INVENTARIO acessa inventário autorizado",
            verificar_escopo(usuario_id, inventario_a),
            True
        )

        executar_teste(
            "INVENTARIO não acessa outro inventário",
            verificar_escopo(usuario_id, inventario_b),
            False
        )

        executar_teste(
            "INVENTARIO acessa setor do inventário",
            verificar_escopo(
                usuario_id, inventario_a, setor_a
            ),
            True
        )

        # ----------------------------------------------------
        # 7. TESTE SETOR
        # ----------------------------------------------------

        print("\n--- ESCOPO SETOR ---")

        db.session.execute(
            text("""
                DELETE FROM inventario.usuario_escopos
                WHERE usuario_id = :usuario_id
            """),
            {"usuario_id": usuario_id}
        )

        db.session.execute(
            text("""
                INSERT INTO inventario.usuario_escopos
                    (usuario_id, tipo_escopo,
                     inventario_id, setor_id, criado_por)
                VALUES
                    (:usuario_id, 'SETOR',
                     :inventario_id, :setor_id, :usuario_id)
            """),
            {
                "usuario_id": usuario_id,
                "inventario_id": inventario_a,
                "setor_id": setor_a
            }
        )

        executar_teste(
            "SETOR acessa setor autorizado",
            verificar_escopo(
                usuario_id, inventario_a, setor_a
            ),
            True
        )

        executar_teste(
            "SETOR não acessa outro setor",
            verificar_escopo(
                usuario_id, inventario_a, setor_b
            ),
            False
        )

        executar_teste(
            "SETOR não acessa outro inventário",
            verificar_escopo(
                usuario_id, inventario_b, setor_a
            ),
            False
        )

        executar_teste(
            "SETOR não acessa inventário inteiro",
            verificar_escopo(
                usuario_id, inventario_a
            ),
            False
        )

        # ----------------------------------------------------
        # 8. TESTE MULTIPLOS PERFIS
        # ----------------------------------------------------

        print("\n--- MULTIPLOS PERFIS ---")

        db.session.execute(
            text("""
                DELETE FROM inventario.usuario_escopos
                WHERE usuario_id = :usuario_id
            """),
            {"usuario_id": usuario_id}
        )

        operador_id = db.session.execute(
            text("""
                SELECT id FROM inventario.perfis
                WHERE codigo = 'OPERADOR'
            """)
        ).scalar_one()

        gestor_id = db.session.execute(
            text("""
                SELECT id FROM inventario.perfis
                WHERE codigo = 'GESTOR'
            """)
        ).scalar_one()

        db.session.execute(
            text("""
                INSERT INTO inventario.usuario_perfis
                    (usuario_id, perfil_id, atribuido_por)
                VALUES
                    (:usuario_id, :perfil_id, :usuario_id)
            """),
            {
                "usuario_id": usuario_id,
                "perfil_id": operador_id
            }
        )

        executar_teste(
            "OPERADOR não possui importacao.iniciar",
            verificar_permissao(
                usuario_id, "importacao.iniciar"
            ),
            False
        )

        db.session.execute(
            text("""
                INSERT INTO inventario.usuario_perfis
                    (usuario_id, perfil_id, atribuido_por)
                VALUES
                    (:usuario_id, :perfil_id, :usuario_id)
            """),
            {
                "usuario_id": usuario_id,
                "perfil_id": gestor_id
            }
        )

        executar_teste(
            "GESTOR + OPERADOR somam permissões",
            verificar_permissao(
                usuario_id, "importacao.iniciar"
            ),
            True
        )

        executar_teste(
            "OPERADOR + GESTOR possuem contagem.executar",
            verificar_permissao(
                usuario_id, "contagem.executar"
            ),
            True
        )

        # ----------------------------------------------------
        # 9. TESTE USUARIO INATIVO
        # ----------------------------------------------------

        print("\n--- USUARIO INATIVO ---")

        db.session.execute(
            text("""
                INSERT INTO inventario.usuario_escopos
                    (usuario_id, tipo_escopo, criado_por)
                VALUES
                    (:usuario_id, 'GLOBAL', :usuario_id)
            """),
            {"usuario_id": usuario_id}
        )

        db.session.execute(
            text("""
                UPDATE inventario.usuarios
                SET ativo = FALSE
                WHERE id = :usuario_id
            """),
            {"usuario_id": usuario_id}
        )

        executar_teste(
            "Usuário inativo não possui permissão",
            verificar_permissao(
                usuario_id, "contagem.executar"
            ),
            False
        )

        executar_teste(
            "Usuário inativo não possui escopo",
            verificar_escopo(
                usuario_id, inventario_a
            ),
            False
        )

        print("\nTODOS OS TESTES PASSARAM.")

    except Exception:
        print("\nERRO: TESTES INTERROMPIDOS.")
        raise

    finally:
        db.session.rollback()
        db.session.remove()

        print("\nROLLBACK EXECUTADO.")
        print("Nenhuma alteração de teste foi mantida.")
