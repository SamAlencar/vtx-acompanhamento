# vtx-acompanhamento (projeto interno, privado)

Plataforma interna de acompanhamento VTX. Fonte da verdade: SamAlencar/vtx-core. A interface é somente leitura; nada daqui vai para o painel público.

- Planejamento: vtx-core/knowledge/projetos-internos/plataforma-acompanhamento.md
- PRD MVP F11: https://github.com/SamAlencar/vtx-acompanhamento/pull/1 — hipóteses e critérios ainda aguardam aprovação explícita de Samuel.
- Backlog: F11 do vtx-core (VTX-085 a VTX-097).

## Preview local VTX-087

Protótipo estático com fixture explicitamente sintética. Não lê backlog real, GitHub, APIs ou serviços externos; não grava dados e não tem login porque não contém dados internos. Requer Python 3, sem dependências:

    python3 -m http.server 4173 --bind 127.0.0.1

Abra http://127.0.0.1:4173 no navegador e interrompa o servidor com Ctrl+C.

## Contratos de registro

A proposta experimental de eventos, handoffs, decisões e custos está em registro/SCHEMA.md. Os registros de demonstração estão em data/preview.synthetic.json e não são registros operacionais.

## Testes locais

    python3 -m unittest discover -s tests -v

A prévia é local. Este PR não publica site, configura hospedagem, adiciona login, cria conta/token, usa MCP, altera dados reais ou autoriza custo.