# VTX-097 — endurecimento fail-closed do catálogo de projetos

Data: 2026-12-17
Repositório: `SamAlencar/vtx-acompanhamento`
Base de implementação: `bcc4db8dda5e8ae053a09ab943808a403bb84d89`

## Reverificação e limite de sequência

Na `main` atual do `vtx-core` (`7ac44e9a16153824e2693a81dba8fce3430ef2a5`),
a VTX-097 está `em andamento`, entregável `vtx-acompanhamento/gerador/`,
depende da VTX-094 e o diário de 2026-12-17 tem uma entrada
`em andamento`: o mecanismo sintético foi mesclado no PR #13 deste
repositório e a inclusão operacional de clientes segue bloqueada pela
VTX-094 (semana de uso real e decisão continuar/pivotar, dono Samuel),
além da concepção da plataforma de acompanhamento ainda em aberto.
Esta entrega não ativa projeto nem repositório real; só endurece o
mecanismo já mesclado com dados sintéticos. VTX-097 segue parcial
nomeada, não concluída.

## Fail-open reproduzido só com sintético

Sondagem adversarial sobre `gerador/gerar.py` mesclado reproduziu, entre
outros:

- apelido com quebra de linha, zero-width ou bidi aceito (duplicidade
  visual e injeção de linha falsa), apelido com telefone, documento sem
  formatação ou URL aceito, e duplicidade por espaços internos ou
  normalização Unicode (NFC × NFD) não detectada;
- `owner/name` fora das regras do GitHub aceito (sufixo `.git`, `..`,
  ponto final, hífen duplo no owner, owner/nome acima do limite);
- caminho não canônico (`./`, `//`, `~`) aceito e duplicidade de pasta
  só por caixa não detectada (mesma pasta em sistema de arquivos que
  ignora caixa);
- snapshot sem `backlog/projeto.yaml` exportado como repositório vazio,
  fase não-objeto filtrada em silêncio, tarefa sem `id`/`titulo` ou
  não-objeto derrubando o gerador com erro cru, `id` de tarefa/fase
  duplicado aceito, status desconhecido do mestre coagido para
  `a fazer` e hardlink de `projeto.yaml` para fora do snapshot aceito
  (contenção que o symlink já respeitava);
- campo allowlist sem tipo conferido: título/notas como mapa (com
  e-mail ou segredo na chave, nunca validada), prioridade `NaN`/booleana,
  dependências não textuais e título como data YAML exportados ou
  quebrando a escrita do JSON; segredo em forma de JWT ou atribuição
  (`password: ...`) nas notas não bloqueava.

## Correção no mesmo módulo

- Apelido: rótulo curto canônico, sem caractere invisível/de controle,
  contato, URL, documento ou telefone; duplicidade normalizada (NFC,
  espaços colapsados, sem caixa).
- `owner/name` nas regras do GitHub e caminho local canônico, com
  duplicidade de pasta também sem caixa/normalização.
- Snapshot validado antes da consolidação canônica: mestre obrigatório,
  fase/tarefa bem formadas e sem duplicidade, status do mestre válido,
  diário bem formado, arquivo regular sem hardlink e com teto de
  tamanho; manifesto idem (arquivo regular com teto).
- Sanitização com tipo por campo allowlist, chave de mapa
  validada/redigida como valor sem ecoar a chave no erro, valor não
  exportável como JSON recusado na validação e padrões de segredo
  ampliados (JWT, `sk-`, Slack, atribuição de senha/segredo, chave
  privada em qualquer grafia). Nome de fase com dado pessoal conhecido
  passa a ser redigido como nas tarefas, em vez de bloquear a geração.
- Regra espelhada em `gerador/README.md`.

## Testes e evidência

- Oito regressões novas em `tests/test_gerador_projetos.py` cobrindo os
  casos acima, só com fixture sintética; segredos de teste são montados
  em tempo de execução.
- Localmente: `tests.test_gerador_projetos` + `tests.test_gerador`
  26/26 verdes com a biblioteca canônica do `vtx-core`; `py_compile`
  limpo. Ruff indisponível neste ambiente e suíte completa não rodada
  localmente (declarado); o CI do PR roda a suíte integral e gera o JSON
  privado a partir do backlog real do `vtx-core`.
- Conferência local somente-leitura: o backlog real atual do `vtx-core`
  (307 tarefas, 15 fases, diário de 2026-12-17) passa na sanitização
  estrita e no catálogo com manifesto sintético apontando para cópia
  local dele, gerando JSON privado válido com modo `0600`. Nenhum dado
  real foi versionado.

## Frequência de acesso e reuso

Registro desta sessão de produção (leituras pela API do helper;
contagem de consultas de conteúdo, não telemetria automática):

| Fonte consultada | Leituras | Uso |
|---|---:|---|
| `vtx-core/backlog/projeto.yaml` | 1 | status, aceite e dependência VTX-097/VTX-094 |
| `vtx-core/backlog/2026-12-17.yaml` | 1 | entrada única `em andamento` e parcial nomeada |
| `vtx-core/backlog/decisoes.yaml` | 1 | nenhuma decisão nova liberando cliente real |
| `vtx-core/knowledge/ROADMAP.md` | 1 | tarefa listada, sem diff esperado |
| `vtx-core/scripts/backlog_lib.py` | 1 | contrato canônico e coerção de status |
| `vtx-acompanhamento/gerador/gerar.py` | 1 | módulo corrigido |
| `vtx-acompanhamento/gerador/README.md` | 1 | regra espelhada |
| `vtx-acompanhamento/tests/test_gerador_projetos.py` | 1 | regressões |
| `vtx-acompanhamento/tests/test_gerador.py` | 1 | contrato VTX-089 preservado |
| `vtx-acompanhamento/docs/evidencias/vtx-097-catalogo-projetos-2026-12-17.md` | 1 | entrega anterior e portão |
| `vtx-acompanhamento/.github/workflows/docs.yml` | 1 | CI e geração a partir do backlog real |

**Reuso:** biblioteca canônica `backlog_lib.carregar()`/`ler_yaml()`,
allowlist e sanitização existentes de `gerador/gerar.py`, esquema de
saída privada v1, fixture sintética `demo-org/*`, testes `unittest`
existentes e workflow `.github/workflows/docs.yml`. Skills, bibliotecas,
dependências, ferramentas externas e serviços novos: nenhum. Sem clone,
token, rede ou escrita nas fontes durante a geração.

## Correção do revisor independente

Sondagem adversarial sintética do revisor reproduziu variantes do mesmo
mecanismo ainda passando: `Basic`/`Authorization: Token`, `ASIA`/`AIza`,
chave privada em minúsculas, atribuição em outra grafia (`secretKey`,
`chave_api`, senha entre aspas com espaços), padrão partido por
invisível fora da lista original (word joiner, grapheme joiner, seletor
de variação no apelido), CPF/CNPJ sem formatação ou agrupado com
espaços e e-mail `[at]`/`arroba` sem redação, e estrutura falsy
malformada (`fases: 0`) filtrada como vazia. Fechado no mesmo
`gerador/gerar.py`, espelhando os padrões e a normalização já mesclados
em `gerador/atividade.py` (VTX-091): detecção sobre texto NFKC sem
invisíveis, redação de documento agrupado só com dígito verificador
válido, sem sobrebloqueio de `token_count`/`secret_scanning`.
Regressão sintética nova em `tests/test_gerador_projetos.py`; segredos
de teste montados em tempo de execução.

## Parcial nomeada

**VTX-094 — uso real por uma semana e decisão continuar/pivotar.**
Dono: Samuel. Até a decisão (e o desenho aprovado da concepção da
plataforma), a inclusão operacional de projetos de clientes e
repositórios reais permanece desativada; a validação desta entrega
limita-se a dados sintéticos. Sem A2 executada, custo, publicação,
segredo, dado real ou pessoal de cliente, ou mudança administrativa.
