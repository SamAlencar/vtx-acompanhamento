# Instruções globais (VS Code/Copilot) — vtx-acompanhamento

A fonte manda: `AGENTS.md` deste repositório e o `vtx-core`. Este arquivo
é só a superfície do Copilot; divergência resolve-se pela fonte.

- Pedido curto do Samuel: classifique a intenção (aprovar desenho,
  executar tarefa, revisar PR, começar projeto, corrigir algo, fila de
  aprovações) pelo roteador do `AGENTS.md`; ele é avisado da necessidade
  de aprovação, com pedido estruturado registrado, contexto, opções e
  recomendação, e os agentes retomam citando o registro.
- Ressalvas: concepção das três etapas já respondida, reprova rolagem no
  painel geral, instruções visíveis, decisão escondida e visual genérico;
  portão de desenho antes de redesenho, VTX-306 e VTX-094; canal de
  decisões por registro estruturado como PR (A2-2026-012); só dado
  sintético rotulado, dado real só atrás do Access após decisão; nenhuma
  chave no chat, no front ou no repositório; sem custo, produção ou
  publicação sem A2.
- Encerramento: registre sozinho decisão/backlog, evidência, testes/CI,
  PR para revisão independente, frequência de acesso e declaração de
  reuso. Quem produz não aprova o próprio PR.
Requisitos de 2026-12-19: detalhe por projeto além de números; kanban/canvas decidido com backlog, etapas e tarefas clicáveis que abrem detalhes; gráfico visual do fluxo planejado com dependências; Gantt adaptado controlado pelo orquestrador com previsto em faixa, executado por evento/evidência, fluxos paralelos e alocação de recursos, botão liga/desliga do planejado passado e executado sempre visível; pergunta e resposta textual no chat em etapas, HTML só visual/interativo.
Aprovação do desenho começa de onde paramos: visual inicial das propostas A/B/C, base B recomendada (lista por urgência), não da tela atual da plataforma.
Abra primeiro `concepcao/propostas-desenho.html` deste repositório (propostas A/B/C, só dado sintético rotulado), nunca a tela atual (`web/`/`index.html`).
