# VTX-091 — endurecimento fail-closed da fonte de atividade

Data: 2026-12-17
Base: `main` `bcc4db8dda5e8ae053a09ab943808a403bb84d89`
Estado reivindicado: **parcial nomeada** (não concluída).

## Reverificação e restante executável

Backlog mestre do `vtx-core` na `main` `7ac44e9a`: VTX-091
`em andamento`, entregável `vtx-acompanhamento/web/`, depende de
VTX-096 (já `concluído` com evidência); diário de 2026-12-17 com uma
entrada `em andamento`; ROADMAP lista a tarefa. A tela sintética
(PR #11) e a fonte operacional (PR #17) já estão mescladas. O
restante de fechamento depende de Samuel: autorizar alimentar/servir
o JSON privado com atividade e handoffs reais atrás do Access, com o
desenho aprovado da concepção da plataforma (etapa 2 aguarda as
respostas dele) e a semana de uso real da VTX-094. Nenhuma UI nova foi
implementada a partir da triagem.

Sondagem adversarial somente com dado sintético sobre o código
mesclado reproduziu fail-open na fonte operacional:

- o campo `projeto` do evento saía sem validação: segredo, e-mail e
  atribuição de senha passavam para o JSON privado;
- padrões de segredo estreitos: chave de nuvem temporária, chave de
  API, JWT, `Basic`, atribuição de senha/token, chave privada
  cifrada e token partido por zero-width passavam;
- CPF/CNPJ sem formatação e e-mail/CPF partidos por zero-width não
  eram redigidos;
- data fora da forma canônica (`20261214`, data de semana ISO) era
  aceita, contra o contrato `AAAA-MM-DD`;
- chave JSON duplicada no arquivo de handoffs era aceita com a
  última vencendo: `estado: bloqueado` podia ser escondido por um
  segundo `estado: pronto`.

## Correção (mesmo módulo)

Em `gerador/atividade.py`, sem mudar o esquema de saída:

- `projeto` do evento validado como os demais textos (segredo
  bloqueia, dado pessoal redige);
- texto normalizado (NFKC, sem caracteres invisíveis) antes das
  conferências e na saída;
- padrões de segredo ampliados (nuvem temporária, chave de API, JWT,
  `Basic`/`Token`, atribuição de senha/token inclusive camelCase,
  URL com senha, chave privada em qualquer grafia), sem disparar em
  `token_count`/`secret_scanning`;
- CPF/CNPJ sem formatação redigidos quando o dígito verificador é
  válido (número longo comum, como id de execução, não é documento);
- data só canônica `AAAA-MM-DD`;
- arquivo de handoffs em JSON estrito: chave duplicada em qualquer
  nível e constante não JSON recusam a fonte; tamanho conferido antes
  da leitura.

Contrato `docs/contrato-atividade-handoffs.md` atualizado na mesma
entrega, incluindo o limite nomeado já fechado da VTX-096.

## Verificação

- `tests/test_atividade.py`: 6 regressões novas sintéticas (valores
  montados em runtime, nenhum segredo ou documento real no arquivo);
  localmente 15 testes verdes e 1 pulado (integração que exige
  `scripts/backlog_lib.py` do `vtx-core`, fornecida no CI).
- Ruff não está instalado no ambiente do produtor e não foi
  executado localmente (declarado); o workflow do PR é a verificação
  autoritativa, incluindo a integração com a `backlog_lib` canônica.
- Nenhum dado real foi lido para a árvore, versionado ou publicado;
  a tela continua exibindo só a fixture sintética.

## Declaração de reuso

Reutilizados: o próprio módulo `gerador/atividade.py` e seu contrato
(VTX-091, PR #17), os padrões de segredo/dado pessoal do gerador
VTX-089 já espelhados nele, o exemplo sintético
`gerador/handoffs.synthetic.json` e o padrão de endurecimento
fail-closed com regressão sintética das entregas de 2026-12-17.
Skills: nenhuma instalada ou executada; nenhuma biblioteca, serviço
ou ferramenta externa nova.

## Registro de frequência de acesso

Registro declarado desta execução de produção (leituras pela API do
helper; não é telemetria automática): estado das frentes, conector e
skill de mudança oficial (1 conjunto); backlog mestre, diário de
2026-12-17, decisões e ROADMAP do `vtx-core` (1 cada); árvore,
`gerador/atividade.py`, testes, contrato e evidência anterior deste
repositório (1 conjunto). O registro formal no `vtx-core` vai na
reconciliação desta tarefa.

## Parcial nomeada

Fechamento da VTX-091 segue com dono Samuel: autorizar a alimentação
com atividade e handoffs reais atrás do Access (dado real/publicação),
após o desenho aprovado da concepção (etapa 2) e no portão da semana
de uso real da VTX-094; payloads de handoff reais seguem declarados e
validados por quem transfere. Só então a tela troca a fixture pela
fonte real e a tarefa fecha com reconciliação mestre/diário/ROADMAP
pelo gerador.

Sem A2 executada, custo, publicação, segredo, dado real/pessoal ou
mudança administrativa. Produtor não mescla nem revisa o próprio PR.

## Correção da revisão independente

Sondagem sintética do revisor reproduziu variantes do mesmo mecanismo
ainda passando na HEAD despachada: invisível fora da lista original
(word joiner, marca direcional, grapheme joiner, seletor de variação)
partindo token/e-mail, `Bearer`/`Basic`/`Token` só com letras, chave
privada em minúsculas, atribuição em outra grafia (`secretKey`,
`chave_api`, senha entre aspas com espaços), CPF agrupado com espaços,
e-mail na forma `[at]` e JSON aninhado fundo demais escapando como
`RecursionError`. Correção no mesmo módulo, sem ampliar escopo:
normalização remove todo caractere de formatação (categoria Cf),
grapheme joiner e seletores de variação (NFC recompõe acentos);
esquemas de autorização e chave privada sem exigir dígito/caixa;
atribuição cobre sufixos e valor entre aspas, sem disparar em
placeholder, `token_count` ou `secret_scanning`; documento agrupado
redige com dígito verificador válido e e-mail `[at]`/`arroba` redige;
JSON profundo demais recusa como fonte inválida. Regressão sintética
nova em `tests/test_atividade.py`; localmente 16 testes verdes e 1
pulado (integração com `backlog_lib`, verde no CI), ruff indisponível
local declarado. Parcial nomeada inalterada, dono Samuel.
