# ADR 0001 — Interface web com acesso restrito: Cloudflare Pages + Access (Free)

Status: **aceito** em 2026-12-16.
Tarefa: VTX-095 (fase F11). Proposta e comparação completa em
`vtx-core/docs/evidencias/vtx-095-adr-interface-web-2026-12-16.md`.

## Decisão

Samuel aprovou em 2026-12-16 18:45 (America/Sao_Paulo) a opção A da
proposta: **Cloudflare Pages (Free) + Cloudflare Access / Zero Trust
(Free)** para a interface interna de acompanhamento, registrada no
`vtx-core` como decisão **A2-2026-008**. Samuel ativou o Zero Trust
Free na conta dele (o onboarding exige meio de pagamento mesmo com
cobrança de US$ 0) e autorizou, em 2026-12-16 18:49, somente o
e-mail `samuel.vtxsystems@gmail.com` na política de acesso inicial.

## Contexto

A interface (VTX-096 em diante) lê o JSON da plataforma sem backend.
O conteúdo é interno; nenhuma URL pode servir dado real sem login de
pessoa nomeada. As alternativas foram descartadas na proposta:
Vercel Hobby não tem senha compartilhada e os termos restringem a uso
pessoal/não comercial; Vercel Pro + Password Protection é custo
recorrente desproporcional; manter só o painel Markdown local
bloqueia a interface web.

## Condições de ativação (vinculantes)

1. Proteger **todas** as superfícies antes de qualquer dado real:
   produção (`<projeto>.pages.dev`), previews
   (`*.<projeto>.pages.dev`) e domínio próprio, se um dia existir —
   políticas Access separadas quando a plataforma exigir. O botão
   "Enable access policy" do Pages cobre só os previews; ativá-lo e
   publicar dado real vazaria a produção.
2. Política Allow somente com e-mails nomeados por Samuel; nada de
   "todos os e-mails válidos" nem bypass. Login inicial por PIN de
   uso único enviado ao e-mail autorizado.
3. Teste negativo registrado como evidência: sem login, produção e
   um preview respondem com a tela de login, não com o conteúdo.
4. Build sem segredo: o JSON publicado não contém credencial,
   `segredo_ref` resolvido nem dado pessoal desnecessário; fonte e
   data da coleta visíveis na interface. Nesta etapa, somente a
   fixture sintética `data/preview.synthetic.json` é publicada.
5. Rever limites, termos e preço na ativação; qualquer mudança para
   custo ou cobrança volta a Samuel antes. Teto: acima de 50
   usuários o Zero Trust salta para US$ 7 × todos os assentos/mês —
   nova decisão A2 obrigatória antes.
6. Este ADR é o registro aceito; a proposta permanece como evidência
   da comparação no `vtx-core`.

## Consequências

- VTX-096 (estrutura, login restrito e portfólio em `web/`) fica
  liberada sobre esta base, somente com dado sintético até prova de
  bloqueio sem login.
- Dado real na interface continua dependendo de etapa própria com
  evidência de proteção das três superfícies e JSON sem segredo.
- Trocar de provedor depois é reversível: site estático sem backend,
  o custo de saída é republicar os arquivos e reaplicar a política.
