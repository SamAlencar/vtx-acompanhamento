# vtx-acompanhamento (projeto interno, privado)

Plataforma em que Samuel acompanha os projetos da VTX, ferramentas/conexões e o fluxo entre agentes.

- **Fonte da verdade:** SamAlencar/vtx-core (backlog YAML, base de conhecimento, manifestos e agentes). Aqui o acesso é somente leitura.
- **Planejamento completo:** vtx-core/knowledge/projetos-internos/plataforma-acompanhamento.md
- **PRD MVP F11:** [docs/prd-mvp.md](docs/prd-mvp.md) — H1–H4, critérios e apetite aprovados por Samuel em 14/12/2026; revisão independente ainda pendente.
- **Escopo MVP:** portfólio, backlog, ferramentas/conexões e resumo de alertas, respeitando dependências VTX-087/088/115/116/117.
- **Preview público:** se autorizado em portão próprio, somente artefato estático independente com fixture sintética revisada, sem login e sem dados reais.
- **Painel interno:** privado e com login obrigatório; não compartilhar JSON privado nem fontes internas com o preview público.
- **Backlog:** fase F11 do vtx-core (VTX-085 a VTX-097).
- **Segurança:** nenhum valor de segredo em manifestos, JSON, interface ou preview; somente referências `segredo_ref`.
