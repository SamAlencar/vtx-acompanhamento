# VTX-097 — diário, symlink interno e rótulos no catálogo de projetos

Data: 2026-12-17
Base `vtx-core`: `28a43225ac6dae6bea9fbd026c92d13c6a8cae82`
Base `vtx-acompanhamento`: `844741fd3037f6920668af26c0c4eb35c9364c23`

## Reverificação

Na `main` atual do `vtx-core`, a VTX-097 está `em andamento`,
entregável `vtx-acompanhamento/gerador/`, depende da VTX-094, o diário
de 2026-12-17 tem uma entrada `em andamento` e o ROADMAP lista a
tarefa. O mecanismo sintético de catálogo e o endurecimento anterior
já estão mesclados neste repositório (PRs #13 e #24). A inclusão
operacional de projetos de clientes e repositórios reais segue
bloqueada pela VTX-094 (semana de uso real e decisão
continuar/pivotar, dono Samuel); nenhuma decisão nova em
`backlog/decisoes.yaml` libera cliente ou repositório real. VTX-097
segue parcial nomeada, não concluída.

## Restante executável entregue

Sondagem adversarial só com sintético reproduziu fail-open no mesmo
gerador mesclado:

- diário do snapshot com status ausente, `null` ou inválido
  sobrescrevia o mestre e a biblioteca canônica coagia para
  `a fazer`, mascarando tarefa `concluído`; data declarada divergente
  do nome do arquivo mudava a precedência temporal; id duplicado no
  mesmo dia fazia o último vencer em silêncio;
- link simbólico interno no caminho declarado lia outro snapshot e
  atribuía as tarefas ao repositório errado; link em `backlog/` ou
  num diário duplicava o dia sem o caminho declarado mudar;
- apelido aceitava domínio nu (`cliente.exemplo.com`) e `www`
  espaçado, que são contato/URL, não rótulo por código;
- título/fase com quebra de linha ou invisível (bidi/zero-width)
  entrava no painel; id duplicado só por caixa (`APP-1`/`app-1`)
  colidia no painel e nos ids de evento; tarefa podia depender de si
  mesma.

Correção no mesmo `gerador/gerar.py`: diário declara a data do nome
do arquivo (data de calendário válida), status válido obrigatório em
cada entrada e sem id duplicado no dia sem distinguir caixa; link
simbólico em qualquer componente do caminho, em `backlog/` ou nos
YAML lidos é recusado mesmo apontando para dentro da raiz/snapshot;
apelido recusa domínio nu ou espaçado (inclusive com underscore e unicode); campo curto de
tarefa/fase recusa controle, quebra de linha e invisível (notas
livres seguem multilinha); duplicidade de id de tarefa/fase e de
dependência é conferida sem caixa e tarefa não depende de si mesma.
Regra espelhada em `gerador/README.md`.

## Testes

- Quatro regressões sintéticas novas em
  `tests/test_gerador_projetos.py` (diário, symlink interno, apelido,
  controle/duplicidade).
- Local: `test_gerador_projetos` + `test_gerador` 31/31 verdes com a
  biblioteca canônica; as 307 tarefas e 15 fases reais da `main`
  atual passam na sanitização estrita e o snapshot parcial real
  (mestre + diário de 2026-12-17) passa na validação nova, sem
  sobrebloqueio.
- Ruff indisponível local e suíte completa não rodada localmente
  (declarado); o CI do PR é a evidência integral na HEAD exata.

## Reuso

Biblioteca canônica `backlog_lib.carregar()`/`ler_yaml()`, allowlist
e sanitização existentes do gerador, fixture sintética `demo-org/*`,
testes `unittest` e workflow existentes. Skills, bibliotecas,
dependências e serviços novos: nenhum. A frequência de acesso do
produtor é registrada no PR de reconciliação do `vtx-core`.

## Parcial nomeada

**VTX-094 — uso real por uma semana e decisão continuar/pivotar.**
Dono: Samuel. Sem A2 executada, custo, publicação, segredo, dado
real ou pessoal de cliente, ou mudança administrativa; só sintético.
Produtor não revisa nem mescla o próprio PR.

## Correção do revisor independente

Variantes do mesmo mecanismo reproduzidas só com sintético na HEAD do
produtor e fechadas no mesmo contrato: `depende_de` com espaço ao
redor ou invisível escapava da auto-dependência e da duplicidade sem
caixa (o invisível ainda sumia na redação, exportando o duplicado) —
dependência agora é id sem espaço nem invisível, como os demais ids;
apelido com domínio espaçado sem `www` (`cliente . exemplo . com`),
com underscore (`cliente_exemplo.com`) ou unicode passava — a busca
roda sobre cópia com espaço ao redor do ponto fechado e rótulos
unicode, sem bloquear apelido legítimo nem versão (`Aurora 2.0`).
Regressões sintéticas nos mesmos testes; CI integral na HEAD final
exata é a evidência, com veredito do revisor citando essa HEAD.
