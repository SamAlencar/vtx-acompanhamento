# Contrato consumido — métricas de uso de recursos (versão 1)

Determinação de Samuel em 2026-12-16 22:05: o controle de frequência de
acesso dos agentes aos arquivos (skills, knowledge, scripts, templates,
prompts e código) fica disponível na plataforma de acompanhamento,
fragmentável por projeto e por agente/papel, exibindo frequência,
utilidade (reaproveitado/útil ou não), sucesso do fluxo (tarefa
fechada/parcial/falha, CI, retrabalho de revisão) e lacunas — para
identificar lacunas, arquivos desnecessários, consistência do fluxo,
melhorias de prompt, reaproveitamento, eficiência e coordenação.

## Estado e ligação com as tarefas

- Esta tela consome, nesta etapa, **somente a fixture sintética**
  `data/uso-recursos.synthetic.json`. Nenhum dado real, nenhuma
  publicação nova, nenhum custo, nenhuma credencial.
- O registro obrigatório de frequência é produzido em paralelo no
  `SamAlencar/vtx-core`, ligado à **VTX-076** (coleta até 2027-01-13;
  instrumento do PR #335 e fluxo entre agentes do PR #603) e à frente
  F11. **VTX-076 segue parcial** até o fim da coleta e nenhuma tarefa
  fecha sem aceite integral.
- A interface interna é a da **VTX-096**, que **segue parcial**
  aguardando a publicação protegida por Cloudflare Access. Dado real
  de uso só atrás do Access; esta entrega não publica nada, não cria
  projeto Cloudflare e não toca o Access.
- O registro no `vtx-core` ligando VTX-076/F11 a esta tela será feito
  no pacote do registro ou em PR de reconciliação posterior.

## Alinhamento com o registro do `vtx-core` (achado)

O produtor do registro publicou o **PR #605** no `vtx-core`
(`vtx-076-frequencia-acesso`, HEAD `d1eb991` ao alinhar) com o esquema
`registro/frequencia-acesso/esquema.json`, a fixture
`registro/frequencia-acesso/fixture-sintetica.exemplo.json` e o
agregador em `scripts/arsenal/medir_uso.py`. Esta tela foi **alinhada
campo a campo a esse esquema**: cada item de `registros[]` da fixture
sintética tem exatamente a forma de um registro do JSONL
(`registro/frequencia-acesso/AAAA-MM.jsonl`), com os mesmos enums.

Pendência nomeada restante: o PR #605 ainda aguardava revisão/merge ao
produzir esta tela; se a revisão mudar o esquema, conferir de novo e
ajustar fixture/validador (subindo `contract_version` se a forma
mudar). Reconferido na revisão independente desta tela em
2026-12-16: o PR #605 seguia aberto (HEAD `30029ca`) e o
`esquema.json` estava idêntico ao alinhado (só um teste mudou entre
`d1eb991` e `30029ca`); o validador da tela espelha também os padrões
e limites do esquema (slug, tarefa, data real, caminho relativo,
arquivos não vazios sem duplicidade, `lacunas` opcional, campos
fechados). O invólucro da fixture (`meta` + `catalogo_arquivos`) é da
tela, não do registro: `meta` rotula o dado sintético e
`catalogo_arquivos` é o universo conhecido para listar os sem acesso
declarado — no dado real, esse universo vem do repositório (o
agregador do `vtx-core` já expõe o universo sem acesso registrado).
Não inventar dado real para preencher a tela antes disso.

## Forma do dado (versão 1)

Invólucro da tela:

```json
{
  "meta": {
    "kind": "synthetic-usage-metrics",
    "contract_version": 1,
    "generated_at": "ISO 8601 com fuso",
    "notice": "rótulo de dado sintético",
    "coverage": "declaração de cobertura/viés"
  },
  "catalogo_arquivos": [
    { "caminho": "skills/exemplo/SKILL.md", "tipo": "skill" }
  ],
  "registros": [ "um registro por execução/PR, forma abaixo" ]
}
```

Registro (idêntico ao `esquema.json` do `vtx-core`):

```json
{
  "versao": 1,
  "id": "2026-11-20-demo-101-produtor",
  "data": "2026-11-20",
  "tarefa": "DEMO-101",
  "projeto": "projeto-aurora",
  "papel": "produtor",
  "origem": "declarado",
  "pr": 101,
  "resultado": "mesclado",
  "fonte": null,
  "arquivos": [
    {
      "caminho": "knowledge/processos/fluxo-entre-agentes.md",
      "tipo": "knowledge",
      "uso": "reaproveitado",
      "utilidade": "util"
    }
  ],
  "lacunas": [
    {
      "tipo": "nao_encontrado",
      "procurado": "guia de acessibilidade para tabelas densas",
      "descricao": "Guia de acessibilidade para tabelas densas"
    }
  ],
  "sucesso_fluxo": {
    "desfecho_tarefa": "fechada",
    "ci": "verde",
    "retrabalho_revisao": 0
  }
}
```

Enums fechados (validados em `web/metricas-logica.js`, espelhando o
esquema):

- `tipo` de arquivo: `skill`, `knowledge`, `script`, `template`,
  `prompt`, `codigo`, `backlog`, `outro`.
- `uso`: `reaproveitado` (o conteúdo entrou no trabalho) ou
  `consultado` (só leu/conferiu).
- `utilidade`: `util`, `neutro` ou `nao_util`.
- `papel`: `produtor`, `revisor`, `orquestrador`, `qa`, `arquiteto`,
  `produto`, `devops-sre`, `dev-backend`, `dev-frontend-mobile`,
  `outro`.
- `origem`: `declarado` ou `retrospectivo` (este exige `fonte`).
- `resultado` da execução: `pr_aberto`, `aprovado`,
  `correcao_solicitada`, `mesclado`, `bloqueado`, `concluido_sem_pr`
  ou `em_andamento`.
- `lacunas[].tipo`: `nao_encontrado`, `desatualizado`, `incompleto`
  ou `conflitante`; a recorrência agrupa por `tipo` + `procurado`.
- `sucesso_fluxo.desfecho_tarefa`: `fechada`, `parcial`, `falha` ou
  `em_andamento`.
- `sucesso_fluxo.ci`: `verde`, `vermelho`, `nao_aplicavel` ou
  `desconhecido`.
- `sucesso_fluxo.retrabalho_revisao`: inteiro ≥ 0 ou `null`
  (não observável — fora do total e da média, nunca contado como
  zero; sem nenhum observado, a média exibida é "não observável").

`catalogo_arquivos` é o universo conhecido de arquivos da fonte; é ele
que permite listar os **sem acesso declarado** no recorte. Sem um
catálogo completo da base, ausência de acesso não prova arquivo morto
— só ausência de declaração.

## Cobertura e viés (declarado também na tela)

- O registro é **declarado pelo próprio agente** ao fim da tarefa;
  consulta não declarada não aparece. Frequência baixa pode ser
  subdeclaração, não ausência de uso.
- Sucesso do fluxo exibido ao lado de um arquivo é correlação
  declarada, não prova de causalidade.
- A coleta da VTX-076 vai até 2027-01-13; recortes curtos têm amostra
  pequena e não sustentam apagar arquivo nem reescrever prompt sozinhos.

## Como a tela consome

- `web/metricas-logica.js`: validação do contrato, filtros (projeto,
  papel, tipo, período relativo ao registro mais recente da fonte) e
  agregações puras — frequência por arquivo, utilidade, sucesso do
  fluxo, lacunas recorrentes, nunca acessados, recortes por projeto e
  por papel. Testado em `tests/metricas.test.mjs` (`node --test`).
- `web/metricas.js`: busca a fixture, monta os filtros e renderiza só
  com `createElement`/`textContent` (DOM seguro, sem HTML montado a
  partir de dado), com estados vazio e de erro.
- Filtrar por tipo restringe os arquivos contados e mantém só
  registros com ao menos um arquivo do tipo; o resultado do registro
  conta uma vez, sem duplicar sucesso.
