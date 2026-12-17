# VTX-097 — catálogo sintético de projetos e múltiplos repositórios

Data: 2026-12-17  
Repositório: `SamAlencar/vtx-acompanhamento`  
Base de implementação: `8d9e586d6a6d089e08b0c4c39a961c31a98b9b9b`

## Aceite e limite de sequência

O backlog mestre vigente descreve VTX-097 como inclusão de projetos de cliente e outros repositórios, entregável em `gerador/`, e declara dependência explícita de VTX-094. A VTX-094 continua `a fazer` e o plano F11 estabelece que projetos de cliente só entram após a decisão de continuar/pivotar de Samuel. Esta entrega implementa e testa o mecanismo com snapshots e nomes inteiramente sintéticos; não ativa projetos ou repositórios reais. VTX-097 permanece parcial até o portão VTX-094 ser satisfeito. Responsável pelo portão: Samuel.

## Implementação executável

- Manifesto YAML explícito com código, apelido, tipo (interno/cliente) e lista de repositórios.
- Agregação por repositório local usando a biblioteca canônica `scripts/backlog_lib.py`; status e diários não são reimplementados.
- O manifesto só referencia snapshots já presentes no disco. O gerador não clona, faz fetch, descobre repositórios, chama GitHub/API, resolve segredo ou escreve nas fontes.
- IDs de projeto, apelidos, owner/name, caminhos, duplicidade e quantidade de itens são validados.
- Caminhos absolutos, traversal, separadores Windows, symlink que escape da raiz e repositórios/paths duplicados são recusados.
- A saída acrescenta `projetos[]` ao JSON privado v1 e mantém `projeto` legado para compatibilidade.
- Cada repositório recebe allowlist de campos, sanitização de dados pessoais conhecidos e bloqueio de padrões de segredo.
- Fixture `gerador/projetos.synthetic.yaml` contém apenas identificadores fictícios `demo-org/*`; os testes criam snapshots temporários também fictícios.

## Testes adicionados

`tests/test_gerador_projetos.py` cobre agregação multi-projeto/multi-repositório, alias e código, allowlist/sanitização, URL inválida, repositório duplicado, traversal, caminho Windows, symlink externo, raiz ausente e backlog ausente. A suíte completa e o teste de geração privado continuam no workflow existente; a execução do CI deste PR é a evidência final.

## Frequência de acesso e reuso

Registro desta sessão de produção (leituras pelo conector GitHub; contagem de consultas de conteúdo, não telemetria automática):

| Fonte consultada | Leituras | Uso |
|---|---:|---|
| `vtx-core/backlog/projeto.yaml` | 2 | aceite VTX-097 e dependência VTX-094 |
| `vtx-core/backlog/2026-12-16.yaml` | 1 | estado efetivo e reconciliação |
| `vtx-core/AGENTS.md` | 1 | partida e governança |
| `vtx-core/agents/dev-backend.md` | 1 | papel produtor |
| `vtx-core/knowledge/processos/cartao-de-partida.md` | 1 | fluxo, DoD e não auto-merge |
| `vtx-core/knowledge/processos/fluxo-entre-agentes.md` | 1 | separação produtor/revisor e frequência |
| `vtx-core/knowledge/processos/governanca-e-aprovacoes.md` | 1 | A0–A3 e portão de Samuel |
| `vtx-core/knowledge/projetos-internos/plataforma-acompanhamento.md` | 1 | fontes, arquitetura e sequência F11 |
| `vtx-core/scripts/backlog_lib.py` | 1 | contrato canônico de consolidação |
| `vtx-acompanhamento/gerador/gerar.py` | 2 | implementação e integração CLI |
| `vtx-acompanhamento/gerador/README.md` | 2 | instruções e limites |
| `vtx-acompanhamento/tests/test_gerador.py` | 1 | convenção de testes |
| `vtx-acompanhamento/docs/prd-mvp.md` | 1 | limite de cliente e portões |
| `vtx-acompanhamento/.github/workflows/docs.yml` | 1 | CI/testes |
| `vtx-acompanhamento/requirements.txt` | 1 | dependências existentes |

**Reuso:** biblioteca canônica `backlog_lib.carregar()`, sanitização e allowlist de `gerador/gerar.py`, esquema de saída privada v1, PyYAML já fixado em `requirements.txt`, testes `unittest` existentes e workflow `.github/workflows/docs.yml`. Skills e bibliotecas novas: nenhuma. Nenhuma ferramenta externa, clone, token, serviço ou dependência nova foi usada.

## Reconciliação do backlog

- VTX-097 não é marcada como concluída nem como operacionalmente liberada.
- Status mestre permanece `a fazer`, pois VTX-094 continua `a fazer` e o portão de Samuel não foi exercido. A entrega técnica sintética está nesta branch/PR; não altera a dependência declarada.
- Não houve alteração manual de ROADMAP. Como o status/dependência no mestre não muda, não há regeneração nem diff de ROADMAP nesta entrega.
- Nenhuma A2, decisão, publicação, dado real/pessoal de cliente, segredo, custo ou alteração administrativa foi executada.

## Parcial nomeada

**VTX-094 — uso real por uma semana e decisão continuar/pivotar.** Dono: Samuel. Até a decisão, a inclusão operacional de projetos de clientes e repositórios reais permanece desativada; a validação desta entrega limita-se aos dados sintéticos e aos snapshots temporários de teste.
