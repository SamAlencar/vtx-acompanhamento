# AGENTS.md — vtx-acompanhamento

Plataforma interna de acompanhamento da VTX. Idioma: pt-BR. Fonte da
verdade e governança: `SamAlencar/vtx-core` — em especial
`knowledge/processos/fluxo-padrao-editor.md` (VTX-309),
`knowledge/processos/governanca-e-aprovacoes.md` (A0–A3) e
`knowledge/processos/canal-decisoes.md` (A2-2026-012). Trabalho vira
artefato no repositório; não fica só na conversa.

## Pedido curto do Samuel (fluxo padrão no editor)

Samuel pede curto, em linguagem natural, e é avisado quando uma aprovação
dele é necessária; ele não monta prompt detalhado. Da frase sozinha,
classifique a intenção — aprovar desenho, executar tarefa, revisar PR,
começar projeto, corrigir algo ou mostrar a fila de aprovações — e descubra
papel, documentos e ressalvas. Decisão dele vira pedido estruturado
registrado e aviso com contexto, opções, trade-off, custo, reversibilidade
e recomendação; silêncio nunca aprova; com a decisão registrada e mesclada,
retome citando o registro, sem ele repetir a tarefa. Aprovação de desenho
abre sessão interativa neste repositório começando de onde paramos:
o visual inicial das propostas de desenho A/B/C, com a base B (lista
por urgência) recomendada, e não da tela atual da plataforma. Abrir e mostrar primeiro o arquivo
`concepcao/propostas-desenho.html` deste repositório (propostas A/B/C,
só dado sintético rotulado), nunca a tela atual (`web/`/`index.html`).
Ajustar essa base em linguagem natural, recarregar, repetir até ele
dizer aprovado.

Sessão: confirme em uma linha o que entendeu e o que vai fazer, branch
própria, resultado visível a cada rodada. Encerramento: registre sozinho
decisão/backlog reconciliados no core, evidência, testes e CI, PR para
revisão independente, frequência de acesso e declaração de reuso. Quem
produz não aprova nem integra o próprio PR. Pendência de Samuel fica
nomeada com dono e a tarefa segue parcial visível.

## Ressalvas deste projeto

- **Concepção em três etapas já respondida por Samuel** (triagem,
  aprofundamento e direcionamento, 2026-12-17): estado geral primeiro,
  projetos por urgência (decisão aguardando Samuel > CI vermelho/PR
  travado > frente parada > bloqueio antigo), resumo rápido, densidade
  alta sem rolagem da página (só rolagem interna), decisões a um clique
  com bloco oculto quando vazio, painel personalizável com detalhe
  mínimo/detalhado, modo estreito ao lado do VS Code só com ícones na
  versão resumida, métricas em barra inferior, visual tecnológico mono
  com destaque ciano missão `#22d3ee`, tema automático personalizável,
  frequência de acesso em área separada e previsão só em faixa, sem
  exibir confiança. Não reabrir o que ele já respondeu.
- **Detalhe por projeto e visões decididas (2026-12-19)**: detalhe por
  projeto além de números é imprescindível. Kanban está decidido e será
  utilizado: painel estilo kanban/canvas com backlog, etapas e tarefas em
  cada etapa, clique na tarefa abre detalhes. Ao lado, gráfico visual do
  fluxo planejado com etapas a seguir e dependências, e Gantt adaptado
  controlado pelo orquestrador, registrando previsto em faixa (sem data
  seca) e executado só por evento/evidência, com fluxos paralelos e
  alocação de recursos (frentes) para prever capacidade, dependências e
  marcos de decisão; tarefa aguardando gatilho sem barra inventada.
  Visualização opcional, com botão liga/desliga do planejado passado;
  executado sempre visível.
- **Concepção: chat para texto, HTML só visual (2026-12-19)**: pergunta e
  resposta textual é conduzida pelo próprio agente no chat, em etapas,
  sem formulário externo; HTML só quando for visual ou interativo e
  ajudar a concepção, como escolher layout, fontes, tipo de menu,
  efeitos visuais, cores e organização visual.
- **Critérios de reprovação dele**: rolar a página no painel geral,
  instruções visíveis e botões com texto longo, decisão escondida ou a
  mais de um clique e visual genérico reprovam na hora.
- **Portão de desenho**: nenhum redesenho da interface, cartão de decisões
  (VTX-306) ou semana de uso real (VTX-094) antes de Samuel aprovar o
  desenho editando interativamente no editor. A sessão começa de onde
  paramos, do visual inicial das propostas de desenho A/B/C com a base
  B recomendada (lista por urgência), não da tela atual da plataforma;
  propostas são base de partida, não aprovação. O visual inicial está
  versionado em `concepcao/propostas-desenho.html` (dado sintético); a
  sessão abre esse arquivo, não a tela atual da plataforma.
- **Canal de decisões**: registro estruturado como PR, válido só após
  validação e merge (A2-2026-012), com seis respostas — aprovar, aprovar
  com ressalva, recusar, pedir contexto, adiar sem cobrar e texto livre —
  desfazer antes de virar registro e ressalva como campo do registro.
  A função de servidor (VTX-305) aguarda o token dedicado de Samuel
  guardado como segredo na Cloudflare; nenhuma chave no chat, no front ou
  no repositório. Não criar ação de decisão fora desse canal.
- **Dado sintético**: interface interna atrás de Cloudflare Access só para
  Samuel, hoje só com dado sintético rotulado. Dado real só atrás do
  login e após decisão própria; JSON operacional não é publicado nem
  commitado. Sem segredo, credencial ou dado pessoal em prompt, commit ou
  chat; valor sintético com formato de credencial é montado em tempo de
  execução, nunca como literal.
- **Sem custo novo, produção, domínio ou publicação** sem decisão A2 de
  Samuel. Plugin próprio de editor está fora; o modo estreito é layout
  web reaproveitado.

## Como trabalhar aqui

- Testes: `python3 -m unittest discover -s tests -v` e
  `node --check src/app.js`. Rode antes de abrir PR.
- PR pequeno, pacote inteiro com evidência; merge só com CI verde na HEAD
  exata e veredito aprovado de revisor independente nessa HEAD.
- Superfícies: Cursor em `.cursor/rules/` e Copilot em
  `.github/copilot-instructions.md` espelham este arquivo; mudou um, os
  outros acompanham no mesmo PR.
