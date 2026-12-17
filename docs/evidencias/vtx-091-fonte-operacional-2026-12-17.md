# VTX-091 — fonte operacional de atividade e handoffs

Data: 2026-12-17
Base: `main` `0a030542e8f0ea916e424a2177122f05f1557f36`
Estado reivindicado: **parcial nomeada** (não concluída).

## O que faltava e o que foi entregue

A tela de atividade e handoffs com fixture sintética já estava mesclada
(PR #11). Faltavam a VTX-096 (Access/Cloudflare e publicação, dono
Samuel) e a fonte operacional real de eventos/handoffs com contrato de
registro. Esta entrega fecha a segunda parte executável sem decisão de
Samuel:

- `gerador/atividade.py`: deriva eventos `status_registrado` dos
  diários do backlog já consolidados pela `backlog_lib` canônica —
  allowlist de campos, notas livres fora, data com granularidade de
  dia (sem hora inventada), status fora do enum vira `null` contado
  na cobertura, tarefa repetida no mesmo diário ganha sufixo
  determinístico.
- Handoffs somente por payload declarado no contrato
  `knowledge/processos/handoff.schema.json` do `vtx-core`
  (schema_version 1, campos estritos espelhados), embrulhado em
  `{id, data, projeto, payload}` e fornecido ao gerador com
  `--handoffs-json`. Sem arquivo, a cobertura declara
  `handoffs_estado: nao_fornecidos` — ausência de fonte nunca vira
  zero handoffs, e nenhum handoff é inferido de diário ou PR.
- Integração em `gerador/gerar.py`: seção `atividade` no JSON privado
  e, no catálogo de projetos (VTX-097), uma seção por repositório
  derivada dos diários do snapshot. Validação fail-closed (campo
  desconhecido, enum fora do contrato, id duplicado, segredo
  conhecido recusam a fonte inteira; dado pessoal conhecido é
  redigido), reaproveitando os padrões já existentes no gerador.
- Contrato em `docs/contrato-atividade-handoffs.md`, exemplo
  exclusivamente sintético em `gerador/handoffs.synthetic.json` e
  ponteiros atualizados em `README.md`, `gerador/README.md`,
  `web/vtx-091.md` e `registro/SCHEMA.md`.

## Verificação (produtor, local)

- `tests/test_atividade.py`: 10 testes novos (derivação/allowlist/
  ordenação/duplicidade no dia, diário malformado, segredo bloqueado
  e dado pessoal redigido, payload fora do contrato, exemplo
  sintético, arquivo malformado sem ecoar conteúdo, cobertura honesta
  sem payload, integração com `construir_documento`).
- Suíte completa do repositório: 101/101 testes Python verdes
  (91 anteriores + 10 novos), com `VTX_CORE_BACKLOG_LIB` apontando
  para a `backlog_lib.py` da `main` do `vtx-core`; `node --check`
  nos arquivos do CI e testes Node existentes verdes.
- Ensaio somente-leitura sobre cópia local do mestre e do diário de
  2026-12-17 do `vtx-core`: JSON privado gerado fora da árvore com
  23 eventos derivados, 0 registros sem status válido e o handoff do
  exemplo sintético; nenhum dado real foi versionado.
- Ruff não está instalado no ambiente do produtor e não foi executado
  localmente (declarado); o workflow do PR é a verificação autoritativa.

## Declaração de reuso

Reutilizados: `backlog_lib.carregar` canônica e o fluxo do gerador
privado VTX-089/VTX-097 (`gerador/gerar.py`, incluindo padrões de
segredo/dado pessoal e gravação fora da árvore com permissão
restrita); contrato e validador de handoff do `vtx-core`
(`knowledge/processos/handoff.md`, `handoff.schema.json`,
`scripts/validar_handoff.py`) como fonte do schema espelhado; tela e
fixture sintética da VTX-091 (PR #11) sem alteração de comportamento;
padrão de contrato+evidência das VTX-092/VTX-093. Skills: nenhuma
instalada ou executada; nenhuma biblioteca, serviço ou ferramenta
externa nova.

## Registro de frequência de acesso

Registro declarado desta execução de produção (leituras pela API do
helper; não é telemetria automática): estado das frentes, conector e
skill de mudança oficial (1 conjunto); backlog mestre, diário de
2026-12-17 e ROADMAP do `vtx-core` (1 cada); contrato de handoff e
schema do `vtx-core` (1 cada); árvore e arquivos do
`vtx-acompanhamento` citados nesta evidência (1 conjunto). O registro
formal no `vtx-core` vai na reconciliação desta tarefa.

## Parciais nomeadas

1. **VTX-096 — Access/Cloudflare, ambiente protegido, publicação e
   teste negativo sem login:** dono Samuel; nada foi publicado nem
   configurado aqui, e a tela continua exibindo só a fixture
   sintética.
2. **Alimentação com dado real atrás do Access:** gerar o JSON
   privado a partir dos diários e dos payloads declarados e servi-lo
   na interface protegida depende do item 1; quem transfere trabalho
   continua validando o payload no `vtx-core` antes de transferir.

Sem A2 executada, custo, publicação, segredo, dado real/pessoal ou
mudança administrativa. Produtor não mescla nem revisa o próprio PR.
