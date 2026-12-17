# web/ — interface interna de acompanhamento (VTX-096)

Estrutura e portfólio da interface interna, somente leitura, sem
backend. Lê o mesmo JSON da plataforma; nesta etapa somente as fixtures
sintéticas `data/preview.synthetic.json` (portfólio) e
`data/uso-recursos.synthetic.json` (aba **Métricas de uso de
recursos**: frequência de acesso dos agentes aos arquivos,
fragmentável por projeto e por agente/papel; contrato em
`docs/contrato-metricas-uso-recursos.md`) e
`data/aprovacoes.synthetic.json` (aba **Aprovações e decisões**:
fila de aprovações com contexto, opções e recomendação e registro
de decisões com justificativa, VTX-092; contrato em
`docs/contrato-aprovacoes-decisoes.md`). A plataforma não executa
ação nenhuma: aprovar e registrar acontecem no GitHub, pelos links
de cada item (só URL de PR/issue do GitHub é aceita). Nenhum dado real, nenhum
segredo. Sem login = bloqueio: a hospedagem é Cloudflare Pages +
Access conforme o ADR aceito em
`docs/adr/0001-interface-web-acesso-restrito.md` (decisão A2-2026-008).

## Publicação (Cloudflare Pages)

- Fonte: GitHub `SamAlencar/vtx-acompanhamento`, branch de produção
  `main`.
- Build command (raiz do repositório):
  `mkdir -p web/data && cp data/preview.synthetic.json web/data/preview.synthetic.json && cp data/uso-recursos.synthetic.json web/data/uso-recursos.synthetic.json && cp data/aprovacoes.synthetic.json web/data/aprovacoes.synthetic.json`
- Destination directory: `web`. Root directory: `/`.
- `web/data/` é gerado no build e não é versionado.
- Produção e previews atrás de política Access Allow somente com
  e-mails nomeados por Samuel; teste negativo (sem login responde a
  tela de login) registrado na evidência da VTX-096 no `vtx-core`.

## Local

    mkdir -p web/data && cp data/preview.synthetic.json data/uso-recursos.synthetic.json data/aprovacoes.synthetic.json web/data/
    python3 -m http.server 4174 --bind 127.0.0.1 --directory web

Local não tem login porque só serve as fixtures sintéticas; a fronteira
de acesso é da hospedagem, não do código estático.
