# Evidência — VTX-093: métricas, custos e alertas

Data: 2026-12-17. Produtor: subagente de Devi (a frente ChatGPT da
VTX-093 recusou repetidamente; área disjunta das frentes
VTX-118/160/285/152, com sobreposição mínima e nomeada abaixo).
Somente dado sintético; sem A2, custo, publicação, segredo ou dado
real. Produtor não mescla nem revisa o próprio PR.

## Aceite (backlog mestre do vtx-core)

> VTX-093 — Interface web: métricas, custos e alertas. Fase F11,
> entregável `vtx-acompanhamento/web/`. Notas: "Vazão, lead time,
> retrabalho, CI, cota de tokens, planos ativos." Dependências
> declaradas: VTX-091, VTX-092, VTX-118.

## O que foi entregue

- Aba **Métricas, custos e alertas** em `web/index.html`, ao lado de
  Portfólio, Métricas de uso de recursos e Aprovações e decisões,
  com os mesmos padrões (DOM seguro via `textContent`, abas com
  teclado, estados de erro e vazio, somente leitura).
- Cartões do recorte filtrado por projeto: vazão média semanal,
  lead time mediano (mediana das medianas semanais ponderada por
  PRs, aproximação declarada na tela e no contrato) com p85 máximo,
  retrabalho em PRs, sucesso de CI com execuções, custo no período,
  cota de tokens global e planos ativos com custo mensal.
- Série semanal por projeto (vazão, lead mediana/p85, retrabalho,
  CI com duração mediana, custo, tokens), custos e tokens por
  projeto e tabela de planos ativos com renovação e estado.
- **Alertas derivados dos limiares da fonte** (não constantes no
  código): CI abaixo do limiar, retrabalho acima, lead p85 acima,
  custo semanal de projeto acima, cota de tokens em atenção/crítica
  e plano ativo renovando na janela declarada (crítico se vencido),
  com filtro por severidade. Nenhum alerta executa ação.
- Fixture sintética `data/metricas-operacionais.synthetic.json`
  (2 projetos `demo-*`, 3 semanas, 3 planos cobrindo ativo e
  cancelamento agendado, cota em atenção), contrato em
  `docs/contrato-metricas-custos-alertas.md`, build da fixture no
  README de `web/` e CI cobrindo sintaxe e testes novos.
- Validação fail-closed em `web/metricas-operacionais-logica.js`:
  chaves exatas, tipos/faixas, projeto só `demo-*`, semana única e
  dentro do período, p85 ≥ mediana, retrabalho ≤ PRs, sucessos de
  CI ≤ execuções, ids de plano únicos, limiares coerentes.

## Evidência executada pelo produtor

- `node --check web/metricas-operacionais.js &&
  node --check web/metricas-operacionais-logica.js` — OK.
- `node --test tests/metricas-operacionais.test.mjs` — 5/5 testes
  verdes (agregados da fixture conferidos à mão: 36 tarefas,
  vazão 12/semana, retrabalho 25%, CI 226/246, custo R$ 2.381,50,
  cota 86,5%, 2 planos ativos R$ 360/mês; alertas por limiar;
  cota crítica e plano vencido; 20 casos fail-closed; recorte
  vazio sem métrica inventada).
- Testes Node vizinhos reexecutados: métricas de uso, aprovações e
  conexões verdes (ver corpo do PR).
- Simulação de renderização com DOM mínimo e `fetch` da fixture:
  vazão 12,0 tarefas/semana, lead 21,9 h (p85 máx. 80 h),
  retrabalho 25,0%, CI 91,9% (246 execuções), custo R$ 2.381,50,
  cota 86,5%, 2 planos R$ 360,00/mês, 4 alertas renderizados.
- Suíte Python completa local: 78/78 testes verdes
  (`python3 -m unittest discover -s tests`, com
  `VTX_CORE_BACKLOG_LIB` apontando para o `backlog_lib.py` da main
  do vtx-core, como no CI). Ruff não instalado neste ambiente
  (declarado); o CI do PR é a evidência autoritativa.

## Reuso

Reaproveita a estrutura de abas, o padrão lógica-pura + testes Node
e o DOM seguro das abas de métricas de uso (VTX-076) e aprovações
(VTX-092), e a fronteira somente-leitura da VTX-096. Nenhuma
dependência nova, nenhum código copiado de fora do repositório.
A métrica de sucesso declarada por Samuel (tarefas concluídas com
evidência por hora) é a definição de vazão do contrato.

## Limites nomeados (fora deste aceite)

- Publicação protegida e teste negativo sem login: VTX-096,
  parcial nomeada, dono Samuel. Esta entrega não publica nada.
- Fonte com dado real: só atrás do Access, gerada das fontes
  oficiais; nesta etapa, só fixture sintética, como determinado
  no despacho. Projeto real na fixture é recusado pela validação.
- VTX-091 (atividade/handoffs) segue parcial nomeada; VTX-118
  (ferramentas/conexões) foi mesclada durante esta produção
  (PR #14, merge `ff643832`) e esta entrega foi ressincronizada
  sobre essa main, preservando a aba de conexões. Esta aba não
  duplica nenhuma das duas.
- Custo mensal de plano ativo não é somado ao custo semanal já
  incorrido (sem dupla contagem); cota de tokens é global e não é
  repartida pelo filtro de projeto.
