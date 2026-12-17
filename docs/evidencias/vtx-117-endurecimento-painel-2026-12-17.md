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

## Correção do revisor independente (2026-12-17)

Sondagem adversarial do revisor, só com sintético, reproduziu variantes
do mesmo mecanismo ainda abertas na HEAD do produtor e fechadas sem
ampliar o escopo:

- id/ferramenta/escopo com padrão de token que o formato de id aceita
  (`sk-…`, `sk-proj-…`, `xoxb-…`) era emitido no relatório: os padrões
  de segredo/dado pessoal de `gerador/conexoes.py` (mais `xox[baprs]-`
  e `glpat-`) agora também conferem `projeto_id`, id, ferramenta e
  escopos, sem ecoar o valor;
- âncora/alias YAML aninhado expandia exponencialmente na leitura do
  manifesto (arquivo pequeno, tempo/memória sem teto) antes da
  validação: nó composto repetido é recusado com erro nomeado;
  manifesto VTX-115 não precisa de âncora nem de chave de mescla;
- `source` temporal aceitava padrão de credencial (`ghp_…`) e de
  documento formatado, contra o contrato de identificador curto:
  padrões sensíveis recusam `source` e ids temporais;
- timestamp com `-00:00` (fuso desconhecido, não UTC) ou deslocamento
  implausível (`+15:00`, `+23:59`) deslocava o instante avaliado:
  recusado; deslocamento real extremo (`+14:00`) segue aceito;
- CLI lia o JSON de entrada inteiro sem teto: leitura limitada a
  16 MiB com erro nomeado, no mesmo padrão do manifesto.

Regressões sintéticas do revisor em `tests/test_temporal.py` e
`tests/test_temporal_panel.py`; local após a correção:
`python3 -m unittest tests.test_painel tests.test_temporal
tests.test_temporal_panel` — 33/33 verdes. Ruff indisponível local
(declarado); suíte completa e lint no CI da HEAD final exata.
