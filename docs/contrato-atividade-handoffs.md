# Contrato — atividade dos agentes e handoffs (VTX-091)

A linha do tempo da interface interna (`web/`) demonstra o formato com a
fixture sintética `data/preview.synthetic.json`. Este contrato define a
**fonte operacional** que alimenta a mesma tela com dado real atrás do
Cloudflare Access (VTX-096): a seção `atividade` do JSON privado gerado
por `gerador/gerar.py` (implementação em `gerador/atividade.py`).

## Regra central: derivar do registro oficial, nunca inventar

- **Eventos** são derivados dos diários do backlog do `vtx-core`
  (`backlog/AAAA-MM-DD.yaml`, consolidados pela `backlog_lib` canônica).
  Cada registro de tarefa num diário vira um evento
  `status_registrado`. A data é a do diário — granularidade de dia, sem
  hora inventada — e só entram campos da allowlist abaixo; as notas
  livres do diário **não** entram.
- **Handoffs** não são inferidos do diário nem de PR: entram apenas
  payloads declarados no contrato
  `knowledge/processos/handoff.schema.json` do `vtx-core`
  (`schema_version: 1`), embrulhados num registro com `id`, `data` e
  `projeto`, fornecidos ao gerador com `--handoffs-json <arquivo-local>`.
  Sem arquivo fornecido, `cobertura.handoffs_estado` é
  `nao_fornecidos` — ausência de fonte nunca é apresentada como
  "zero handoffs".
- A plataforma é somente leitura: não executa, confirma nem aprova
  handoff; handoff não equivale a aprovação ou merge.

## Esquema da seção `atividade` (contract_version 1)

| Campo | Conteúdo |
|---|---|
| `contract_version` | `1` |
| `fonte_eventos` | `vtx-core/backlog (diários)` |
| `fonte_handoffs` | `payloads_declarados` ou `nao_fornecida` |
| `eventos[]` | ver abaixo, mais recentes primeiro |
| `handoffs[]` | ver abaixo, mais recentes primeiro |
| `cobertura` | contagens e observação de honestidade da fonte |

### `eventos[]`

`id` (`diario-<data>-<tarefa>`, com sufixo `-2`, `-3`… quando a mesma
tarefa aparece mais de uma vez no mesmo diário), `data` (ISO
`AAAA-MM-DD`), `tipo: status_registrado`, `projeto`, `tarefa`,
`titulo` (do diário ou, na ausência, do backlog mestre), `status`
(enum do backlog; `null` quando o diário traz valor fora do enum,
contado em `cobertura.registros_sem_status_valido`), `responsavel` e
`area` (papel/área declarados ou `null`) e `fonte`
(`backlog/<data>.yaml`).

### `handoffs[]`

Registro de entrada: exatamente `{id, data, projeto, payload}`, com
`id` slug único, `data` ISO e `payload` conforme o schema de handoff
do `vtx-core` (campos estritos; `estado` em `pronto`, `em andamento`,
`bloqueado`, `concluído`; ao menos uma evidência tipada; `decisoes`
com `A1` e `A2`; `correlacao` opcional). A saída é a allowlist:
`id`, `data`, `projeto`, `fonte: payload_handoff_declarado`, `origem`,
`destino`, `dono`, `tarefa`, `artefato`, `criterio_saida`, `estado`,
`evidencias[]`, `pendencias[]`, `duvidas[]`, `decisoes{A1,A2}`,
`proximo_passo` e `correlacao` quando declarada.

Arquivo de entrada (`--handoffs-json`): objeto
`{"contract_version": 1, "handoffs": [<registros>]}` em caminho local,
fora da árvore versionada quando contiver dado real. Exemplo
exclusivamente sintético: `gerador/handoffs.synthetic.json`.

## Validação fail-closed

Campo desconhecido, enum fora do contrato, data inválida, id duplicado
ou padrão conhecido de segredo recusam a fonte inteira — nada é
exportado pela metade. O texto é normalizado (NFKC, sem caracteres
invisíveis) antes das conferências, para padrão partido por qualquer
caractere invisível não escapar; segredo cobre também chave de nuvem
temporária, chave de
API, JWT, `Basic`/`Token`, atribuição de senha/token e chave privada
em qualquer grafia, sem disparar em contagem ou nome de recurso
(`token_count`, `secret_scanning`). O campo `projeto` do evento passa
pela mesma validação dos demais textos. Data só na forma canônica
`AAAA-MM-DD`. O arquivo de handoffs é JSON estrito: chave duplicada
(um `estado` escondendo outro) e constante não JSON recusam a fonte.
Dado pessoal conhecido (e-mail, inclusive na forma `[at]`/`arroba`, e
CPF/CNPJ sem formatação ou agrupado com dígito verificador válido) em
texto livre é redigido,
como nas notas do backlog. O JSON privado continua fora da árvore Git
e com permissão restrita (`gerador/README.md`).

## Limites nomeados

- Publicação protegida, Access e teste negativo sem login fecharam
  com evidência na VTX-096; esta fonte não publica nada e a tela
  continua exibindo só a fixture sintética.
- Alimentação com dado real (gerar o JSON privado a partir dos
  diários e dos payloads declarados e servi-lo atrás do Access)
  aguarda autorização de Samuel, o desenho aprovado da concepção da
  plataforma (etapa 2) e a semana de uso real da VTX-094; nenhum dado
  real foi versionado nesta etapa.
- Quem transfere trabalho continua obrigado a validar o payload com
  `scripts/validar_handoff.py` do `vtx-core` antes de transferir;
  este contrato só consome o registro, não substitui essa validação
  nem o diário como fonte da verdade.
