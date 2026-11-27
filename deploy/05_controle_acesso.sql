
BEGIN;

-- ============================================================
-- 1. MODULOS
-- ============================================================

CREATE TABLE inventario.modulos (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo VARCHAR(80) NOT NULL UNIQUE,
    nome VARCHAR(120) NOT NULL,
    descricao TEXT,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 2. PERMISSOES
-- ============================================================

CREATE TABLE inventario.permissoes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    modulo_id BIGINT NOT NULL
        REFERENCES inventario.modulos(id) ON DELETE RESTRICT,
    codigo VARCHAR(120) NOT NULL UNIQUE,
    nome VARCHAR(150) NOT NULL,
    descricao TEXT,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 3. PERFIS
-- ============================================================

CREATE TABLE inventario.perfis (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    codigo VARCHAR(60) NOT NULL UNIQUE,
    nome VARCHAR(100) NOT NULL,
    descricao TEXT,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    sistema BOOLEAN NOT NULL DEFAULT FALSE,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- 4. PERFIL_PERMISSOES
-- ============================================================

CREATE TABLE inventario.perfil_permissoes (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    perfil_id BIGINT NOT NULL
        REFERENCES inventario.perfis(id) ON DELETE RESTRICT,
    permissao_id BIGINT NOT NULL
        REFERENCES inventario.permissoes(id) ON DELETE RESTRICT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_perfil_permissao
        UNIQUE (perfil_id, permissao_id)
);

-- ============================================================
-- 5. USUARIO_PERFIS
-- ============================================================

CREATE TABLE inventario.usuario_perfis (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id BIGINT NOT NULL
        REFERENCES inventario.usuarios(id) ON DELETE RESTRICT,
    perfil_id BIGINT NOT NULL
        REFERENCES inventario.perfis(id) ON DELETE RESTRICT,
    atribuido_por BIGINT
        REFERENCES inventario.usuarios(id) ON DELETE RESTRICT,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_usuario_perfil
        UNIQUE (usuario_id, perfil_id)
);

-- ============================================================
-- 6. INVENTARIO_SETORES
-- Associação de setores aos inventários.
-- Um setor pode participar de vários inventários.
-- ============================================================

CREATE TABLE inventario.inventario_setores (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inventario_id BIGINT NOT NULL
        REFERENCES inventario.inventarios(id) ON DELETE RESTRICT,
    setor_id BIGINT NOT NULL
        REFERENCES inventario.setores(id) ON DELETE RESTRICT,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_inventario_setor
        UNIQUE (inventario_id, setor_id)
);

-- ============================================================
-- 7. USUARIO_ESCOPOS
-- GLOBAL: todos os inventários e setores.
-- INVENTARIO: um inventário específico.
-- SETOR: um setor de um inventário específico.
-- ============================================================

CREATE TABLE inventario.usuario_escopos (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    usuario_id BIGINT NOT NULL
        REFERENCES inventario.usuarios(id) ON DELETE RESTRICT,

    tipo_escopo VARCHAR(20) NOT NULL,

    inventario_id BIGINT
        REFERENCES inventario.inventarios(id) ON DELETE RESTRICT,

    setor_id BIGINT
        REFERENCES inventario.setores(id) ON DELETE RESTRICT,

    criado_por BIGINT
        REFERENCES inventario.usuarios(id) ON DELETE RESTRICT,

    criado_em TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT ck_usuario_escopo_tipo
        CHECK (
            (tipo_escopo = 'GLOBAL'
                AND inventario_id IS NULL
                AND setor_id IS NULL)

            OR

            (tipo_escopo = 'INVENTARIO'
                AND inventario_id IS NOT NULL
                AND setor_id IS NULL)

            OR

            (tipo_escopo = 'SETOR'
                AND inventario_id IS NOT NULL
                AND setor_id IS NOT NULL)
        ),

    -- Para escopos SETOR, exige associação válida
    -- entre inventário e setor.
    CONSTRAINT fk_usuario_escopo_inventario_setor
        FOREIGN KEY (inventario_id, setor_id)
        REFERENCES inventario.inventario_setores
            (inventario_id, setor_id)
        ON DELETE RESTRICT
);

-- ============================================================
-- 8. INDICES
-- ============================================================

CREATE INDEX idx_permissoes_modulo
    ON inventario.permissoes(modulo_id);

CREATE INDEX idx_perfil_permissoes_perfil
    ON inventario.perfil_permissoes(perfil_id);

CREATE INDEX idx_perfil_permissoes_permissao
    ON inventario.perfil_permissoes(permissao_id);

CREATE INDEX idx_usuario_perfis_usuario
    ON inventario.usuario_perfis(usuario_id);

CREATE INDEX idx_usuario_perfis_perfil
    ON inventario.usuario_perfis(perfil_id);

CREATE INDEX idx_inventario_setores_setor
    ON inventario.inventario_setores(setor_id);

CREATE INDEX idx_usuario_escopos_usuario
    ON inventario.usuario_escopos(usuario_id);

CREATE INDEX idx_usuario_escopos_inventario
    ON inventario.usuario_escopos(inventario_id);

-- Não permite escopos duplicados do mesmo tipo.
CREATE UNIQUE INDEX uq_usuario_escopo_global
    ON inventario.usuario_escopos(usuario_id)
    WHERE tipo_escopo = 'GLOBAL';

CREATE UNIQUE INDEX uq_usuario_escopo_inventario
    ON inventario.usuario_escopos(usuario_id, inventario_id)
    WHERE tipo_escopo = 'INVENTARIO';

CREATE UNIQUE INDEX uq_usuario_escopo_setor
    ON inventario.usuario_escopos(
        usuario_id, inventario_id, setor_id
    )
    WHERE tipo_escopo = 'SETOR';

-- ============================================================
-- 9. CADASTRO INICIAL DOS MODULOS
-- ============================================================

INSERT INTO inventario.modulos (codigo, nome, descricao)
VALUES
('INVENTARIO', 'Inventários',
 'Gerenciamento dos inventários e suas configurações.'),

('CONTAGEM', 'Contagens',
 'Execução e gerenciamento das contagens.'),

('RECONTAGEM', 'Recontagem',
 'Gerenciamento das recontagens.'),

('COLETA', 'Coleta',
 'Coleta avulsa de códigos, independente de inventário.'),

('IMPORTACAO', 'Importações',
 'Importação e acompanhamento do catálogo Oracle.'),

('RELATORIOS', 'Relatórios',
 'Consultas, resultados e exportações.'),

('USUARIOS', 'Usuários',
 'Gerenciamento dos usuários do sistema.'),

('ACESSOS', 'Controle de acesso',
 'Gerenciamento de perfis e permissões.');

-- ============================================================
-- 10. CATALOGO INICIAL DE PERMISSOES
-- ============================================================

INSERT INTO inventario.permissoes
    (modulo_id, codigo, nome, descricao)
SELECT
    m.id,
    p.codigo,
    p.nome,
    p.descricao
FROM (
    VALUES
    ('INVENTARIO', 'inventario.visualizar', 'Visualizar inventários', 'Consultar inventários.'),
    ('INVENTARIO', 'inventario.criar', 'Criar inventários', 'Criar novos inventários.'),
    ('INVENTARIO', 'inventario.editar', 'Editar inventários', 'Alterar dados dos inventários.'),
    ('INVENTARIO', 'inventario.cancelar', 'Cancelar inventários', 'Cancelar inventários.'),
    ('INVENTARIO', 'inventario.finalizar', 'Finalizar inventários', 'Finalizar inventários.'),

    ('CONTAGEM', 'contagem.visualizar', 'Visualizar contagens', 'Consultar contagens.'),
    ('CONTAGEM', 'contagem.executar', 'Executar contagens', 'Realizar leituras de produtos.'),
    ('CONTAGEM', 'contagem.leitura_desfazer', 'Desfazer leitura', 'Desfazer a última leitura.'),
    ('CONTAGEM', 'contagem.leitura_remover', 'Remover leitura', 'Remover uma leitura individual.'),

    ('RECONTAGEM', 'recontagem.visualizar', 'Visualizar recontagens', 'Consultar recontagens.'),
    ('RECONTAGEM', 'recontagem.executar', 'Executar recontagens', 'Realizar recontagens.'),
    ('RECONTAGEM', 'recontagem.finalizar', 'Finalizar recontagens', 'Finalizar recontagens.'),

    ('COLETA', 'coleta.executar', 'Executar coleta', 'Registrar e cancelar itens na coleta avulsa.'),
    ('COLETA', 'coleta.finalizar', 'Finalizar coleta', 'Finalizar a coleta avulsa.'),

    ('IMPORTACAO', 'importacao.visualizar', 'Visualizar importações', 'Consultar importações.'),
    ('IMPORTACAO', 'importacao.iniciar', 'Iniciar importação', 'Iniciar importação do catálogo.'),
    ('IMPORTACAO', 'importacao.consultar_erros', 'Consultar erros', 'Consultar erros de importação.'),

    ('RELATORIOS', 'relatorios.visualizar', 'Visualizar relatórios', 'Consultar relatórios.'),
    ('RELATORIOS', 'relatorios.exportar', 'Exportar relatórios', 'Exportar relatórios.'),

    ('USUARIOS', 'usuarios.visualizar', 'Visualizar usuários', 'Consultar usuários.'),
    ('USUARIOS', 'usuarios.gerenciar', 'Gerenciar usuários', 'Gerenciar usuários e seus estados.'),

    ('ACESSOS', 'perfis.visualizar', 'Visualizar perfis', 'Consultar perfis e suas permissões.'),
    ('ACESSOS', 'perfis.gerenciar', 'Gerenciar perfis', 'Criar e alterar perfis.'),
    ('ACESSOS', 'permissoes.gerenciar', 'Gerenciar permissões', 'Gerenciar permissões dos módulos.'),
    ('ACESSOS', 'acessos.atribuir', 'Atribuir acessos', 'Atribuir perfis e escopos aos usuários.')
) AS p(modulo_codigo, codigo, nome, descricao)
JOIN inventario.modulos m
    ON m.codigo = p.modulo_codigo;

-- ============================================================
-- 11. PERFIS INICIAIS
-- ============================================================

INSERT INTO inventario.perfis
    (codigo, nome, descricao, sistema)
VALUES
(
    'ADMINISTRADOR',
    'Administrador',
    'Gerenciamento administrativo do sistema e dos módulos.',
    TRUE
),
(
    'GESTOR',
    'Gestor',
    'Gerenciamento dos inventários e acompanhamento operacional.',
    TRUE
),
(
    'OPERADOR',
    'Operador',
    'Execução de contagens e recontagens autorizadas.',
    TRUE
);

-- ============================================================
-- 12. PERMISSOES DO ADMINISTRADOR
-- Todas as permissões cadastradas.
-- O escopo GLOBAL deverá ser atribuído separadamente.
-- ============================================================

INSERT INTO inventario.perfil_permissoes
    (perfil_id, permissao_id)
SELECT
    pf.id,
    pe.id
FROM inventario.perfis pf
CROSS JOIN inventario.permissoes pe
WHERE pf.codigo = 'ADMINISTRADOR';

-- ============================================================
-- 13. PERMISSOES DO GESTOR
-- ============================================================

INSERT INTO inventario.perfil_permissoes
    (perfil_id, permissao_id)
SELECT
    pf.id,
    pe.id
FROM inventario.perfis pf
JOIN inventario.permissoes pe
    ON pe.codigo IN (
        'inventario.visualizar',
        'inventario.criar',
        'inventario.editar',
        'inventario.finalizar',

        'contagem.visualizar',

        'recontagem.visualizar',
        'recontagem.executar',
        'recontagem.finalizar',

        'coleta.executar',
        'coleta.finalizar',

        'importacao.visualizar',
        'importacao.iniciar',
        'importacao.consultar_erros',

        'relatorios.visualizar',
        'relatorios.exportar',

        'usuarios.visualizar'
    )
WHERE pf.codigo = 'GESTOR';

-- ============================================================
-- 14. PERMISSOES DO OPERADOR
-- Acesso exclusivo ao módulo de coleta avulsa.
-- ============================================================

INSERT INTO inventario.perfil_permissoes
    (perfil_id, permissao_id)
SELECT
    pf.id,
    pe.id
FROM inventario.perfis pf
JOIN inventario.permissoes pe
    ON pe.codigo IN (
        'coleta.executar',
        'coleta.finalizar'
    )
WHERE pf.codigo = 'OPERADOR';

COMMIT;
