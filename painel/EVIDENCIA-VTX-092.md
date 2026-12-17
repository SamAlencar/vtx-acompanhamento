# Evidência — VTX-092: fila de aprovações e registro de decisões

Data: 2026-12-16. Produtor: subagente de Devi (área disjunta das
frentes VTX-091/147/187/302/261). Somente dado sintético; sem A2,
custo, publicação, segredo ou dado real. Produtor não mescla nem
revisa o próprio PR.

## Aceite (backlog mestre do vtx-core, main `72ce2872`)

> VTX-092 — Interface web: fila de aprovações e registro de
> decisões. Entregável `vtx-acompanhamento/web/`. Notas: "Links para
> aprovar no GitHub; sem ações na plataforma."

## O que foi entregue

- Aba **Aprovações e decisões** em `web/index.html`, ao lado de
  Portfólio e Métricas, com os mesmos padrões (DOM seguro via
  `textContent`, abas com teclado, estados de erro e vazio).
- **Fila de aprovações**: itens aguardando (decisão do gestor A2 e
  PR para aprovar) com contexto, opções, recomendação, prioridade,
  projeto, tarefa, papel solicitante e data; ordenada por
  prioridade e pedido mais antigo; filtros por tipo e projeto e
  busca textual; resumo com aguardando, A2, decisões registradas e
  espera mais longa.
- **Registro de decisões**: aprovada/recusada/adiada com contexto,
  opção escolhida, justificativa, papel decisor e data, da mais
  recente à mais antiga.
- **Sem ações na plataforma**: nenhum botão de aprovar/recusar/
  registrar e nenhuma escrita; cada item linka para o PR/issue do
  GitHub onde a decisão acontece, e cada decisão para a evidência.
  A validação (`web/aprovacoes-logica.js`, fail-closed) só aceita
  URL `https://github.com/<owner>/<repo>/(pull|issues)/<n>`, sem
  credencial, query ou fragmento.
- Fixture sintética `data/aprovacoes.synthetic.json` (organização
  fictícia `exemplo-vtx`, 3 itens na fila cobrindo os dois tipos e
  3 decisões cobrindo os três resultados), contrato em
  `docs/contrato-aprovacoes-decisoes.md`, build da fixture no
  README de `web/` e CI cobrindo sintaxe e testes novos.

## Evidência executada pelo produtor

- `node --check web/aprovacoes.js && node --check web/aprovacoes-logica.js` — OK.
- `node --test tests/aprovacoes.test.mjs` — 7/7 testes verdes
  (validação, ordenação da fila e do registro, filtros, URL segura
  com 9 recusas, 12 casos fail-closed, fila vazia).
- Simulação de renderização com DOM mínimo e `fetch` da fixture:
  aguardando 3 (2 A2), decisões registradas 3, espera máxima
  2 dia(s), 3 cartões na fila, 3 no registro e os 6 links do
  GitHub renderizados.
- `python3 -m py_compile tests/test_web.py` — OK. A suíte Python
  completa e o restante do CI rodam no PR; ruff não está instalado
  neste ambiente local (declarado, não escondido).

## Reuso

Reaproveita a estrutura de abas e o padrão de módulo de lógica pura
+ testes Node da aba de métricas (VTX-076), o DOM seguro da VTX-096
e o formato de decisão do registro oficial `backlog/decisoes.yaml`
(pedido, contexto, opções, resultado, evidência). Nenhuma
dependência nova.

## Limites nomeados (fora deste aceite)

- Publicação protegida e teste negativo sem login: VTX-096, parcial
  nomeada aguardando o cartão da escrita na Cloudflare (dono:
  Samuel). Esta entrega não publica nada.
- Fila com dado real: só atrás do Access, gerada de
  `decisoes.yaml` e dos PRs abertos; nesta etapa, só fixture
  sintética, como determinado no despacho.
- O registro oficial continua sendo `decisoes.yaml` e o GitHub; a
  tela é leitura, não fonte da verdade.
