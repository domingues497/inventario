# Pendências — Inventário Witmarsum

Este documento registra o que ainda precisa ser desenvolvido, validado ou decidido para concluir o sistema. Atualizar os itens conforme forem implementados e testados.

Legenda:
- `[ ]` Pendente
- `[x]` Concluído e validado
- `[!]` Requer decisão, acesso ou validação adicional

## 1. Prioridade imediata — preparar o ambiente Windows

- [ ] Documentar versão do PostgreSQL do servidor e versão recomendada para desenvolvimento.
- [ ] Instalar Python e Node.js no Windows.
- [ ] Criar e ativar ambiente virtual Python.
- [ ] Instalar `backend/requirements.txt`.
- [ ] Executar `npm ci` no frontend.
- [ ] Configurar `DATABASE_URL` local.
- [ ] Configurar acesso Oracle somente se a máquina Windows tiver VPN/rede e autorização.
- [ ] Corrigir ou documentar a diferença de porta: `backend/run.py` usa 8000 ao executar diretamente, enquanto `frontend/vite.config.ts` encaminha `/api` para 8001.
- [ ] Validar `GET /api/v1/health` no Windows.
- [ ] Validar login, sessão e CSRF no Windows.

## 2. Segurança do pacote e credenciais

- [ ] Tratar como expostas as credenciais que estavam no arquivo `backend/.env` incluído no ZIP de transferência.
- [ ] Trocar a senha do usuário de banco PostgreSQL utilizada nesse arquivo.
- [ ] Trocar a senha de acesso Oracle utilizada nesse arquivo.
- [ ] Gerar nova `SECRET_KEY` para os ambientes apropriados.
- [ ] Avaliar se as credenciais precisam ser revogadas/rotacionadas também em outros serviços.
- [ ] Verificar se `backend/cookies.txt` e `backend/csrf.json` contêm sessões ou tokens e mantê-los fora de pacotes compartilhados.
- [ ] Remover dumps de banco de pacotes de código distribuídos.
- [ ] Criar `.gitignore` na raiz, se ainda não existir, cobrindo `.env`, `.venv`, `node_modules`, logs, caches, dumps e arquivos temporários.
- [ ] Criar `.env.example` no backend com nomes das variáveis, sem valores secretos.

## 3. Acesso operacional para usuários com escopo SETOR

**Problema identificado:** `GET /api/v1/inventarios` lista inventários com acesso integral (escopos GLOBAL e INVENTARIO). O operador com escopo SETOR não consegue usar essa listagem geral. A rota de setores do inventário também exige acesso ao inventário e não resolve, por si só, a seleção operacional do setor.

**Implementado:** `GET /api/v1/operacional/inventarios-setores` em `backend/app/routes/operacional.py`, protegida por `contagem.visualizar`. Retorna somente inventários em situação `ABERTO` com seus setores ativos, respeitando o escopo do usuário (GLOBAL, INVENTARIO ou SETOR).

- [x] Definir contrato de uma rota operacional para listar somente inventários e setores autorizados ao usuário.
- [x] Implementar consulta usando `usuario_escopos`, `inventarios`, `inventario_setores` e `setores`.
- [x] Para GLOBAL, retornar inventários e setores ativos dentro das regras operacionais.
- [x] Para INVENTARIO, retornar somente os inventários autorizados e seus setores ativos.
- [x] Para SETOR, retornar somente o inventário e setor expressamente autorizados.
- [x] Respeitar associação ativa entre inventário e setor.
- [x] Respeitar situação ativa do setor e do usuário.
- [x] Proteger a rota com permissão funcional apropriada.
- [ ] Validar acesso negado para usuário sem escopo.
- [ ] Validar que um usuário SETOR não consiga consultar outro setor alterando IDs na URL.
- [ ] Validar que a rota não exponha inventários/setores fora do escopo.
- [x] Documentar o contrato JSON da rota para o frontend.

**Contrato JSON da rota operacional:**

```
GET /api/v1/operacional/inventarios-setores

{
  "success": true,
  "total": 1,
  "inventarios": [
    {
      "id": 1,
      "codigo": "INV-2026-01",
      "descricao": "Inventário anual",
      "status": "ABERTO",
      "setores": [
        { "id": 10, "codigo": "S01", "nome": "Mercearia" }
      ]
    }
  ]
}
```

## 4. Tela de primeira contagem

**Implementado:** `frontend/src/pages/Contagens.tsx` + `frontend/src/pages/Contagens.css`, ligada à rota `/contagens` em `frontend/src/App.tsx`. A tela consome a rota operacional e os endpoints de contagem existentes. O serviço `consultar_contagem` foi estendido para retornar as leituras ativas por produto (`leituras`), permitindo a remoção de leitura específica na interface.

- [x] Criar `frontend/src/pages/Contagens.tsx`.
- [x] Criar folha de estilos correspondente.
- [x] Substituir o placeholder da rota `/contagens`.
- [x] Carregar inventários/setores pela futura rota operacional autorizada.
- [x] Exibir somente inventários e setores permitidos ao usuário.
- [x] Permitir selecionar inventário e setor.
- [x] Consultar primeira contagem existente pela rota GET:
  `/api/v1/contagens/{inventario_id}/setores/{setor_id}/contagens/primeira`.
- [x] Se não existir contagem, exibir ação para iniciar.
- [x] Iniciar pela rota POST de primeira contagem.
- [x] Se a contagem estiver ABERTA, permitir retomada.
- [x] Se estiver FINALIZADA, apresentar estado de somente leitura.
- [x] Exibir o status da contagem e os totais.
- [x] Implementar campo de leitura com foco adequado para leitor de código de barras.
- [x] Permitir digitação manual do código.
- [x] Implementar seleção de tipo de código conforme contrato do backend.
- [x] Enviar leitura para a API.
- [x] Tratar retorno `SELECAO_NECESSARIA` e exibir candidatos para seleção.
- [x] Tratar código não cadastrado e mensagens de validação.
- [x] Atualizar lista e totais após cada leitura bem-sucedida.
- [x] Exibir feedback claro de sucesso e erro.
- [x] Implementar ação de desfazer última leitura, respeitando permissão.
- [x] Implementar remoção de leitura específica, exigindo motivo quando aplicável.
- [x] Implementar confirmação antes de finalizar.
- [x] Impedir novas leituras depois da finalização.
- [ ] Testar operação com usuários GLOBAL, INVENTARIO e SETOR.
- [ ] Testar operação com usuário sem permissão.
- [ ] Testar comportamento de sessão expirada e CSRF.

## 5. Regras de primeira contagem a preservar

Estas regras foram confirmadas:

- [x] Primeira contagem é livre: não deve carregar previamente uma lista de produtos para o operador contar.
- [x] Produto só aparece no resultado se tiver ao menos uma leitura ativa.
- [x] Quantidade do produto corresponde à soma das leituras válidas.
- [x] Produto sem leitura não deve aparecer.
- [x] Não criar linhas artificiais com quantidade zero.
- [ ] Criar testes automatizados para comprovar essas regras.
- [x] Garantir que a consulta de relatório aplique exatamente o mesmo critério.
- [x] Garantir que o TXT aplique exatamente o mesmo critério.

## 6. Tipos de código e cadastro provisório

- [x] Serviço interno reconhece BARCODE, COOPERA e VELOZ.
- [x] Serviço permite cadastro provisório para código de barras desconhecido na primeira contagem.
- [x] Serviço rejeita códigos desconhecidos de COOPERA e VELOZ.
- [x] Rota de registro de leitura aceita BARCODE, COOPERA e VELOZ.
- [x] Decidir se VELOZ deve ser aceito na primeira contagem. (decidido: aceitar)
- [x] Se aprovado, ajustar validação da rota. (testes pendentes no item 12)
- [ ] Testar código duplicado e seleção explícita do produto.
- [ ] Testar código de barras desconhecido e criação provisória.
- [ ] Definir processo para revisar e regularizar produtos provisórios.

## 7. Relatórios

**Implementado:** serviço `backend/app/services/relatorio_service.py` e rotas `backend/app/routes/relatorios.py` (`/api/v1/relatorios`). Tela `frontend/src/pages/Relatorios.tsx` + `Relatorios.css`, ligada à rota `/relatorios`.

Endpoints:
- `GET /api/v1/relatorios/primeira-contagem/<inventario_id>?setor_id=<id>` (permissão `relatorios.visualizar`).
- `GET /api/v1/relatorios/primeira-contagem/<inventario_id>/txt?setor_id=<id>` (permissão `relatorios.exportar`).

O `setor_id` é opcional; quando ausente, o relatório consolida todos os setores do inventário. A autorização por escopo é aplicada via `verificar_escopo`.

### 7.1 Relatório completo em tela

- [x] Definir colunas e informações do relatório.
- [x] Definir filtros necessários (inventário, setor, contagem, situação, período). (v1: inventário e setor)
- [x] Criar endpoint de consulta.
- [x] Aplicar autorização por inventário e setor.
- [x] Retornar somente produtos com leitura ativa na primeira contagem.
- [x] Consolidar quantidade por produto.
- [x] Exibir código Oracle, Coopera, Veloz e/ou código de barras conforme disponibilidade.
- [x] Exibir descrição, unidade e grupo, conforme dados existentes.
- [x] Criar página React de relatório.
- [x] Implementar paginação, ordenação e filtros se necessários.
- [ ] Validar consistência dos totais com a tela de contagem.

### 7.2 Exportação TXT básica

**Formato decidido:** cada linha com `CODIGO,QUANTIDADE`, separador `,`, decimal `.`, encoding UTF-8 sem BOM, sem cabeçalho.

- [x] Definir formato do arquivo TXT (separador, encoding, cabeçalho e ordem das colunas). (decidido, ver acima)
- [x] Criar endpoint de exportação.
- [x] Aplicar autorização por inventário e setor.
- [x] Exportar somente produtos com leitura ativa.
- [x] Consolidar quantidade por produto.
- [x] Definir nome do arquivo e padrão de data.
- [ ] Testar acentuação e abertura no Windows.
- [ ] Comparar quantidade de linhas e totais com o relatório em tela.

## 8. Recontagem

**Implementado:** tela `frontend/src/pages/Recontagens.tsx` + `Recontagens.css`, ligada à rota `/recontagens` (roteada em `App.tsx` e no menu de `MainLayout.tsx`). O serviço `backend/app/services/contagem_service.py` ganhou `listar_recontagens` e `listar_produtos_para_recontagem`; as rotas correspondentes estão em `backend/app/routes/contagens.py`.

- [x] Definir o fluxo operacional da recontagem com o responsável pelo processo.
- [x] Criar interface para selecionar produtos que serão recontados.
- [x] Validar se a lista de produtos para recontagem deve ser restrita ao setor. (decidido: restrita ao setor; criado `listar_produtos_para_recontagem`, que exige primeira contagem FINALIZADA e considera somente produtos com leitura ativa, mesmo critério do relatório)
- [x] Implementar início de recontagem.
- [x] Implementar registro de leituras da recontagem.
- [x] Implementar finalização.
- [x] Implementar cancelamento.
- [x] Validar permissões `recontagem.solicitar` e `recontagem.finalizar`. (corrigido: `recontagem.solicitar` não existe no catálogo; ações usam `recontagem.executar`, listagem usa `recontagem.visualizar` e finalização usa `recontagem.finalizar`)
- [ ] Testar divergências entre primeira contagem e recontagem.
- [ ] Definir se e como divergências serão apresentadas nos relatórios.

## 9. Inventários e setores — interface

**Implementado:** `frontend/src/pages/Inventarios.tsx` + `Inventarios.css` e `frontend/src/pages/Setores.tsx` + `Setores.css`, ligadas às rotas `/inventarios` e `/setores` (roteadas em `App.tsx` e no menu de `MainLayout.tsx`). O controle visual por permissão usa `temPermissao` exposto pelo `AuthContext` a partir das permissões retornadas por `/auth/login` e `/auth/me`.

- [x] Criar tela de listagem de inventários.
- [x] Criar formulário de criação.
- [x] Criar formulário de edição em RASCUNHO.
- [x] Criar gestão de setores associados ao inventário.
- [x] Exibir situação do inventário.
- [x] Implementar abertura e finalização com confirmação.
- [x] Implementar cancelamento com confirmação e motivo, se exigido pela regra.
- [x] Criar tela de cadastro/listagem de setores, se estiver no escopo da primeira entrega.
- [x] Aplicar controle visual por permissões sem substituir a validação obrigatória do backend.

## 10. Importação Oracle

- [ ] Testar conexão Oracle a partir do Windows.
- [ ] Testar conexão Oracle no ambiente Linux de produção.
- [ ] Validar importação completa de catálogo.
- [ ] Validar retomada de importação interrompida.
- [ ] Validar checkpoint e tratamento de erros.
- [ ] Validar contagem de produtos importados e rejeitados.
- [ ] Validar códigos Oracle, Coopera, Veloz e barras.
- [ ] Validar atualização de produtos já existentes.
- [ ] Definir procedimento para nova importação após inventário aberto, se aplicável.
- [ ] Documentar requisitos de rede, VPN e credenciais.

## 11. Banco, migrações e integridade

- [ ] Documentar versão real do PostgreSQL no servidor.
- [ ] Documentar estrutura completa do schema `inventario`.
- [ ] Revisar todas as migrações em ordem.
- [ ] Validar restauração em banco limpo de teste.
- [ ] Confirmar se a baseline exige schema previamente criado.
- [ ] Criar procedimento reproduzível de instalação do banco.
- [ ] Criar backup automático e política de retenção.
- [ ] Testar restauração do backup.
- [ ] Revisar índices das consultas mais utilizadas.
- [ ] Revisar integridade referencial e exclusões.
- [ ] Documentar estratégia de dados de teste sem informações reais.

## 12. Testes automatizados e homologação

- [ ] Criar testes unitários para serviços de inventário.
- [ ] Criar testes unitários para primeira contagem.
- [ ] Criar testes de autorização para GLOBAL, INVENTARIO e SETOR.
- [ ] Criar testes de integração das rotas de autenticação.
- [ ] Criar testes de integração para registrar leitura.
- [ ] Testar leituras duplicadas.
- [ ] Testar código desconhecido.
- [ ] Testar desfazer e remover leitura.
- [ ] Testar finalização e bloqueio de novas leituras.
- [ ] Testar recontagem.
- [ ] Testar relatórios e TXT.
- [ ] Executar `npm run build`.
- [ ] Executar lint frontend.
- [ ] Executar compilação/verificação do backend.
- [ ] Homologar com operador de setor, supervisor e administrador.
- [ ] Registrar evidências dos testes e critérios de aceite.

## 13. Implantação e operação

- [ ] Definir instalação definitiva no Windows de desenvolvimento e no Linux de produção.
- [ ] Documentar serviço Gunicorn/systemd utilizado no servidor.
- [ ] Documentar proxy reverso e HTTPS, se aplicável.
- [ ] Configurar variáveis de produção sem expor segredos.
- [ ] Configurar logs e rotação.
- [ ] Configurar monitoramento e alertas.
- [ ] Definir rotina de backup do PostgreSQL.
- [ ] Testar procedimento de atualização e rollback.
- [ ] Documentar responsável técnico e procedimento de suporte.

## 14. Critérios mínimos para considerar a primeira entrega pronta

- [ ] Usuário autentica e tem acesso conforme permissão e escopo.
- [ ] Operador visualiza somente os inventários/setores autorizados.
- [ ] Operador inicia ou retoma uma primeira contagem.
- [ ] Operador registra leituras por código de barras ou código autorizado.
- [ ] Sistema trata produto duplicado e código desconhecido conforme regra.
- [ ] Sistema soma corretamente as leituras.
- [ ] Produto sem leitura não aparece no resultado.
- [ ] Operador consegue finalizar a contagem.
- [ ] Relatório completo em tela apresenta os dados corretos.
- [ ] TXT contém os mesmos produtos e quantidades do relatório.
- [ ] Testes de autorização e integridade foram aprovados.
- [ ] Backup e restauração foram testados.

## 15. Próxima sequência recomendada

1. Proteger e higienizar o pacote de transferência e rotacionar credenciais expostas.
2. Preparar o ambiente Windows e restaurar um banco de testes.
3. Implementar a rota operacional de inventários/setores autorizados.
4. Desenvolver a tela de primeira contagem.
5. Testar leitura, retomada, desfazer e finalização.
6. Desenvolver relatório em tela.
7. Desenvolver exportação TXT.
8. Validar recontagem.
9. Homologar permissões, relatórios e restauração.
10. Preparar implantação.

---

**Observação de controle:** itens marcados como concluídos representam funcionalidades identificadas no código ou verificações já executadas durante o desenvolvimento. Não significam que todos os cenários estejam homologados em produção. Atualize o status somente após teste reproduzível.
