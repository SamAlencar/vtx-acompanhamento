# VTX-117 — endurecimento fail-closed do painel Markdown (2026-12-17)

Tarefa já `concluído` no mestre do `vtx-core` (evidência de fechamento
de 2026-12-16, PRs #4/#5/#7 deste repositório). Esta rodada não reabre
nem conclui de novo: fecha fail-open reproduzido só com sintético no
caminho do relatório `conexoes.md`, distinto da fonte web endurecida
na VTX-118 (`gerador/conexoes.py`).

## Fail-open reproduzido (antes)

`gerador/painel.py` conferia só que os campos do manifesto eram texto:

- `id` com padrão de token, `ferramenta_id` com e-mail e `status` com
  quebra de linha + Markdown eram emitidos no relatório privado,
  contra a afirmação do próprio relatório de que segredos são sempre
  omitidos;
- enum fora do contrato VTX-115 (`tipo`/`ambiente`/`status` livres,
  inclusive `saudavel`), id duplicado, `projeto_id` divergente do
  diretório, campo extra `token`, `segredo_ref` fora do formato,
  60 conexões (teto do schema é 50), id vazio, chave YAML duplicada
  escondendo a lista de conexões e `schema_version: true`/`1.0`
  eram aceitos;
- no metadado temporal: `schema_version: true`, `source` com
  credencial/URL/e-mail, ids livres, timestamp não canônico (espaço
  ou formato básico) e check de conexão não declarada com
  `resultado: falha` ignorado em silêncio (nenhum alerta).

## Correção (reuso declarado)

- `read_manifests` reusa `carregar_manifesto` de
  `gerador/conexoes.py` (VTX-118, já mesclado): campos exatos, enums
  e ids do schema VTX-115, teto de 50, chave YAML duplicada recusada,
  leitura limitada a 1 MiB, `segredo_ref` validado no formato e
  descartado, escopos validados. Erro vira `ErroPainel` nomeado, sem
  ecoar o valor recusado. `projeto_id` precisa ser o do diretório
  declarado (`vtx-core`/`plataforma-projetos`).
- `gerador/temporal.py`: `schema_version` inteiro exato e chaves
  exatas do documento, teto de 100 checks, ids no formato VTX-115,
  `source` só identificador curto (`^[a-z0-9][a-z0-9._-]{0,79}$`),
  timestamp canônico com fuso (`AAAA-MM-DDTHH:MM:SS[.ffffff]Z|±HH:MM`)
  e `resultado` textual `ok`/`falha`.
- Check temporal de conexão não declarada recusa a fonte inteira:
  `falha` declarada não some por id errado.
- CLI lê JSON estrito (chave duplicada e constante não JSON
  recusadas, erro nomeado saída 2), reusando o padrão de
  `gerador/conexoes.py`; documento VTX-089 com `schema_version`
  não inteiro também é recusado.

## Evidência

- Regressões sintéticas novas: `tests/test_temporal_panel.py`
  (campo sensível/Markdown sem eco, enum/duplicado/divergente/extra/
  teto, chave YAML duplicada e schema não inteiro, check órfão com
  `falha`) e `tests/test_temporal.py` (schema/campo extra, ids/
  `source`/timestamp não canônicos, teto de checks).
- Local: `python3 -m unittest tests.test_painel tests.test_temporal
  tests.test_temporal_panel` — 29/29 verdes. Ruff indisponível
  localmente (declarado); suíte completa e lint ficam no CI do PR.
- Manifestos reais seguem vazios (`conexoes: []` nos dois), nenhum
  dado real, segredo, custo, publicação ou mudança administrativa;
  relatório continua privado fora da árvore Git, modo 0600, e
  status/timestamp seguem declarativos, sem prova de saúde.
- Limite inalterado, fora do aceite: fonte de observação real ou
  credencial exigiria A2 próprio de Samuel.
