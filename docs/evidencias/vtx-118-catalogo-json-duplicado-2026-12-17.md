# VTX-118 — catálogo JSON sem chave duplicada (endurecimento)

Data: 2026-12-17
Repositório: `SamAlencar/vtx-acompanhamento`
Estado reivindicado: **parcial nomeada** (não concluída). Produtor não
mescla nem revisa o próprio PR. Sem A2 executada, custo, publicação,
segredo, dado real/pessoal ou mudança administrativa. Só dado
sintético.

## Aceite e estado anterior

Backlog mestre do `vtx-core`: VTX-118, interface web de ferramentas e
conexões por projeto, status `em andamento`, entregável
`vtx-acompanhamento/web/`. A aba (PR #14) e a fonte operacional
declarativa a partir dos manifestos VTX-115 (PR #18, merge
`3c2dcbb1`) já estão mescladas; o manifesto YAML já recusava chave
duplicada em qualquer nível. Restante nomeado inalterado: alimentar
com manifestos reais atrás do Access e publicação
protegida/teste negativo da VTX-096 (dono Samuel).

## Lacuna reproduzida (sintético)

`gerador/conexoes.py`, em `carregar_catalogo()`, usava `json.loads()`
sem rejeitar chaves duplicadas: o Python mantém só o último valor.
Reproduzido sobre a main `6089eb92` com catálogos sintéticos, todos
aceitos antes da correção:

- primeiro `catalog` com URL externa escondido atrás de um segundo
  `catalog` válido;
- `url` externa escondida atrás da `url` válida na mesma ferramenta;
- chave duplicada na forma escapada (`\u0063atalog`);
- `id` duplicado trocando a identidade da ferramenta.

No mesmo carregador: aninhamento JSON excessivo saía como
`RecursionError` (traceback, não erro nomeado) e nome com surrogate
não pareado (`\ud800`) era aceito e quebraria a escrita UTF-8 da
saída privada. `NaN`/`Infinity` só eram recusados por acidente do
tipo do campo.

## Correção

- `carregar_catalogo()` usa `object_pairs_hook` que recusa chave JSON
  duplicada em qualquer nível, já decodificada (forma escapada
  incluída), sem ecoar a chave nem o valor recusado;
  `parse_constant` recusa `NaN`/`Infinity`/`-Infinity`; e
  `RecursionError` vira o erro nomeado `catálogo JSON inválido`.
- `_texto()` recusa texto que não codifica em UTF-8 (surrogate não
  pareado) como erro nomeado.
- Contrato `docs/contrato-conexoes-operacional.md` registra a regra.

## Correção do revisor independente

Sondagem adversarial sintética do revisor sobre a HEAD do produtor
reproduziu escape da mesma classe no mesmo módulo: inteiro JSON com
mais de 4300 dígitos no catálogo escapava como `ValueError` (limite
de dígitos do Python), e no manifesto YAML inteiro gigante
(`ValueError`) e aninhamento excessivo (`RecursionError`) também
escapavam — traceback na CLI, contra o contrato. Correção:
`carregar_catalogo()` e `carregar_manifesto()` convertem
`ValueError`/`RecursionError` no erro nomeado (re-erguendo
`ErroConexoes` antes, para a recusa de chave duplicada não ser
mascarada), com regressões nos testes (incl. `-Infinity`) e contrato
atualizado. Sem ampliar escopo: mesma fonte, mesmo fail-closed.

## Verificação

- `tests/test_conexoes_gerador.py`: 2 testes novos (4 casos de chave
  duplicada sem eco do valor escondido; constante não-JSON,
  aninhamento excessivo e surrogate) — 10/10 locais.
- Revisor: suíte do gerador reexecutada localmente com as regressões
  da correção acima (11/11); sondagem sintética adicional (duplicada
  aninhada em campo extra, caixa diferente, BOM, surrogate em
  id/url/chave, par surrogate válido, alias de chave YAML duplicada)
  recusada ou aceita conforme o contrato, sem eco de valor.
- Ruff não está instalado no ambiente do produtor e não foi
  executado localmente (declarado); a suíte completa deste
  repositório roda no CI do PR, cuja HEAD exata deve ser lida na
  revisão.

## Declaração de reuso

Reuso: validação fail-closed e descarte de `segredo_ref` da fonte
operacional (PR #18), recusa de chave YAML duplicada do mesmo módulo
como padrão espelhado, `object_pairs_hook`/`parse_constant` da
biblioteca padrão `json`, unittest e o workflow CI existentes.
Nenhuma dependência, biblioteca, skill ou ferramenta externa nova.

## Limites e pendências nomeadas

VTX-118 segue parcial nomeada: alimentar a fonte com os manifestos
reais atrás do Access e a publicação protegida/teste negativo sem
login são da VTX-096 (dono Samuel); nenhum manifesto real foi lido
nem versionado nesta rodada. O estado exibido segue declarativo,
não medição de saúde.
