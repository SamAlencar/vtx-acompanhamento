# vtx-acompanhamento (projeto interno, privado)

Plataforma interna de acompanhamento VTX. Fonte da verdade: SamAlencar/vtx-core. A interface é somente leitura; nada daqui vai para o painel público.

- **Planejamento:** vtx-core/knowledge/projetos-internos/plataforma-acompanhamento.md
- **PRD MVP F11:** [docs/prd-mvp.md](docs/prd-mvp.md) — H1–H4, critérios e apetite aprovados por Samuel em 14/12/2026; revisão independente ainda pendente.
- **Relatório do MVP (VTX-094):** [docs/relatorio-mvp.md](docs/relatorio-mvp.md) — roteiro da semana de uso real e da decisão continuar/pivotar/parar; preparação completa com exemplo sintético, uso real ainda não iniciado e decisão de Samuel pendente.
- **Backlog:** F11 do vtx-core (VTX-085 a VTX-097).
- **Segurança:** painel interno privado e com login obrigatório; preview público, se autorizado em portão próprio, é independente, estático e somente com fixture sintética. Nunca compartilhar JSON privado ou fontes internas.

## Preview local VTX-087

Protótipo estático com fixture explicitamente sintética. Não lê backlog real, GitHub, APIs ou serviços externos; não grava dados e não tem login porque não contém dados internos. Requer Python 3, sem dependências:

    python3 -m http.server 4173 --bind 127.0.0.1

Abra http://127.0.0.1:4173 no navegador e interrompa o servidor com Ctrl+C.

## Interface interna web/ (VTX-096)

Estrutura e portfólio somente leitura em `web/`, atrás de login
(Cloudflare Pages + Access, ADR aceito em
`docs/adr/0001-interface-web-acesso-restrito.md`, decisão A2-2026-008).
Nesta etapa publica somente a fixture sintética; sem login = bloqueio.
Detalhes de build e publicação em `web/README.md`.

## Contratos de registro

A proposta experimental de eventos, handoffs, decisões e custos está em registro/SCHEMA.md. Os registros de demonstração estão em data/preview.synthetic.json e não são registros operacionais. A fonte operacional de atividade e handoffs (VTX-091) está definida em docs/contrato-atividade-handoffs.md: eventos derivados dos diários do backlog e handoffs somente por payload declarado no contrato do vtx-core, no JSON privado do gerador; dado real só atrás do Access (VTX-096).

## Testes

    python3 -m unittest discover -s tests -v
    node --check src/app.js

A prévia é local. Este PR não publica site, configura hospedagem, adiciona login, cria conta/token, usa MCP, altera dados reais ou autoriza custo.


## VTX-117 — metadados temporais e alertas

O relatório `painel/conexoes.md` pode receber metadados locais privados com `--temporal-json` (contrato em [docs/contrato-temporal-vtx-117.md](docs/contrato-temporal-vtx-117.md)). O arquivo não é fixture pública e não deve ser versionado. O relatório apresenta conexão quebrada quando a origem declara `resultado: falha`, verificação com mais de 48 h, expiração vencida/próxima em 30 dias e ausência de metadado como desconhecida. Timestamp não comprova conectividade ou saúde; nenhuma chamada externa, segredo ou integração é ativada.

Testes sintéticos adicionais:

    python3 -m unittest tests.test_temporal tests.test_temporal_panel -v
