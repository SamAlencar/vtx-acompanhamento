# VTX-091 — atividade dos agentes e handoffs

Data: 2026-12-16  
Base: `beeaec43e268f7a05c33cca07bf4ea03c2f13434`  
Implementação: `1af7c3113effa49532ecf3fe192cc28d82332741`

## Entrega executável

- Seção de atividade na interface web, com linha do tempo ordenada pelo timestamp declarado na fixture.
- Filtro local por projeto.
- Diferenciação visual de eventos e handoffs.
- Handoff demonstrativo com papel de origem, papel de destino, estado e item fictício.
- Validação da estrutura mínima dos eventos e do handoff antes da renderização.
- DOM construído por APIs seguras e `textContent`; sem HTML injetado, escrita ou chamada externa.
- Fixture existente ampliada com metadados explícitos do handoff, sem dados reais.

## Verificação

Testes adicionados em `tests/test_vtx091.py`:
- presença da seção e do filtro;
- contrato mínimo do handoff;
- ordenação, filtro e ausência de escrita/HTML inseguro/chamada externa;
- referência de todos os eventos a projetos sintéticos conhecidos.

Comandos de CI do repositório: `python -m unittest discover -s tests -v` e `node --check src/app.js && node --check web/app.js && node --check web/metricas.js && node --check web/metricas-logica.js`. O resultado autoritativo será o workflow deste PR; não declarar aprovação antes da execução.

## Registro de frequência de acesso

Registro desta sessão de produção, para rastreabilidade de reuso (leituras via conector GitHub; não representa telemetria automática):

| Artefato consultado | Leituras | Motivo |
|---|---:|---|
| `AGENTS.md` e regras de execução/SOP/governança do vtx-core | 1 conjunto | limites, papel, aprovação e handoff |
| `knowledge/projetos-internos/plataforma-acompanhamento.md` | 1 | objetivo e módulos F11 |
| `docs/prd-mvp.md` | 1 | escopo funcional e limites de atividade detalhada |
| `web/README.md` | 1 | fronteira sintética e instruções da interface |
| `web/index.html`, `web/app.js`, `web/styles.css` | 1 cada | ponto de extensão da interface |
| `data/preview.synthetic.json` | 1 | contrato e conteúdo da fixture |
| `tests/test_web.py` | 1 | padrão de testes existente |
| workflow `.github/workflows/docs.yml` | 1 | comandos de CI existentes |

## Declaração de reuso

Reutilizados: layout, helpers DOM e carregamento da fixture em `web/app.js`; estrutura de portfólio e acessibilidade já existente em `web/index.html`; tokens visuais em `web/styles.css`; fixture `data/preview.synthetic.json`; fluxo de testes unittest e workflow `.github/workflows/docs.yml`; PRD e plano F11 citados acima.

Skills: nenhuma. Não foi instalada nem executada skill, biblioteca, serviço ou ferramenta externa.

## Parciais nomeadas

1. **VTX-096 — Access/Cloudflare, ambiente e publicação:** não executados neste PR. Responsável: Samuel para decisões, conta, custo, segredo e portão de publicação; nenhum ajuste de acesso ou hospedagem realizado.
2. **Eventos operacionais reais e fonte de handoffs:** a tela demonstra o contrato com fixture; a conexão a registros reais depende da fonte operacional e do contrato aprovado no vtx-core. Responsável: Orquestrador para definição/registro do contrato; Samuel para qualquer aprovação A2 que seja necessária.
3. **Validação no ambiente protegido:** não realizada, pois depende da VTX-096 e de ambiente externo. Responsável: Samuel.

Sem A2 nova, sem publicação, sem dado pessoal/real, sem segredo, sem custo e sem mudança administrativa. Produtor não mescla.
