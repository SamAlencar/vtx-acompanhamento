# web/ — interface interna de acompanhamento (VTX-096)

Estrutura e portfólio da interface interna, somente leitura, sem
backend. Lê fixtures explicitamente sintéticas: `data/preview.synthetic.json` (portfólio),
`data/uso-recursos.synthetic.json` (métricas), `data/aprovacoes.synthetic.json` (aprovações) e
`data/conexoes.synthetic.json` (ferramentas e conexões por projeto, VTX-118) e
`data/metricas-operacionais.synthetic.json` (aba **Métricas, custos e alertas**:
vazão, lead time, retrabalho, CI, cota de tokens, custos por projeto, planos
ativos e alertas por limiar, VTX-093; contrato em
`docs/contrato-metricas-custos-alertas.md`).
A aba de conexões oferece filtros por projeto, ferramenta, ambiente e estado, e
links para as fichas existentes no catálogo do `vtx-core`. Os dados seguem
o vocabulário do contrato VTX-115; não são manifestos operacionais. A interface
não executa ações nem verifica disponibilidade. Segredos não fazem parte da
fixture nem do DOM. Sem login = bloqueio: hospedagem Cloudflare Pages + Access,
conforme ADR aceito em `docs/adr/0001-interface-web-acesso-restrito.md`.

## Publicação (Cloudflare Pages)

- Fonte: GitHub `SamAlencar/vtx-acompanhamento`, branch de produção `main`.
- Build command (raiz do repositório):
  `mkdir -p web/data && cp data/preview.synthetic.json web/data/preview.synthetic.json && cp data/uso-recursos.synthetic.json web/data/uso-recursos.synthetic.json && cp data/aprovacoes.synthetic.json web/data/aprovacoes.synthetic.json && cp data/conexoes.synthetic.json data/metricas-operacionais.synthetic.json web/data/conexoes.synthetic.json && cp data/metricas-operacionais.synthetic.json web/data/metricas-operacionais.synthetic.json`
- Destination directory: `web`. Root directory: `/`.
- `web/data/` é gerado no build e não é versionado.
- Produção e previews atrás de política Access Allow somente com
  e-mails nomeados por Samuel; teste negativo (sem login responde a
  tela de login) registrado na evidência da VTX-096 no `vtx-core`.

## Local

    mkdir -p web/data && cp data/preview.synthetic.json data/uso-recursos.synthetic.json data/aprovacoes.synthetic.json data/conexoes.synthetic.json data/metricas-operacionais.synthetic.json web/data/
    python3 -m http.server 4174 --bind 127.0.0.1 --directory web

Local não tem login porque só serve fixtures sintéticas; a fronteira de acesso
é da hospedagem, não do código estático. A aba de conexões declara estado, não
saúde: `ativa` não comprova conectividade ou autenticação.
