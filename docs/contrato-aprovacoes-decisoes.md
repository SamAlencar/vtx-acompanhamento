# Contrato — fila de aprovações e registro de decisões (VTX-092)

Aba **Aprovações e decisões** da interface interna (`web/`): o que
aguarda decisão do gestor ou de um revisor, com contexto suficiente
para decidir, e o registro do que já foi decidido, com justificativa.

## Regra central: sem ações na plataforma

A plataforma é somente leitura. Não há botão de aprovar, recusar ou
registrar: cada item da fila traz o link do GitHub (PR ou issue) onde
a decisão é tomada e registrada, e cada decisão registrada traz o
link da evidência. A validação aceita **somente** URL
`https://github.com/<owner>/<repo>/(pull|issues)/<número>` — sem
credencial, query ou fragmento; qualquer outro destino faz a fonte
inteira ser recusada (fail-closed), para a tela nunca virar atalho
para aprovação fora do GitHub.

## Fonte nesta etapa: fixture sintética

`data/aprovacoes.synthetic.json`, `meta.kind: "synthetic-approvals"`,
`contract_version: 1`. Projetos, tarefas e links são fictícios
(organização `exemplo-vtx`, inexistente). Nenhum dado real, nenhum
segredo, nenhuma publicação nova.

A fila real só entra atrás do Cloudflare Access (VTX-096), gerada a
partir das fontes que já são o registro oficial: decisões A2 em
`backlog/decisoes.yaml` do `vtx-core` (pedido, resposta, resultado e
evidência) e PRs abertos aguardando revisão. Trocar a fixture pela
fonte real exige manter este contrato ou versioná-lo no mesmo PR;
campo novo sem atualizar contrato, validação e testes não entra.

## Esquema

### `fila[]` — aguardando decisão

| Campo | Conteúdo |
|---|---|
| `id` | único na fonte inteira (fila + registro) |
| `tipo` | `pr` (revisão/aprovação de PR) ou `decisao_a2` (decisão do gestor) |
| `titulo`, `projeto`, `tarefa` | o que é, onde, tarefa do backlog |
| `solicitante_papel` | papel de quem pediu (nunca dado pessoal) |
| `criado_em` | ISO 8601 com fuso |
| `prioridade` | `alta`, `media` ou `baixa` |
| `estado` | sempre `aguardando` (item decidido sai da fila e entra no registro) |
| `contexto` | o que é, por que agora, custo e reversibilidade |
| `opcoes[]` | ao menos duas opções reais |
| `recomendacao` | recomendação de quem pediu, com o motivo |
| `github_url` | link de PR/issue onde decidir (regra acima) |

Ordenação da fila: prioridade (`alta` primeiro), depois o pedido
mais antigo primeiro. Filtros: tipo, projeto e busca textual.

### `decisoes[]` — registro

| Campo | Conteúdo |
|---|---|
| `id` | único na fonte inteira |
| `titulo`, `projeto`, `tarefa` | o que foi decidido |
| `decisor_papel` | papel de quem decidiu |
| `decidido_em` | ISO 8601 com fuso |
| `resultado` | `aprovada`, `recusada` ou `adiada` |
| `contexto` | contexto apresentado na época |
| `opcao_escolhida` | a opção que vale |
| `justificativa` | por que essa opção |
| `github_url` | link da evidência (regra acima) |

Ordenação do registro: decisão mais recente primeiro.

## Limites nomeados

- Publicação protegida e teste negativo sem login são da VTX-096
  (parcial nomeada: cartão da escrita na Cloudflare aguardando
  Samuel); esta tela não publica nada.
- Alimentação com dado real (gerador a partir de `decisoes.yaml` e
  PRs) só atrás do Access; nesta etapa, só a fixture sintética.
- A tela não substitui o registro oficial: `decisoes.yaml` e o
  GitHub continuam sendo a fonte da verdade.
