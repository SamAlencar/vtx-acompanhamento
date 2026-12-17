# VTX-118 — ferramentas e conexões por projeto

Data: 2026-12-17  
Repositório: `SamAlencar/vtx-acompanhamento`  
PR: [#14](https://github.com/SamAlencar/vtx-acompanhamento/pull/14)  
Branch: `feat/vtx-118-conexoes-projeto`

## Aceite e dependências

O backlog mestre do `vtx-core` define VTX-118 como interface web de ferramentas e conexões por projeto, com filtros por projeto, ferramenta, ambiente e estado e link para o documento do catálogo. Dependências declaradas: VTX-096, VTX-117 e VTX-112. A matriz F12/VTX-112 e o contrato de manifesto VTX-115 foram consultados; a tela usa os IDs e links do catálogo existente e o vocabulário de tipo, ambiente e estado do contrato.

## Entrega executável

- Aba web acessível integrada à navegação existente.
- Filtros combináveis por projeto, ferramenta, ambiente e estado.
- Contadores calculados sobre o conjunto filtrado e estado vazio explícito.
- Links para as fichas do catálogo no repositório `vtx-core`, com `noopener noreferrer`.
- Fixture de três projetos `demo-*` e seis conexões sintéticas; nenhuma representa configuração operacional.
- Validação estrita dos campos e enums, IDs de catálogo, IDs de projeto, unicidade e URLs de catálogo; campos extras, inclusive credenciais, são recusados.
- Build local e Cloudflare Pages copiam a fixture para `web/data/`; arquivo gerado continua fora do Git.

## Limites

A tela é somente leitura. Não consulta APIs, não verifica disponibilidade, não resolve `segredo_ref`, não carrega variáveis de ambiente, não instala ferramentas, não cria contas/tokens, não ativa conexões, não escreve manifestos e não publica o site. O estado exibido é declarativo e sintético, não uma medição de saúde. A fixture não contém estado `ativa`. Nenhum dado real, pessoal ou segredo foi usado.

A autenticação e a hospedagem seguem o portão da VTX-096/ADR existente; este PR não altera configuração de Access, não faz deploy e não autoriza custo.

## Testes

`tests/conexoes.test.mjs` cobre fixture sintética, vínculo com catálogo, filtros combinados, resultado vazio, resumo, ferramenta ausente, URL externa, estado inválido e rejeição de campos extras/credenciais. O workflow executa os testes Node e a suíte Python existente, além de verificações de sintaxe JS. Resultado do CI deve ser lido na HEAD final do PR; não se presume verde antes da execução.

## Frequência e reuso

Leituras do conector nesta execução: contrato de conexões VTX-115 (1), schema VTX-115 (1), matriz e catálogo F12/VTX-112 (1), backlog mestre VTX-118 (1), plano VTX-112 (1), PRD MVP (1), README/JS/HTML/CSS/testes/workflow existentes do repositório de acompanhamento (uma leitura por arquivo relevante). A contagem registra consultas feitas nesta execução, não telemetria automática.

Reuso: navegação por abas e controle ARIA existentes, tokens CSS e componentes de card/notice/filter existentes, convenção de fixture sintética, Node built-in test runner e workflow CI existente. Nenhuma dependência, biblioteca, skill ou ferramenta externa nova.

## Reconciliação e governança

VTX-118 permanece no backlog mestre como tarefa a revisar; este PR não altera o `vtx-core`, não muda status de backlog e não edita ROADMAP. A VTX-118 só deve ser considerada concluída após revisão independente e integração aprovada. Nenhuma A2 foi solicitada ou executada. PR aberto para revisão independente; o produtor não mescla o próprio PR.
