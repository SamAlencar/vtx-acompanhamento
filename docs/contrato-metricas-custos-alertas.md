# Contrato — métricas, custos e alertas (VTX-093)

Aba **Métricas, custos e alertas** da interface interna (`web/`):
vazão, lead time, retrabalho, CI, cota de tokens, custos por projeto
e planos ativos, com alertas derivados dos limiares declarados na
fonte. É distinta da aba de métricas de uso de recursos (VTX-076),
que mede frequência de acesso dos agentes aos arquivos.

## Regra central: somente leitura

A plataforma não executa ação nenhuma: alerta não cancela plano, não
altera cota, não despacha correção e não escreve em fonte alguma.
Decisão sobre custo, plano ou cota é do gestor, fora desta tela
(fila de aprovações da VTX-092 e registro oficial de decisões).

## Fonte nesta etapa: fixture sintética

`data/metricas-operacionais.synthetic.json`,
`meta.kind: "synthetic-operational-metrics"`, `contract_version: 1`.
Projetos são `demo-*`; custos, planos, cota e métricas são fictícios.
Nenhum dado real, nenhum segredo, nenhuma publicação nova.

A fonte real só entra atrás do Cloudflare Access (VTX-096, parcial
nomeada com dono Samuel), gerada das fontes oficiais (backlog e
diários para vazão/lead time, PRs para retrabalho, CI para
execuções, registro de custos/planos e cota do provedor). Trocar a
fixture pela fonte real exige manter este contrato ou versioná-lo no
mesmo PR; campo novo sem atualizar contrato, validação e testes não
entra. A validação (`web/metricas-operacionais-logica.js`) é
fail-closed: chaves exatas em todos os objetos, tipos e faixas
conferidos, projeto fora do padrão sintético `demo-*` recusado nesta
etapa, semana duplicada ou fora do período recusada, p85 menor que a
mediana recusado, retrabalho maior que PRs e sucessos de CI maiores
que execuções recusados.

## Esquema

### `periodo` e `limiares`

`periodo.inicio`/`fim` delimitam as semanas. `limiares` declara:
sucesso mínimo de CI (%), retrabalho máximo (%), lead time p85
máximo (h), cota de tokens em atenção e crítica (%), custo semanal
máximo por projeto (R$) e janela de renovação de plano (dias).
Limiar é dado da fonte, não constante escondida no código.

### `semanas[]` — série por projeto e semana

| Campo | Conteúdo |
|---|---|
| `semana_inicio`, `projeto` | semana (segunda-feira) e projeto `demo-*`; par único |
| `tarefas_concluidas` | vazão da semana (tarefas concluídas com evidência) |
| `prs_mesclados` | PRs mesclados na semana |
| `lead_time_mediana_horas`, `lead_time_p85_horas` | lead time da semana; p85 ≥ mediana |
| `prs_com_retrabalho` | PRs mesclados que tiveram ciclo de correção; ≤ `prs_mesclados` |
| `ci_execucoes`, `ci_sucessos`, `ci_duracao_mediana_min` | CI da semana; sucessos ≤ execuções |
| `custo_brl` | custo operacional atribuído ao projeto na semana |
| `tokens_usados` | tokens consumidos pelo projeto na semana |

Agregados da tela: vazão média por semana distinta; lead time
mediano como mediana das medianas semanais ponderada por PRs
(aproximação declarada, não mediana bruta de cada PR) e p85 máximo;
retrabalho e sucesso de CI ponderados pelos denominadores; custo
total e médio semanal. Recorte sem registros mostra `—`, nunca
zero inventado.

### `cota_tokens` — cota global do período

`limite_periodo`, `usado_periodo` e `renova_em`. A cota é global,
não por projeto: o filtro de projeto não reparte a cota, e a tela
rotula o cartão como global. Tokens por projeto vêm de
`semanas[].tokens_usados` e não são somados à cota.

### `planos_ativos[]` — compromissos recorrentes

`id` único, `nome`, `projeto`, `custo_mensal_brl`, `renova_em` e
`estado` (`ativo` ou `cancelamento_agendado`). Custo mensal de plano
ativo é compromisso futuro e **não** é somado ao custo semanal já
incorrido, para não contar duas vezes.

## Alertas derivados

`avaliarAlertas` deriva, no recorte filtrado: sucesso de CI abaixo
do limiar; retrabalho acima; lead time p85 máximo acima; custo
semanal de projeto acima (um alerta por semana/projeto); cota de
tokens global em atenção ou crítica; plano ativo renovando dentro
da janela declarada (crítico se a renovação já venceu). Plano com
cancelamento agendado não gera alerta de renovação. Severidades:
`critico` antes de `atencao`, com filtro na tela.

## Limites nomeados

- Publicação protegida e teste negativo sem login: VTX-096,
  parcial nomeada, dono Samuel. Esta tela não publica nada.
- Alimentação com dado real (gerador a partir das fontes oficiais)
  só atrás do Access; nesta etapa, só a fixture sintética.
- Dependências declaradas VTX-091 (atividade/handoffs, parcial
  nomeada) e VTX-118 (ferramentas/conexões, em PR) não são
  duplicadas aqui: esta aba não mostra atividade nem conexões.
- A tela não substitui as fontes oficiais; é leitura agregada.
