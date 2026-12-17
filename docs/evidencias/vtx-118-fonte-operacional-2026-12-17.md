# VTX-118 — fonte operacional de conexões por projeto

Data: 2026-12-17
Repositório: `SamAlencar/vtx-acompanhamento`
Estado reivindicado: **parcial nomeada** (não concluída). Produtor não
mescla nem revisa o próprio PR. Sem A2 executada, custo, publicação,
segredo, dado real/pessoal ou mudança administrativa.

## Aceite e estado anterior

Backlog mestre do `vtx-core`: VTX-118, interface web de ferramentas e
conexões por projeto com filtros por projeto, ferramenta, ambiente e
estado e link para o catálogo; depende de VTX-096, VTX-117 e VTX-112;
status `em andamento`. A aba com fixture exclusivamente sintética foi
mesclada no PR #14 (merge `ff643832`) e reconciliada no `vtx-core`
(PR #626). Faltava a fonte operacional: o mecanismo que transforma os
manifestos declarativos VTX-115 (`projects/<projeto>/conexoes.yaml`)
no documento consumido pela aba, sem expor `segredo_ref`.

## Entrega desta rodada

- `gerador/conexoes.py`: CLI somente leitura que lê manifestos
  VTX-115 explicitamente declarados (`--manifesto`, repetível) e um
  payload de catálogo F12 declarado (`--catalogo-json`), valida
  fail-closed espelhando o schema VTX-115 e o validador web (campos
  exatos, enums, ids únicos, chave YAML duplicada recusada, escopo
  `recurso:ação`, ferramenta fora do catálogo recusada, URL de ficha
  restrita a `knowledge/ferramentas/` do `vtx-core`) e gera o JSON
  privado `private-project-connections` fora da árvore Git com modo
  0600. O `segredo_ref` é validado no formato do contrato e
  descartado — não entra na saída nem como presença/ausência, e
  nenhuma referência é resolvida. Manifesto vazio aparece como projeto
  com zero conexões; sem manifesto declarado a CLI recusa inventar
  fonte.
- `web/conexoes-logica.js`: validador aceita também a fonte privada
  (id de projeto no padrão VTX-115, sem exigir `demo-*`), mantendo
  campos exatos e a recusa de `segredo_ref`/credenciais nos dois
  kinds; kind desconhecido é recusado.
- `web/conexoes.js`: tenta `data/conexoes.private.json` (só existe
  atrás do Access) e, em 404, usa a fixture sintética da prévia
  pública; fonte privada presente mas inválida é erro explícito, sem
  troca silenciosa. O aviso distingue conexões declaradas de
  demonstrativas.
- Contrato em `docs/contrato-conexoes-operacional.md` e exemplo
  sintético `gerador/conexoes-catalogo.synthetic.json`.

## Verificação

- `tests/test_conexoes_gerador.py`: 8 testes novos (consolidação com
  descarte de `segredo_ref`, manifesto vazio, campo extra/credencial,
  `segredo_ref` fora do formato sem eco, chave duplicada, enum
  inválido, ferramenta fora do catálogo, projeto duplicado, URL
  externa, CLI gravando 0600 fora do repositório) — 8/8 locais.
- `tests/conexoes.test.mjs`: 2 testes novos da fonte privada —
  8/8 locais; `node --check` dos dois arquivos web verde.
- Ensaio da CLI com manifesto sintético vazio e o catálogo de
  exemplo: JSON privado gerado fora da árvore (1 projeto, 0 conexões
  declaradas, modo 600). Nenhum manifesto real foi lido para
  versionar dado: os testes e o ensaio usam só dado sintético.
- Ruff não está instalado no ambiente do produtor e não foi
  executado localmente (declarado); a suíte completa deste
  repositório roda no CI do PR, cuja HEAD exata deve ser lida na
  revisão.

## Declaração de reuso

Reuso: contrato e vocabulário VTX-115, fixture e validador estrito da
aba (PR #14), `gravar_privado` e padrões de segredo de
`gerador/gerar.py`, padrão de fonte declarada da VTX-091
(`gerador/atividade.py`), Node built-in test runner, unittest e o
workflow CI existentes. Nenhuma dependência, biblioteca, skill ou
ferramenta externa nova; `gerador/gerar.py` não foi alterado (área da
VTX-097 preservada).

## Limites e pendências nomeadas

VTX-118 segue parcial nomeada: publicação protegida, Access e teste
negativo sem login são da VTX-096 (dono Samuel); só atrás do Access a
fonte privada deve ser alimentada com os manifestos reais e servida
como `web/data/conexoes.private.json`. Até lá a prévia pública mostra
somente a fixture sintética. O estado exibido é declarativo, não
medição de saúde; nenhuma conexão é ativada, testada ou consultada.
