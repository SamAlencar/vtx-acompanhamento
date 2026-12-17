# Evidência — VTX-096: preparação verificável do teste negativo

Data: 2026-12-17. Produtor: subagente de Devi, área disjunta
(VTX-096; nenhum PR aberto neste repositório nem no `vtx-core` ao
despachar, main deste repositório `3c2dcbb1`). Somente dado
sintético; sem escrita na Cloudflare, sem cartão de aprovação, sem
A2 novo, custo, publicação, segredo ou dado real/pessoal. Produtor
não mescla nem revisa o próprio PR.

## Aceite e estado

Backlog mestre do `vtx-core` (main `de2cad43`): VTX-096, "Interface
web: estrutura, login restrito e portfólio", fase F11, status
`em andamento`, entregável `vtx-acompanhamento/web/`, depende de
VTX-095 (concluída, A2-2026-008). Notas: "Lê o mesmo JSON; sem
backend; sem login = bloqueio." O pacote de código somente com
fixture sintética já está mesclado (PR #9, merge `6879a358`). Falta
a publicação protegida na Cloudflare — cartão da escrita agrupada
expirado sem resposta, dono Samuel — e o teste negativo sem login
(condição 3 do ADR 0001) para fechar. Nesta rodada nenhuma escrita
na Cloudflare foi feita nem cartão gerado, por determinação do
despacho.

## Entrega (preparação completa; parcial nomeada do restante)

- `gerador/verificar_acesso.py`: verificador fail-closed do teste
  negativo. GET sem cookies e sem seguir redirecionamentos, sem
  credencial, somente sobre as superfícies do ADR: produção
  `<projeto>.pages.dev`, um preview `*.<projeto>.pages.dev` e
  domínio próprio opcional. Só redirecionamento para o Access
  (`*.cloudflareaccess.com` ou `/cdn-cgi/access/`) classifica
  `protegido`; HTTP 200 sem login classifica `exposto`; erro de
  rede, 401/403 sem identificação do Access, redirecionamento
  inesperado e página de login com 200 classificam `inconclusivo`
  e nunca aprovam. Entrada inválida (http, credencial na URL,
  consulta, preview fora do projeto, host reservado
  `.invalid`/`.example`/`.test`) é recusada antes de qualquer
  requisição. Saída JSON sanitizada (superfície, host, status,
  classificação, motivo, instante UTC), sem corpo nem eco da URL;
  códigos 0 aprovado, 1 exposto, 2 inconclusivo/inválido.
- `tests/test_verificar_acesso.py`: 16 testes sintéticos com
  respostas injetadas (proteção por redirecionamento, exposição com
  e sem marcador da interface, inconclusivos, entradas recusadas
  sem rede, saída sem eco, domínio opcional, contrato do README).
- `web/README.md`: seção do teste negativo com o comando exato, a
  leitura dos códigos e onde registrar a saída como evidência.

## Evidência executada

- `python3 -m unittest tests.test_verificar_acesso`: 16/16 local.
- Ensaio da CLI com host reservado: recusado com
  `{"resultado": "invalido", "motivo": "producao_invalida"}` e
  código 2, sem requisição de rede.
- Suíte completa deste repositório não rodada localmente (sem
  clone; só os arquivos do pacote) — CI integral no PR.
- Ruff: não instalado no ambiente do produtor (declarado); código
  no padrão dos módulos vizinhos de `gerador/`.

## Declaração de reuso

Reaproveita as superfícies e a condição 3 do ADR 0001 (VTX-095), o
comando de build e a fronteira "sem login = bloqueio" do
`web/README.md` (VTX-096), o padrão módulo em `gerador/` + teste de
contrato + evidência das preparações VTX-094/091/118 e a
classificação fail-closed com saída sanitizada do monitoramento da
VTX-251 no `vtx-core`. Nenhuma dependência nova, nenhum código
copiado de fora dos repositórios.

## Correção do revisor independente

Revisor reproduziu falso positivo: redirecionamento absoluto para
host qualquer com caminho `/cdn-cgi/access/` classificava
`protegido`. Corrigido fail-closed: caminho Access só conta em
redirecionamento relativo (mesma origem); absoluto só protege com
host `*.cloudflareaccess.com`. Também validados o rótulo do preview
e a recusa de domínio `*.cloudflareaccess.com` como superfície.
Teste novo cobre os dois destinos absolutos; suíte do módulo 16/16
local pelo revisor, além do ensaio real de `buscar` contra servidor
local respondendo 302 para o Access (não seguido, classificado
`protegido`).

## Limites nomeados (parcial)

- Publicação protegida na Cloudflare (projeto Pages + Access Allow
  somente para o e-mail autorizado por Samuel, produção e
  previews): dono Samuel aprovar o cartão da escrita agrupada;
  não executada nesta rodada.
- Teste negativo real contra produção e preview publicados: só
  existe depois da publicação; o verificador acima é a preparação,
  não a evidência. Sem ele registrado, a VTX-096 não fecha e dado
  real continua fora da interface.
