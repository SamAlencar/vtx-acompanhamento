# VTX-118 — endurecimento da fonte de conexões (gerador e aba)

Data: 2026-12-17
Repositório: `SamAlencar/vtx-acompanhamento`
Estado reivindicado: **parcial nomeada** (não concluída). Produtor não
mescla nem revisa o próprio PR. Sem A2 executada, custo, publicação,
segredo, dado real/pessoal ou mudança administrativa. Só dado
sintético.

## Aceite e estado anterior

Backlog mestre do `vtx-core`: VTX-118, interface web de ferramentas e
conexões por projeto, status `em andamento`, entregável
`vtx-acompanhamento/web/`, depende de VTX-096/VTX-117/VTX-112; diário
de 2026-12-17 com uma entrada `em andamento`; ROADMAP lista a tarefa.
Aba (PR #14), fonte operacional declarativa dos manifestos VTX-115
(PR #18, merge `3c2dcbb1`) e recusa de chave JSON duplicada no
catálogo (PR #22, merge `bcc4db8d`) já mescladas. Manifestos reais
seguem vazios no núcleo e nenhuma fonte privada está versionada.
Restante nomeado inalterado: alimentar com manifestos reais atrás do
Access e publicação protegida/teste negativo da VTX-096 (dono
Samuel), após a concepção etapa 2 da plataforma de acompanhamento.

## Lacunas reproduzidas (sintético, main `bcc4db8d`)

Sondagem adversarial sobre o código mesclado, tudo aceito ou
escapando antes da correção:

- Gerador: enum (`tipo`/`ambiente`/`status`) ou escopo em lista/mapa
  YAML escapava como `TypeError` (traceback na CLI), pois a consulta
  ao conjunto do enum e o `set(escopos)` exigem valor hashable.
- Gerador: escopo sem ação (`contents`), com 200 caracteres ou 5.000
  escopos numa conexão eram aceitos, contra o formato
  `recurso:ação` do contrato e o teto de 80 caracteres do schema
  VTX-115.
- Gerador: nome de ferramenta com credencial em formato usual
  (prefixos de chave de API, `Basic`, JWT, atribuição `senha:`),
  telefone, quebra de linha ou caractere bidi era aceito e iria para
  a saída privada exibida na aba.
- Gerador: `construir_conexoes` aceitava catálogo cru sem validação
  (URL externa, campo `api_key`, id duplicado) e `gerado_em` livre;
  a leitura de manifesto/catálogo carregava o arquivo inteiro antes
  de conferir o teto de tamanho.
- Aba (`web/conexoes-logica.js`): id de conexão/ferramenta/projeto
  sintético fora do padrão, nome com conteúdo sensível, carimbo
  livre, aviso de 100 mil caracteres, catálogo/conexões/escopos sem
  teto, escopo sem ação ou longo e fixture sintética declarando
  conexão `ativa` em `producao` eram aceitos.

## Correção

- `gerador/conexoes.py`: enum/escopo não textual vira o erro nomeado;
  escopo exige `recurso:ação`, até 100 por conexão e 80 caracteres;
  `_texto()` recusa controle/bidi/largura zero e os padrões
  sensíveis acima, sem ecoar o valor; `_validar_catalogo()` é reusado
  por `carregar_catalogo()` e `construir_conexoes()`; `gerado_em`
  precisa ser instante ISO com fuso; leitura limitada ao teto + 1
  byte e caminho não textual recusado como erro nomeado.
- `web/conexoes-logica.js`: mesmos tetos e padrões do gerador (200
  ferramentas, 50 projetos, 50 conexões por projeto, 100 escopos de
  até 80 caracteres em `recurso:ação`), ids no padrão do contrato,
  texto exibido sem controle nem conteúdo sensível, `generated_at`
  ISO com fuso e fixture sintética sem conexão `ativa` (a fonte
  privada continua podendo declarar `ativa`).
- Contrato `docs/contrato-conexoes-operacional.md` registra as
  regras; fixture sintética inalterada e válida nas duas portas.

## Verificação

- `tests/test_conexoes_gerador.py`: 4 testes novos (enum/escopo não
  textual sem traceback; escopo sem ação/longo/acima do teto; nome
  sensível ou com controle sem eco; catálogo cru e carimbo livre em
  `construir_conexoes`) — 15/15 locais.
- `tests/conexoes.test.mjs`: 3 testes novos (ids livres, texto
  sensível e carimbo; tetos e escopo; sintética sem `ativa` com a
  privada aceitando) — 11/11 locais, `node --check` na lógica.
- Ruff não está instalado no ambiente do produtor e não foi
  executado localmente (declarado); a suíte completa deste
  repositório roda no CI do PR, cuja HEAD exata deve ser lida na
  revisão.

## Declaração de reuso

Reuso: validação fail-closed, tetos e descarte de `segredo_ref` da
fonte operacional (PR #18), recusa de chave duplicada (PR #22),
schema VTX-115 do `vtx-core` (teto de 80 caracteres do escopo),
unittest, `node:test` e o workflow CI existentes. Nenhuma
dependência, biblioteca, skill ou ferramenta externa nova; nenhum
manifesto real lido ou versionado.

## Limites e pendências nomeadas

VTX-118 segue parcial nomeada: alimentar a fonte com os manifestos
reais atrás do Access e a publicação protegida/teste negativo sem
login são da VTX-096 (dono Samuel), após a concepção etapa 2; nenhum
manifesto real foi lido nem versionado nesta rodada. O estado
exibido segue declarativo, não medição de saúde.


## Correção da revisão independente

Sondagem adversarial adicional, somente sintética, encontrou caracteres de formatação Unicode fora da lista explícita (word joiner, grapheme joiner e seletor de variação) e grafias de credencial fragmentadas (`Authorization: Token`, chave privada em caixa baixa, `secretKey` e `chave_api`) que ainda podiam passar nos nomes. Correção no mesmo módulo: normalização NFKC antes das verificações, recusa de toda categoria Unicode `Cf`, grapheme joiner e seletores de variação, padrões adicionais de autorização/chave privada/atribuições no gerador e espelhamento na aba. Regressões sintéticas acrescentadas nas duas suítes. VTX-118 permanece parcial nomeada; manifestos reais atrás do Access e concepção etapa 2 continuam com dono Samuel.
