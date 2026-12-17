# VTX-305 — função protegida para registro estruturado

Data: 2026-12-17. Estado: parcial nomeada, não concluída.

## Entrega preparada

- `functions/api/decisoes.js`: endpoint POST de Cloudflare Pages Functions.
- Verifica o JWT recebido em `CF-Access-Jwt-Assertion`: algoritmo RS256, chave pública obtida do JWKS oficial do Access, assinatura, emissor, audiência, expiração, início de validade e e-mail autorizado (`samuel.vtxsystems@gmail.com`).
- Não confia em e-mail, decisor, repositório, branch ou caminho enviados pelo navegador. O decisor é derivado da identidade verificada.
- Busca o pedido canônico em `SamAlencar/vtx-core`, valida ID, opção, janela de validade, hash de contexto, campos permitidos e padrões de segredo. Rejeita registro duplicado.
- Cria branch determinística, grava o YAML validado e abre PR contra `main` no repositório fixo. A credencial GitHub é lida exclusivamente de `env.GITHUB_TOKEN`; não existe fallback para valor do corpo, query string, cookie ou front-end.
- Respostas sem cache, erros sanitizados e limite de corpo; restrição de origem quando o cabeçalho Origin existe.

## Testes preparados

`tests/decisoes-function.test.mjs` cobre:
- JWT RS256 válido;
- assinatura inválida;
- audiência incorreta;
- e-mail não autorizado;
- registro inválido (opção e hash divergentes).

Os testes usam chaves RSA efêmeras e fixtures sintéticas; nenhuma credencial real ou chamada real à API do GitHub.

## Reuso

Declaração de reuso: contrato e regras de registro reaproveitam VTX-304 (`scripts/validar_decisoes_canal.py` no vtx-core) e o fluxo/protocolo da VTX-307 (`knowledge/processos/canal-decisoes.md`). A implementação não duplica schema, protocolo ou registro central. O JWT é verificado no servidor com JWKS do Cloudflare Access; o token GitHub nunca é exposto ao navegador.

## Configuração manual pendente — dono: Samuel

Criar um Fine-grained personal access token dedicado ao repositório `SamAlencar/vtx-core`, com o menor escopo que permita ler conteúdo, criar branch/commit e abrir PR (Contents: read/write; Pull requests: read/write; Metadata: read), e cadastrá-lo na configuração de Secrets do projeto Cloudflare Pages como `GITHUB_TOKEN`. Configurar também `ACCESS_TEAM_DOMAIN` (hostname da organização Access, sem protocolo) e `ACCESS_AUD` (audience tag do aplicativo protegido). Nenhum token foi criado, recebido, configurado ou testado nesta execução.

Depois de Samuel cadastrar os segredos, executar ensaio sintético ponta a ponta e rotação/revogação pertencem à VTX-308; publicação/configuração de hospedagem não foi feita aqui. Sem segredo no chat, no repositório ou no front-end.

## Limites e evidência

Não houve chamada real à Cloudflare, publicação, alteração administrativa, uso de token real, gravação de decisão real ou abertura de PR de decisão. CI GitHub Actions run 50045296559: success na HEAD 0e31d29b91078dc6005d06d1be9d200abb64ffca. Suítes Python, gerador privado, sintaxe JavaScript e testes Node de métricas, aprovações, conexões, métricas operacionais e segurança do endpoint concluíram com sucesso. A atualização documental posterior exige nova execução na HEAD atual. A função não mescla o PR criado; CI verde, revisão independente na HEAD exata e merge continuam obrigatórios.
