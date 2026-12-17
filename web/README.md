# web/ — interface interna de acompanhamento (VTX-096)

Estrutura e portfólio da interface interna, somente leitura, sem
backend. Lê fixtures explicitamente sintéticas: `data/preview.synthetic.json` (portfólio),
`data/uso-recursos.synthetic.json` (métricas), `data/aprovacoes.synthetic.json` (aprovações) e
`data/conexoes.synthetic.json` (ferramentas e conexões por projeto, VTX-118) e
`data/metricas-operacionais.synthetic.json` (aba **Métricas, custos e alertas**:
vazão, lead time, retrabalho, CI, cota de tokens, custos por projeto, planos
ativos e alertas por limiar, VTX-093; contrato em
`docs/contrato-metricas-custos-alertas.md`).

A prévia técnica da VTX-306 exibe, dentro do cartão do projeto, os itens
sintéticos aguardando decisão naquele projeto. O bloco fica ausente quando
não há pendências e cada link leva ao GitHub; não existe ação de aprovação
ou gravação na plataforma. O desenho final segue pendente de aprovação de
Samuel e a integração com a função da VTX-305 não está ativada. Contrato em
`docs/contrato-cartao-decisao.md`.

A aba de conexões oferece filtros por projeto, ferramenta, ambiente e estado, e
links para as fichas existentes no catálogo do `vtx-core`. Os dados seguem
o vocabulário do contrato VTX-115; não são manifestos operacionais. A interface
não executa ações nem verifica disponibilidade. Segredos não fazem parte da
fixture nem do DOM. Sem login = bloqueio: hospedagem Cloudflare Pages + Access,
conforme ADR aceito em `docs/adr/0001-interface-web-acesso-restrito.md`.

## Publicação (Cloudflare Pages)

- Fonte: GitHub `SamAlencar/vtx-acompanhamento`, branch de produção `main`.
- Build command (raiz do repositório):
  `mkdir -p web/data && cp data/preview.synthetic.json web/data/preview.synthetic.json && cp data/uso-recursos.synthetic.json web/data/uso-recursos.synthetic.json && cp data/aprovacoes.synthetic.json web/data/aprovacoes.synthetic.json && cp data/conexoes.synthetic.json web/data/conexoes.synthetic.json && cp data/metricas-operacionais.synthetic.json web/data/metricas-operacionais.synthetic.json`
- Destination directory: `web`. Root directory: `/`.
- `web/data/` é gerado no build e não é versionado.
- Produção e previews atrás de política Access Allow somente com
  e-mails nomeados por Samuel; teste negativo (sem login responde a
  tela de login) registrado na evidência da VTX-096 no `vtx-core`.

## Teste negativo sem login (preparado; executar após publicar)

Depois que Samuel aprovar a escrita agrupada na Cloudflare e a
publicação protegida existir, registrar a evidência da condição 3 do
ADR 0001 com o verificador fail-closed (sem cookies, sem seguir
redirecionamentos, sem credencial):

    python3 -m gerador.verificar_acesso \
        --producao https://<projeto>.pages.dev \
        --preview https://<preview>.<projeto>.pages.dev

Domínio próprio, se um dia existir, entra com `--dominio`. Só
redirecionamento para o Access conta como `protegido`; HTTP 200 sem
login é `exposto` (código 1) e qualquer outro caso é `inconclusivo`
(código 2), nunca aprovação. A saída JSON sanitizada (superfície,
host, status, classificação, motivo e instante) é o registro a colar
na evidência da VTX-096 no `vtx-core`, junto do veredito do revisor.
Ensaio com host reservado (`.invalid`, `.example`, `.test`) é
recusado para nunca ser confundido com evidência real.

## Local

    mkdir -p web/data && cp data/preview.synthetic.json data/uso-recursos.synthetic.json data/aprovacoes.synthetic.json data/conexoes.synthetic.json data/metricas-operacionais.synthetic.json web/data/
    python3 -m http.server 4174 --bind 127.0.0.1 --directory web

Local não tem login porque só serve fixtures sintéticas; a fronteira de acesso
é da hospedagem, não do código estático. A aba de conexões declara estado, não
saúde: `ativa` não comprova conectividade ou autenticação.
