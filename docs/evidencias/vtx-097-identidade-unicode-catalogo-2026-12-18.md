# VTX-097 — identidade unicode e referência exata no catálogo

Data: 2026-12-18
Base `vtx-core` ao despachar: `e7442da77c26510785c4f0ab4fa1aef4e4e47fc5`
Base `vtx-acompanhamento`: `175ad37f6d18cc4893e0062f88ee41782bbcc2f5`

## Reverificação

Na `main` atual do `vtx-core`, a VTX-097 está `em andamento`,
entregável `vtx-acompanhamento/gerador/`, depende da VTX-094, uma
entrada no mestre, diário de 2026-12-17 com uma entrada
`em andamento` e ROADMAP listando a tarefa entre as pendentes. Sem PR
aberto da VTX-097 nos dois repositórios ao despachar. A inclusão
operacional de projetos de clientes e repositórios reais segue
bloqueada pela VTX-094 (semana de uso real e decisão
continuar/pivotar, dono Samuel). VTX-097 segue parcial nomeada, não
concluída.

## Restante executável entregue

Sondagem adversarial só com sintético reproduziu variantes do mesmo
mecanismo de identidade fora da HEAD mesclada do PR #27: apelido
aceitava domínio com ponto unicode ou fullwidth
(`cliente。exemplo。com`, `cliente．exemplo．com`,
`cliente․exemplo․com`, `www。exemplo。com`) e contato com arroba
fullwidth de rótulo único (`contato＠exemplo`); apelido fullwidth
(`Ａurora`) coexistia com o comum (`Aurora`) porque a chave de
duplicidade era só NFC; id de tarefa/fase fullwidth ou com homóglifo
cirílico (`ＡPP-1`, `АPP-1` com А cirílico) escapava da duplicidade
sem caixa, da auto-dependência e do id duplicado do diário; entrada
de diário com id em caixa divergente ou desconhecido era ignorada em
silêncio pela consolidação canônica; status em NFD
(`conclui\u0301do`) seria coagido para `a fazer` pela biblioteca
canônica, mascarando `concluído`; e `depende_de` inexistente ou em
caixa divergente passava como elo quebrado.

Correção no mesmo `gerador/gerar.py`: apelido é conferido numa cópia
de detecção NFKC com ponto ideográfico/meio-largo (U+3002/U+FF61)
convertido em ponto comum; duplicidade de apelido em NFKC; id de
tarefa, fase, dependência e diário é identificador canônico ASCII
(`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`), como código, id local e
`owner/name` já eram; status fora da grafia canônica é recusado;
entrada de diário tem de citar id existente no mestre na grafia
exata; `depende_de` tem de apontar para tarefa existente na grafia
exata. Sem sobrebloquear apelido com versão (`Aurora 2.0`), apelido
comum, dependência existente nem status canônico. Regra espelhada em
`gerador/README.md`.

## Testes

- Uma regressão sintética nova em `tests/test_gerador_projetos.py`
  cobrindo as recusas acima e os aceites legítimos.
- Local: suíte `test_gerador_projetos` verde com a biblioteca
  canônica do `vtx-core`; as tarefas e fases reais da `main` passam
  na sanitização estrita e o snapshot parcial real (mestre e diários
  de 2026-12-17/18) passa na validação nova, sem sobrebloqueio.
- Ruff indisponível local (declarado); o CI do PR é a evidência
  integral na HEAD exata.

## Frequência de acesso e reuso

Registro do produtor no PR de reconciliação do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`).
**Reuso:** biblioteca canônica `backlog_lib.carregar()`/`ler_yaml()`,
allowlist e sanitização existentes do gerador, fixture sintética
`demo-org/*`, testes `unittest` e workflows existentes. Skills,
bibliotecas, dependências e serviços novos: nenhum.

## Parcial nomeada

**VTX-094 — uso real por uma semana e decisão continuar/pivotar.**
Dono: Samuel. Sem A2 executada, custo, publicação, segredo, dado
real ou pessoal de cliente, ou mudança administrativa; só sintético.
Produtor não revisa nem mescla o próprio PR.

## Correção do revisor independente

Sondagem do revisor só com sintético na HEAD do produtor reproduziu
variantes do mesmo mecanismo: domínio com ponto
médio/grego/katakana/bullet entre letras (`cliente·exemplo·com`),
contato ofuscado de rótulo único (`contato [at] exemplo`,
`contato(at)exemplo`, `contato arroba exemplo`), documento em dígito
circulado/sobrescrito, esquema com uma barra/contrabarra ou
protocol-relative, apelido com homóglifo cirílico duplicando o comum,
`fase` de tarefa do snapshot fullwidth/caixa divergente/inexistente e
arquivo de backlog em grafia divergente (`.yml`, caixa, dígitos
fullwidth) ignorado em silêncio. Fechadas no mesmo gerador sem
sobre-bloquear separador espaçado (`Aurora · Sul`), apelido com versão
nem fase exata; regressão sintética nova do revisor, suíte local
26/26 com a biblioteca canônica. Ruff indisponível local (declarado);
o CI do PR é a evidência integral na HEAD final exata. Reuso: mesmo
gerador, fixture sintética e biblioteca canônica; nenhum serviço,
dependência ou dado novo. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar.

## Follow-up nomeado (revisão do PR #757 do vtx-core)

Sondagem do revisor corretor independente do PR #757 do `vtx-core`
(HEAD `ce5c644407ce65caad2162c4a7827640e56423d1`, CI 20/22 com
`qualidade`/`ci-required` vermelhos só no gitleaks cross-branch) só
com sintético reproduziu variantes do mesmo mecanismo fora da HEAD
mesclada deste PR #28 (`de6f61c0ff0248735f2f6638da3bd3bf9f305895`,
merge `478850424a83e7fcbf337ec081505a0ce6b3b73b`): domínio com
operador bullet (U+2219), vírgula ideográfica (U+3001)/fullwidth e
elipse entre letras, contato ofuscado `{at}`/`<at>`/`[a t]`/`℀`
(U+2100) de rótulo único e apelido em small caps duplicando o comum.
Fechadas no mesmo gerador sem sobrebloquear vírgula espaçada
(`Aurora, Sul`), apelido com versão nem `Projeto Arroba`; regressão
sintética nova e regra no `gerador/README.md`. Reuso: mesmo gerador,
fixture sintética, biblioteca canônica `backlog_lib` e workflows
existentes; nenhum serviço, dependência ou dado novo. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real. Sem A2
executada, custo, publicação, segredo, dado real ou pessoal, ou
mudança administrativa; só sintético. Produtor do follow-up não
revisa nem mescla o próprio PR.

## Correção do revisor corretor independente do PR #29

Sondagem só com sintético na HEAD despachada
`71ce162c28f00c79d9e8ef0f47b74837de09cbe6` (CI 2/2 verde, 0
comentários e 0 reviews) reproduziu variantes do mesmo mecanismo:
domínio com vírgula árabe (U+060C)/baixa (U+201A)/armênia
(U+055D)/invertida (U+2E41/U+2E32) e ponto acima (U+02D9) entre
letras, contato ofuscado `at`/`a t`/`-at-`/`_at_`/`℁` (U+2101) e
`[at]` em colchetes `【】`/`⟦⟧`/`«»`/`‹›` de rótulo único e
apelido em small caps X (U+AB53) duplicando o comum. Fechadas no
mesmo gerador pelo revisor, sem sobrebloquear vírgula espaçada
(`Aurora, Sul`), apelido com versão nem `Projeto Arroba`; regressão
sintética nova e regra no `gerador/README.md`. Reuso: mesmo gerador,
fixture sintética, biblioteca canônica `backlog_lib` e workflows
existentes; nenhum serviço, dependência ou dado novo. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real. Sem A2
executada, custo, publicação, segredo, dado real ou pessoal, ou
mudança administrativa; só sintético.

## Follow-up do revisor corretor independente do PR #757 do vtx-core

Sondagem só com sintético sobre a `main` pós-PR #29
(`5f432bea4e5b8d9067b5b605eae1eb52b10d58f9`) reproduziu variantes
do mesmo mecanismo: domínio com ponto final de outro alfabeto
(siríaco U+0701/U+0702, hebraico U+05C3, armênio U+0589, birmanês
U+104B, etíope U+1362, mongol U+1803, ponto elevado U+2E33,
separador decimal árabe U+066B, ponto final árabe U+06D4, vai
U+A60E e ponto médio de separação U+2E31) entre letras, contato
com a circulado (U+24D0)/parentesado (U+249C) de rótulo único e
apelido com homóglifo cherokee (U+13AA)/grego upsilon (U+03C5)
duplicando o comum. Fechadas no mesmo gerador sem sobrebloquear
vírgula espaçada (`Aurora, Sul`), apelido com versão,
`Projeto Arroba` nem enumeração `Projeto (a) Sul`; regressão
sintética nova e regra no `gerador/README.md`. Reuso: mesmo
gerador, fixture sintética, biblioteca canônica `backlog_lib` e
workflows existentes; nenhum serviço, dependência ou dado novo.
Pendência nomeada inalterada, dono Samuel: VTX-094, semana de uso
real e decisão continuar/pivotar antes de cliente/repositório
real. Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa; só sintético. Produtor do
follow-up não revisa nem mescla o próprio PR.

## Correção do revisor independente do PR #30

Sondagem só com sintético sobre a HEAD despachada reproduziu variantes
do mesmo mecanismo: domínio com pontuação de frase dos mesmos alfabetos
(siríaco, rúnico, etíope, mongol, tibetano, khmer, vai e árabe) ou
bullet triangular/hífen/vazio/quadrado entre letras, contato com A
maiúsculo circulado/quadrado/parentesado ou small caps sem espaço e
apelido com homóglifo restante (sigma lunado, cirílico qa/we/u
reto/ha com descendente/palochka, alfa/g latinos, armênio oh/seh,
cherokee e lisu latinos) duplicando o comum. Fechadas no mesmo gerador
sem sobrebloquear vírgula espaçada, apelido com versão, `Projeto
Arroba`, enumeração `Projeto (a) Sul`, A decorado espaçado nem bullet
espaçado; regressão sintética nova e regra no `gerador/README.md`.
Reuso: mesmo gerador, fixture sintética, biblioteca canônica
`backlog_lib` e workflows existentes; nenhum serviço, dependência ou
dado novo. Pendência nomeada inalterada, dono Samuel: VTX-094, semana
de uso real e decisão continuar/pivotar antes de cliente/repositório
real. Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa; só sintético.

Reconciliação do achado do revisor dedicado do ChatGPT (comentário
7833492234 sobre a HEAD do produtor): regressões sintéticas explícitas
para U+104A, U+1361 e U+1802 e para os mapeamentos de homóglifos grego
nu/omega e cirílicos U+0406/U+0456/U+0405/U+0455/U+04BB/U+0408/U+0458.
Frequência de acesso: o registro canônico desta execução é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097, onde produtor deste follow-up e revisor
registram a execução); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.

## Follow-up do produtor (rodada watchdog das 06:05)

Sondagem só com sintético sobre a `main` pós-PR #30
(`3ea31d5dc064d0b37616180e03da17df11a8ca19`, sem PR aberto no
`vtx-acompanhamento` ao conferir; produtor anterior interrompido por
timeout sem efeito externo, reconfirmado) reproduziu variantes do
mesmo mecanismo: domínio com pontuação de frase de outros alfabetos
(devanágari U+0964/U+0965, hebraico U+05C0, tifinague U+2D70, nko
U+07F7, samaritano U+0830–U+0832, mandaico U+085E, tailandês
U+0E4F/U+0E5A, birmanês U+104E, georgiano U+10FB, filipino
U+1735/U+1736, balinês U+1B5E/U+1B5F, kayah li U+A92E, javanês
U+A9DE, cham U+AA5C–U+AA5F, tai tham U+1AA8–U+1AAD) entre letras,
contato com A/a e marca envolvente combinante (U+20DD/U+20DE/
U+20DF/U+20E4) sem espaço e apelido com homóglifo restante
(cirílico shha U+04BA, grego digamma U+03DC/U+03DD, koppa arcaico
U+03D8/U+03D9, yot U+03F3, armênio seh U+054D, tiwn U+054F/U+057F,
vew U+054E/U+057E, vo U+0548/U+0578) duplicando o comum. Fechadas
no mesmo gerador sem sobrebloquear vírgula espaçada, apelido com
versão, `Projeto Arroba`, enumeração `Projeto (a) Sul`, A envolvente
espaçado nem pontuação espaçada; regressão sintética nova e regra no
`gerador/README.md`. Sondagem local sintética: 29/29 separadores e
8/8 contatos envolventes recusados, 13/13 homóglifos duplicando,
6/6 legítimos aceitos; suíte `test_gerador_projetos` 31/31 local
com a biblioteca canônica do `vtx-core` (CI é o gate integral na
HEAD exata), ruff indisponível local declarado. Reuso: mesmo gerador, fixture
sintética `demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhum serviço, dependência ou
dado novo. Frequência de acesso: o registro canônico desta execução
é o do `vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR
de reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real. Sem A2
executada, custo, publicação, segredo, dado real ou pessoal, ou
mudança administrativa; só sintético. Produtor deste follow-up não
revisa nem mescla o próprio PR.

## Correção do revisor independente (PR #31)

Sondagem limitada de variantes do mesmo mecanismo, só com
sintético, reproduziu na HEAD despachada
`39d8d5eb082f44740c5e3a13e12de7dc644b2c8d` escapes ainda aceitos e
fechou no mesmo gerador: domínio com pontuação de frase dos
alfabetos restantes sondados (canadense U+166E, limbu
U+1944/U+1945, buginês U+1A1E, lepcha U+1C3B–U+1C3F, ol chiki
U+1C7E/U+1C7F, cingalês U+0DF4, copta antigo U+2CF9/U+2CFA, lisu
U+A4FE/U+A4FF, vai U+A60F, bamum U+A6F2–U+A6F7, phags-pa
U+A874–U+A877, saurastra U+A8CE/U+A8CF, kayah li U+A92F, rejang
U+A95F, javanês U+A9C1, tai viet U+AADE/U+AADF, meetei
U+AAF0/U+AAF1) entre letras, contato com A/a e envolvente
círculo-com-barra/tela/keycap (U+20E0/U+20E2/U+20E3) sem espaço e
apelido com homóglifo copta duplicando o comum, sem sobrebloquear
pontuação/A envolvente espaçados, enumeração nem vírgula espaçada
(sondagem local sintética do revisor; regressão nova no mesmo
arquivo de testes, CI é o gate integral na HEAD final exata, ruff
indisponível local declarado). Reuso: mesmo gerador, fixture
sintética, biblioteca canônica, testes `unittest` e workflows
existentes; nenhum serviço, dependência ou dado novo. Frequência
de acesso: o registro canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
Pendência nomeada inalterada, dono Samuel: VTX-094, semana de uso
real e decisão continuar/pivotar antes de cliente/repositório
real. Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Follow-up do produtor (rodada watchdog das 07:20)

Sondagem só com sintético sobre a `main` pós-PR #31
(`668e3a3c0250358d1d12dfa2fce3556858183923`, sem PR aberto no
`vtx-acompanhamento` ao conferir) reproduziu variantes restantes do
mesmo mecanismo: domínio com pontuação de frase de outros alfabetos
ainda não enumerados entre letras (samaritano, tibetano, balinês,
batak, sundanês, copta U+2CFE, javanês, meetei e dandas/pontos
finais suplementares como brahmi, sharada, bassa vah, medefaidrin,
signwriting, kharoshthi e egeu, além de formas que a normalização
converteria em ASCII, como grego U+037E e dupla interrogação
U+2047), contato com A/a envolvente restante (marcas Me U+0488,
U+1ABE e U+A670, A em grafia fullwidth/matemática/acentuada/
modificadora com envolvente e A negativo circulado/quadrado
U+1F150/U+1F170) sem espaço e apelido com homóglifo restante
(letra modificadora, cherokee/lisu latino, símbolo grego e
armênio men/feh) duplicando o comum. Fechadas no mesmo gerador de
forma robusta, sem enumerar alfabeto a alfabeto: qualquer
pontuação de frase de outro alfabeto entre letras vira separador
na cópia de detecção e qualquer marca envolvente combinante após
A/a em qualquer grafia vira contato, sem sobrebloquear pontuação
ou A envolvente espaçados, apóstrofo, adaga, e-comercial sem
espaço, versão, enumeração nem vírgula espaçada. Sondagem local
sintética: pontuação Po restante só ASCII/latina e não-frase
excluída, 0 escapes de marca envolvente Me e de variante de A,
legítimos aceitos; suíte `test_gerador_projetos` 33/33 local com a
biblioteca canônica disponível localmente (CI é o gate integral na
HEAD exata), `py_compile` ok, ruff indisponível local declarado.
Reuso: mesmo gerador, fixture sintética `demo-org/*`, biblioteca
canônica `backlog_lib`, testes `unittest` e workflows existentes;
nenhum serviço, dependência ou dado novo. Frequência de acesso: o
registro canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de reconciliação
VTX-097); este repositório não mantém arquivo de frequência
próprio, e nenhum registro foi fabricado aqui. Pendência nomeada
inalterada, dono Samuel: VTX-094, semana de uso real e decisão
continuar/pivotar antes de cliente/repositório real. Sem A2
executada, custo, publicação, segredo, dado real ou pessoal, ou
mudança administrativa nem de configuração Cloudflare; só
sintético. Produtor deste follow-up não revisa nem mescla o
próprio PR.

## Correção do revisor corretor (PR #32)

Sondagem limitada de variantes do mesmo mecanismo só com sintético
sobre a HEAD despachada (`9dd4f29eb0682177a530c8dab685254de393f209`,
CI 2/2 verde, sem comentários) reproduziu escapes e fechou no mesmo
gerador: domínio com bullet geométrico/estrela (círculo, quadrado,
losango, triângulo, estrela e formas coloridas), operador de
anel/losango/estrela, barra partida, seção/parágrafo, exclamação/
interrogação invertidas e dois-pontos modificador/triangular entre
letras; contato com A alfa maiúsculo (U+2C6D) ou cherokee minúsculo
(U+AB7A) e marca envolvente combinante sem espaço; e duplicidade
pela caixa oposta do homóglifo já mapeado (cherokee minúsculo,
grego/cirílico/armênio minúsculo, alfa/script G/chi maiúsculos),
pois a chave é sem caixa e só uma caixa estava mapeada — restam só
pares de visual distinto já mapeados nas duas caixas (nu, palochka,
vo, seh). Sem sobrebloquear separador geométrico espaçado,
apóstrofo nem e-comercial sem espaço (sondagem local sintética:
40/40 separadores recusados, 14/14 legítimos aceitos, duplicidades
na mesma chave; `py_compile` ok, ruff indisponível local declarado,
CI é o gate integral na HEAD final exata). Reuso: mesmo gerador,
fixture sintética `demo-org/*`, biblioteca canônica `backlog_lib`,
testes `unittest` e workflows existentes; nenhum serviço,
dependência ou dado novo. Frequência de acesso: o registro
canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de reconciliação
VTX-097); este repositório não mantém arquivo de frequência próprio,
e nenhum registro foi fabricado aqui. Pendência nomeada inalterada,
dono Samuel: VTX-094, semana de uso real e decisão
continuar/pivotar antes de cliente/repositório real. Sem A2
executada, custo, publicação, segredo, dado real ou pessoal, ou
mudança administrativa nem de configuração Cloudflare; só
sintético.

## Follow-up do produtor (rodada watchdog das 08:05)

Sondagem só com sintético sobre a `main` pós-PR #32
(`81b024446cbe793a5d417309a2d89e95ef56a2c1`, sem PR aberto no
`vtx-acompanhamento` ao conferir) reproduziu variantes restantes do
mesmo mecanismo: domínio/contato com qualquer pontuação ou símbolo
repetido entre segmentos sem espaço ainda aceito (dois-pontos, ponto
e vírgula, interrogação, exclamação, barra e contrabarra, cerquilha,
por cento, asterisco, pipe, til, igual, moeda, coração, seta,
copyright, grau, formas pequenas e aspas, além de `contato(a)exemplo`
e afins entre colchetes/chaves), contato com letra de outro alfabeto
e marca envolvente combinante sem espaço (alfa virado, armênio,
georgiano, canadense e deseret) e apelido com homóglifo de alfabeto
não mapeado duplicando o comum no mesmo tamanho (georgiano, delta
grego e cherokee), além de glifo sem atribuição ou de uso privado
como separador. Fechadas no mesmo gerador de forma robusta, sem
enumerar glifo a glifo: pontuação ou símbolo (categorias P*/S*)
repetido entre segmentos, com segmento final só de letras, vira
domínio/contato ofuscado na cópia de detecção — conector de rótulo
(hífen/travessão, sublinhado, apóstrofo, e-comercial e mais) e
símbolo espaçado ou único seguem legítimos; qualquer letra com
marca envolvente combinante sem espaço vira contato decorado,
espaçado segue enumeração; glifo Cn/Co é recusado; e dois apelidos
do mesmo tamanho que só diferem em posições de letra de outro
alfabeto não coexistem, sem sobrebloquear outro alfabeto sozinho,
acento, versão, hora, enumeração nem símbolo espaçado. Regressão
sintética nova no mesmo arquivo de testes, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 35/35 local em
árvore simulada com a biblioteca canônica disponível localmente,
`py_compile` ok, ruff indisponível local declarado, CI é o gate
integral na HEAD exata. Reuso: mesmo
gerador, fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes; nenhum
serviço, dependência ou dado novo. Frequência de acesso: o registro
canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de reconciliação
VTX-097); este repositório não mantém arquivo de frequência próprio,
e nenhum registro foi fabricado aqui. Pendência nomeada inalterada,
dono Samuel: VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança administrativa
nem de configuração Cloudflare; só sintético. Produtor deste
follow-up não revisa nem mescla o próprio PR.

## Correção do revisor corretor independente (rodada watchdog das 08:05)

Sondagem limitada de variantes do mesmo mecanismo só com sintético
sobre a HEAD despachada reproduziu escapes e fechou no mesmo gerador:
corrida de separadores entre segmentos (`cliente::exemplo::com`,
`//`, `##`, `((`, `[[`, `-:`, `:-` e ponto médio dobrado) escondia o
domínio/contato repetido pelo segmento vazio entre os glifos — a
corrida passa a contar como um separador só — e dígito de outro
alfabeto na posição do dígito comum (`Projeto1` com dígito bengali
ou árabe-índico) duplicava o apelido comum no mesmo tamanho. Sem
sobrebloquear corrida única ou de conector (`Aurora::Sul`,
`Aurora--Sul--Norte`, `Aurora++Sul++Norte`), hora, símbolo espaçado,
enumeração nem dígito comum diferente (`Projeto1`/`Projeto2`).
Regressão sintética nova no mesmo arquivo de testes, regra espelhada
em `gerador/README.md`; sondagem local sintética 10/10 corridas
recusadas e controles legítimos aceitos, `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD final
exata. Reuso: mesmo gerador, fixture sintética `demo-org/*`,
biblioteca canônica `backlog_lib`, testes `unittest` e workflows
existentes; nenhum serviço, dependência ou dado novo. Frequência de
acesso: o registro canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de reconciliação
VTX-097); este repositório não mantém arquivo de frequência próprio,
e nenhum registro foi fabricado aqui. Pendência nomeada inalterada,
dono Samuel: VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança administrativa
nem de configuração Cloudflare; só sintético.

## Follow-up do produtor (rodada watchdog das 08:05, pós-PR #33)

Sondagem só com sintético sobre a `main` pós-PR #33
(`7b2f4a9baa1038bb32cd32418bc1ece096a640ee`, sem PR aberto no
`vtx-acompanhamento` ao conferir) reproduziu variantes restantes do
mesmo mecanismo: separador repetido em forma de apresentação que o
NFKC dobra em letra/dígito comum antes da detecção (sobrescrito,
subscrito, dígito circulado, numeral romano, letra
circulada/quadrada/parentesada e letra modificadora entre
segmentos), esquema conhecido sem barra (`https:exemplo`,
`mailto:contato`, `tel:1234`), `www` com espaço ou outro separador
(`www exemplo`, `www-exemplo`, `www:exemplo`) e contato `atsign`/
`at_sign`. Fechadas no mesmo gerador: a detecção de separador
repetido também roda sobre o apelido original, antes da dobra, com
glifo numérico de apresentação (No/Nl) e letra modificadora (Lm)
como separador — dígito comum e acento seguem parte do segmento —,
esquema conhecido com dois-pontos e `www` seguido de espaço ou
separador viram URL ofuscada, e `at[\s_-]?sign` entra no contato
ofuscado, sem sobrebloquear apresentação única ou espaçada,
enumeração, hora, versão, símbolo espaçado, `Projeto WWW`, `www`
sozinho nem rótulo com dois-pontos de palavra comum (`Nota: Sul`,
`Data: 2026`) (sondagem local sintética 28/28 recusadas, 30/30
legítimas aceitas; regressão sintética nova no mesmo arquivo de
testes, regra espelhada em `gerador/README.md`; suíte
`test_gerador_projetos` 37/37 local em árvore simulada com a
biblioteca canônica, `py_compile` ok,
ruff indisponível local declarado, CI é o gate integral na HEAD
exata). Reuso: mesmo gerador, fixture sintética `demo-org/*`,
biblioteca canônica `backlog_lib`, testes `unittest` e workflows
existentes; nenhum serviço, dependência ou dado novo. Frequência de
acesso: o registro canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de reconciliação
VTX-097); este repositório não mantém arquivo de frequência próprio,
e nenhum registro foi fabricado aqui. Pendência nomeada inalterada,
dono Samuel: VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança administrativa
nem de configuração Cloudflare; só sintético. Produtor deste
follow-up não revisa nem mescla o próprio PR.

## Correção do revisor independente (rodada watchdog das 08:05, PR #34)

Sondagem limitada de variantes do mesmo mecanismo só com sintético
sobre a HEAD despachada (`4de13bacbd1089d0becd46aa15aeb596c3c1b593`,
CI 2/2 verde, 0 comentários/reviews) reproduziu escapes e fechou no
mesmo gerador: separador repetido em apresentação Lo/Ll/Lu que o
NFKC dobra em ASCII (ordinal ª/º, ligadura ﬁ/ﬀ, fullwidth,
matemática, ℓ/K e sinal micro µ — detecção generalizada pela dobra
em ASCII, sem enumerar glifo), esquema conhecido inequívoco sem
barra (`ssh:`/`git:`/`ldap:`/`callto:`/`skype:`/`magnet:`/`urn:`/
`doi:`/`javascript:`/`vbscript:`/`blob:`/`smtp:`/`imap:`/`pop3:`/
`bitcoin:`/`whatsapp:`/`view-source:`) e esquema central com
ponto-e-vírgula, dois-pontos afim ou espaço (`https;exemplo`,
`mailto contato`, `h t t p s:exemplo`, `data:texto/html`), `www`
com qualquer pontuação ou espaçado letra a letra (`www;exemplo`,
`www|exemplo`, `w w w exemplo`) e contato `at__sign`/`atsigns`, sem
sobrebloquear ordinal/enumeração (`1ª Fase`), ligadura ou letra
matemática em palavra, rótulo com dois-pontos de palavra comum
(`Nota: Sul`, `Data: 2026`, `Aurora:Sul`, hora), `Git Sul`,
`Projeto WWW`, `www` sozinho, `WWW!` nem `atsign` no fim
(regressão sintética nova no mesmo arquivo de testes, regra
espelhada em `gerador/README.md`; sondagem local sintética dos
escapes e controles, `py_compile` ok, ruff indisponível local
declarado, CI é o gate integral na HEAD exata). Reuso: mesmo
gerador, fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes; nenhum
serviço, dependência ou dado novo. Frequência de acesso: o
registro canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de reconciliação
VTX-097); este repositório não mantém arquivo de frequência
próprio, e nenhum registro foi fabricado aqui. Follow-up nomeado
fora da HEAD: esquema de palavra comum sem barra (`data:`/`file:`/
`feed:`/`news:`/`geo:`/`about:` isolados) segue aceito para não
sobrebloquear rótulo comum. Pendência nomeada inalterada, dono
Samuel: VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só sintético.

## Follow-up do produtor (rodada watchdog das 08:35, pós-PR #34)

Sondagem só com sintético sobre a `main` pós-PR #34
(`bee88613fb71a0f25f95d36db71aa3b55f96728b`, sem PR aberto no
`vtx-acompanhamento` ao conferir) reproduziu variantes restantes do
mesmo mecanismo, incluindo o follow-up nomeado do revisor do #34:
esquema de palavra comum sem barra na forma de esquema
(`data:exemplo`, `file:documento`, `feed:exemplo`, `news:grupo`,
`geo:-23,-46`, `about:config`, `chrome:config`, `tag:exemplo`,
`tv:canal`, `web+exemplo:valor`), esquema inequívoco restante
(`filesystem:`, `sip:`, `xmpp:`, `irc:`, `ipfs:`, `intent:`,
`steam:`, `spotify:`, `facetime:`, `rtsp:`) ou com outra pontuação
colada no lugar dos dois-pontos (`https|exemplo`, `https?exemplo`,
`https#exemplo`, `mailto_contato`), esquema de contato com espaço
(`callto contato`, `whatsapp contato`), esquema soletrado letra a
letra com espaço, hífen ou sublinhado (`m a i l t o:contato`,
`h-t-t-p-s:exemplo`, `f_t_p:exemplo`), `www`/`vvv` soletrado ou com
hífen/sublinhado/ponto (`w-w-w exemplo`, `vvv exemplo`,
`v v v exemplo`) e host numérico curto (`10.0.0.1`, `127.0.0.1`,
`::1`, `[::1]`, `fe80::1`, `localhost:8080`). Fechadas no mesmo
gerador: esquema inequívoco recusa com qualquer pontuação colada
(hífen e conector de rótulo seguem ligando palavra) e, nos de
contato/central, também com espaço; esquema de palavra comum só
recusa na forma de esquema, dois-pontos colado no valor sem espaço;
esquema soletrado de pelo menos três letras com dois-pontos recusa;
IPv4, IPv6 comprimido com dígito e `localhost` com porta/caminho
recusam, sem sobrebloquear rótulo com espaço depois dos dois-pontos
(`Data: 2026`, `Feed: Sul`, `Arquivo: documento`), palavra comum
sozinha (`Feed Sul`, `Git Sul`), versão (`Versão 1.2.3`,
`Versão 1.2.3.4`), hora, enumeração, símbolo espaçado/único nem
`www`/`vvv` no fim ou sozinhos (sondagem local sintética 63/63
recusadas, 39/39 legítimas aceitas; regressão sintética nova no
mesmo arquivo de testes, regra espelhada em `gerador/README.md`;
suíte `test_gerador_projetos` 39/39 local em árvore simulada com a
biblioteca canônica, `py_compile` ok, ruff indisponível local
declarado, CI é o gate integral na HEAD exata). Reuso: mesmo
gerador, fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes; nenhum
serviço, dependência ou dado novo. Frequência de acesso: o registro
canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de reconciliação
VTX-097); este repositório não mantém arquivo de frequência próprio,
e nenhum registro foi fabricado aqui. Pendência nomeada inalterada,
dono Samuel: VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança administrativa
nem de configuração Cloudflare; só sintético. Produtor deste
follow-up não revisa nem mescla o próprio PR.

## Correção do revisor corretor independente (rodada watchdog das 08:35)

Sondagem limitada de variantes do mesmo mecanismo, só com sintético,
sobre a HEAD do produtor reproduziu escapes e fechou no mesmo
gerador, sem ampliar escopo: esquema de aplicativo, banco ou
mensagem na forma de esquema (`vscode:exemplo`, `obsidian:exemplo`,
`tg:contato`, `signal:contato`, `zoom:exemplo`, `mongodb:exemplo`,
`s3:exemplo`, `call:1234` e afins, só com dois-pontos colado no
valor, para não sobrebloquear nome de aplicativo como rótulo —
`Zoom: Sul`, `Signal Sul`, `Discord: Canal`, `Call: Sul`), esquema
de palavra comum com ponto-e-vírgula ou pipe colado no lugar dos
dois-pontos (`data|exemplo`, `data;exemplo`, `file|documento`,
`feed;exemplo`), esquema soletrado de duas letras (`t v:canal`,
`g o:exemplo`, `i m:contato`, `w s:exemplo`) e host curto restante:
IPv4 com ponto final, parte extra ou zero à esquerda
(`127.0.0.1.`, `1.2.3.4.5`, `0177.0.0.1`), IPv4 privado/loopback
curto de três partes e loopback de duas (`192.168.1`, `10.0.1`,
`127.1`), IPv4 hexadecimal (`0x7f000001`), IPv6 completo sem
compressão com letra hexadecimal ou entre colchetes
(`fe80:0:0:0:1`, `2001:db8:0:0:0:0:0:1`, `[1:2:3:4:5:6:7:8]`) e
`localhost` com ponto final ou outra pontuação colada
(`localhost.:8080`, `localhost:8`, `localhost;8080`,
`localhost|8080`, `localhost?exemplo`), sem sobrebloquear rótulo
com espaço depois dos dois-pontos, palavra comum ou nome de
aplicativo sozinho, versão anunciada (`Versão 10.0.1`,
`Versão 1.2.3.4`), hora, enumeração nem símbolo espaçado/único
(regressão sintética nova `test_revisor35_rejeita_esquema_app_e_host_restante`,
regra espelhada em `gerador/README.md`; `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD final
exata). Reuso: mesmo gerador, fixture sintética `demo-org/*`,
biblioteca canônica `backlog_lib`, testes `unittest` e workflows
existentes; nenhum serviço, dependência ou dado novo. Frequência
de acesso: o registro canônico desta execução é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de reconciliação
VTX-097); este repositório não mantém arquivo de frequência
próprio, e nenhum registro foi fabricado aqui. VTX-097 segue
parcial nomeada, não concluída, com `em andamento` preservado na
reconciliação do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo, publicação,
segredo, dado real ou pessoal, ou mudança administrativa nem de
configuração Cloudflare; só sintético.


## Follow-up do produtor — esquemas de acesso remoto, VCS e proxy (2026-12-18)

A leitura da implementação atualizada após o PR #35 identificou um
grupo delimitado de esquemas URI ainda ausentes na lista explícita:
protocolos de acesso remoto (vnc:, rdp:, telnet:, rlogin:, rsh:),
proxy (socks:, socks4:, socks5:) e controle de versão/transferência
(svn:, svn+ssh:, hg:, hg+ssh:, cvs:, rsync:, bzr:, fossil:,
perforce:, p4:, git+ssh:, git+https:). A alteração estende a allowlist
negativa de esquemas do mesmo validador; não introduz mecanismo,
dependência, serviço ou dado novo.

Foi acrescentada a regressão sintética
test_followup8_rejeita_esquemas_acesso_remoto_vcs_e_proxy: 20
formas de esquema com valor colado devem ser recusadas e 12 rótulos
com espaço após dois-pontos ou sem dois-pontos devem continuar aceitos.
Os casos estão no manifesto temporário já usado pela suíte e não
contêm nomes, URLs ou conteúdo de clientes.

Reuso: mesmo gerador, fixture sintética demo-org/*, biblioteca
canônica backlog_lib, unittest e workflow existente; nenhuma skill,
knowledge, script ou template adicional foi necessário. A frequência
de acesso permanece no registro canônico do vtx-core
(registro/frequencia-acesso/2026-12.jsonl); este repositório não
mantém registro próprio e nenhum evento foi fabricado. Sem clone:
nenhum teste local foi executado nesta rodada; CI do PR é necessário
para validar a suíte integral na HEAD exata. A declaração de teste
não é apresentada como resultado executado.

VTX-097 permanece parcial nomeada, não concluída. Pendência inalterada,
dono Samuel: VTX-094, semana de uso real e decisão continuar/pivotar
antes de qualquer cliente ou repositório real. Sem A2, custo,
publicação, segredo, dado real/pessoal, mudança administrativa ou
alteração de configuração Cloudflare; somente dados sintéticos.

## Correção do revisor corretor independente (2026-12-18)

O CI `preview-and-generator-tests` da HEAD do produtor ficou
vermelho por sobrebloqueio: os esquemas novos tinham entrado na
lista inequívoca, cuja regra recusa também rótulo com espaço
depois dos dois-pontos, e 9 dos 12 rótulos legítimos da própria
regressão (`VNC: Sala`, `RDP: Sala`, `SVN: Projeto`, `P4: Sala`
e afins) eram recusados. A correção move os esquemas de acesso
remoto, VCS e proxy para a lista de palavra comum do mesmo
gerador: só a forma de esquema, dois-pontos (ou ponto-e-vírgula
ou pipe) colado no valor, é recusada (`vnc:exemplo`,
`svn+ssh:exemplo`, `socks5:exemplo`); rótulo com espaço e nome
sozinho (`Perforce Sul`, `Git+SSH Sul`) seguem legítimos, sem
afrouxar nenhum esquema anterior.

Na mesma correção, a sondagem limitada de variantes restantes
do mesmo mecanismo, só com sintético, reproduziu escapes da
HEAD do produtor e fechou no mesmo gerador: separador
codificado colado no valor — percentual (`contato%40exemplo`,
`file%3adocumento`, `exemplo%2ecom`), inclusive codificado
duas vezes (`contato%2540exemplo`), e entidade HTML nomeada
(`https&colon;exemplo`, `contato&commat;exemplo`,
`exemplo&period;com`) — decodificado só na cópia de detecção e
só quando colado em caractere não-espaço, `www` com dígito
seguido de valor (`www2 exemplo`), domínio com hífen na borda
do segmento (`exemplo-.com`, `Aurora-.Sul`), rótulo punycode
(`xn--exemplo`), IPv4 com octeto hexadecimal (`0x7f.0.0.1`,
`0x7f.1`), loopback octal curto (`0177.1`), ponto espaçado
(`8 . 8 . 8 . 8`) e privado/loopback com ponto-e-vírgula ou
pipe (`127;0;0;1`, `10|0|0|1`), IPv6 comprimido só de letras
hexadecimais com grupo de três ou mais (`dead::beef`,
`::ffff`), entre colchetes (`[::]`, `[a::b]`) e completo de
oito grupos só de dígitos (`1:2:3:4:5:6:7:8`), e `localhost`
com pontuação de host colada ou no fim (`localhost.`,
`localhost:`, `localhost,8080`, `localhost_8080`) e nome de
host local conhecido (`ip6-localhost`, `ip6-loopback`,
`broadcasthost`), sem sobrebloquear rótulo com espaço depois
dos dois-pontos, palavra comum ou nome de aplicativo sozinho,
versão inclusive espaçada, hora, enumeração, codificação
espaçada (`Projeto %40 Sul`, `Nota &colon; Sul`), percentual
comum (`Desconto 50%`), e-comercial de rótulo (`R&D Sul`) nem
`www2`/`xn--` sozinhos ou no fim (regressão sintética nova
`test_followup8_rejeita_separador_codificado_e_host_restante`,
55 recusadas e 42 legítimas, regra espelhada em
`gerador/README.md`; testes locais declarados no veredito,
ruff indisponível local, CI é o gate integral na HEAD final
exata). Reuso: mesmo gerador, fixture sintética `demo-org/*`,
biblioteca canônica `backlog_lib`, testes `unittest` e
workflows existentes; nenhum serviço, dependência ou dado
novo. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR
de reconciliação VTX-097); este repositório não mantém arquivo
de frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real
e decisão continuar/pivotar antes de cliente/repositório
real. Sem A2 executada, custo, publicação, segredo, dado real
ou pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Follow-up do produtor (2026-12-18, rodada das 09:50)

Sondagem limitada de variantes restantes do mesmo mecanismo, só
com sintético, sobre a main pós-PR #36 reproduziu escapes e fechou
no mesmo gerador: esquema de proxy, banco, mensagem, mídia, mapa,
editor e acesso remoto na forma de esquema, dois-pontos colado no
valor (`socks5h:exemplo`, `socks4a:exemplo`, `sqlite:exemplo`,
`cassandra:exemplo`, `cursor:exemplo`, `anydesk:exemplo`,
`maps:exemplo`, `podcast:exemplo` e afins, na lista de palavra
comum), esquema de palavra comum com fragmento ou consulta
colados ou ponto antes dos dois-pontos (`file#documento`,
`feed?exemplo`, `file.:documento`), entidade HTML com zeros à
esquerda (`exemplo&#0046;com`, `localhost&#0058;8080`,
`contato&#x0040;exemplo`) ou sem ponto-e-vírgula
(`https&colon exemplo`, `file&#58documento`,
`contato&#64exemplo`, nomeada só quando o que segue não é
letra/dígito, para não comer `&colonial`/`&ampersand`) e entidade
de sublinhado/asterisco (`mailto&lowbar;contato`,
`https&ast;exemplo`), separador codificado colado em um só lado
(`contato%40 exemplo`, `contato %40exemplo`,
`https&colon; exemplo`; espaçado dos dois lados segue legítimo),
escape literal de separador colado (`\u0040`, `\x3a`, `\u002e`),
`www` com vários dígitos seguido de valor (`www22 exemplo`,
`www2026 exemplo`) e `localhost` com dígito
(`localhost6:8080`, `localhost6.`), sem sobrebloquear rótulo com
espaço depois dos dois-pontos (`Cursor: Sul`, `Maps: Sul`,
`Feed.: Sul`, `Localhost6: Sul`), nome sozinho ou palavra comum
(`Podcast Sul`, `SQLite Sul`), versão, hora, enumeração,
codificação espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &colon; Sul`), percentual comum, atribuição
(`Data=2026`) nem `www`/`localhost` com dígito sozinhos ou no fim
(regressão sintética nova
`test_followup9_rejeita_esquema_restante_e_entidade_sem_ponto_virgula`,
79 recusadas e 47 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 43/43 local em
árvore simulada com a biblioteca canônica, `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD final
exata). Reuso: mesmo gerador, fixture sintética `demo-org/*`,
biblioteca canônica `backlog_lib`, testes `unittest` e workflows
existentes; nenhuma skill, knowledge, script ou template
adicional foi necessário e nenhum serviço, dependência ou dado
novo entrou. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real.
Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Correção do revisor corretor independente (2026-12-18, rodada das 09:50)

Sondagem limitada de variantes do mesmo mecanismo, só com sintético,
reproduziu escapes da HEAD do produtor e fechou no mesmo gerador:
esquema restante de editor, mensagem, mídia, mapa, proxy/VPN,
carteira, banco e acesso remoto na forma de esquema
(`atom:exemplo`, `telegram:contato`, `wireguard:exemplo` e afins,
na lista de palavra comum), caminho ou separador raro colado em
esquema de palavra comum (`file/documento`, `file\documento`,
`file~documento`, `file^documento`, `file*documento`,
`file..:documento`, inclusive via entidade `file&ast;documento` e
`file&sol;documento`), entidade nomeada restante
(`https&equals;exemplo`, `https&lpar;exemplo`,
`https&Tab;exemplo`, `https&NewLine;exemplo`), espaço codificado
colado (`https&#32;exemplo`, `https%20exemplo`, `https%09exemplo`,
`www&#32;exemplo`, escape literal de espaço), escape octal
(`\100`, `\072`, `\056`), percentual unicode (`%u0040`, `%u003a`),
`localhost` com hífen e porta (`localhost-8080`,
`localhost6-8080`, `local-host:8080`) e `www` grafado com v
seguido de valor (`wvw exemplo`, `vwv exemplo`), transporte VCS
extensível (`git+foo:exemplo`, `svn+foo:exemplo`), percentual
aninhado em várias camadas (`contato%25252540exemplo`), octeto
binário (`127.0b0.0.1`) e IPvFuture entre colchetes
(`[v1.exemplo]`) — casos da frente concorrente do PR #38,
fechado sem merge, reconciliados sem duplicar —, sem sobrebloquear
rótulo com espaço depois dos dois-pontos (`Cursor: Sul`,
`Atom: Sul`, `Telegram: Sul`, `Feed..: Sul`), palavra comum ou
nome sozinho (`Podcast Sul`, `SQLite Sul`), versão, hora,
enumeração, atribuição (`Data=2026`, `file&equals;documento`),
codificação espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &colon; Sul`), espaço codificado virando rótulo com espaço
(`Cursor&#32;Sul`, `Nota&Tab;Sul` — a sintaxe da entidade não vira
separador repetido na cópia de detecção) nem pontuação de rótulo
(`Feed!Sul`, `Feed+Sul`, `Feed_Sul`, `Arquivo/Sul`) (regressão
sintética nova
`test_followup10_rejeita_entidade_restante_e_espaco_codificado`,
87 recusadas e 55 legítimas, regra espelhada em
`gerador/README.md`; sondagem local do validador e `py_compile`
ok, ruff indisponível local declarado, CI é o gate integral na
HEAD final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes `unittest`
e workflows existentes; nenhuma skill, knowledge, script ou
template adicional foi necessário e nenhum serviço, dependência
ou dado novo entrou. Frequência de acesso: o registro canônico é
o do `vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR
de reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real.
Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Follow-up do produtor (2026-12-18, rodada das 09:50, pós-PR #37)

Sondagem limitada de variantes restantes do mesmo mecanismo, só
com sintético, sobre a main pós-PR #37 (`ca678ad`, merge do
follow-up anterior, nenhum PR aberto no `vtx-acompanhamento` ao
produzir) reproduziu escapes e fechou no mesmo gerador: esquema
registrado ou de aplicativo restante na forma de esquema,
dois-pontos colado no valor (`aim:contato`, `content:exemplo`,
`did:exemplo`, `gemini:exemplo`, `linear:exemplo`,
`instagram:exemplo`, `nextcloud:exemplo` e afins, na lista de
palavra comum), transporte extensível de qualquer esquema
conhecido (`https+foo:exemplo`, `ftp+foo:exemplo`,
`https-foo:exemplo`, `file-foo:documento`), entidade nomeada em
outra caixa (`https&COLON;exemplo`, `contato&COMMAT;exemplo`,
`exemplo&Period;com`, `https&TAB;exemplo`) ou restante
(`https&verbar;exemplo`, `mailto&UnderBar;contato`,
`https&midast;exemplo`), `www` com quatro ou mais letras ou
sublinhado espaçado (`wwww exemplo`, `vvvv exemplo`,
`www_ exemplo`), `localhost` com porta espaçada
(`localhost: 8080`, `localhost :443`), IPv4 curto com ponto
final (`127.1.`, `10.0.1.`, `192.168.1.`) ou
privado/loopback com sublinhado ou hífen no lugar do ponto
(`127_0_0_1`, `10-0-0-1`, `172_16_0_1`, `192-168-1`) e endereço
MAC (`00:11:22:33:44:55`, `aa-bb-cc-dd-ee-ff`), sem
sobreloquear rótulo com espaço depois dos dois-pontos
(`Content: Sul`, `Notes: Sul`, `Max: Sul`, `Wire: Sul`,
`Localhost: Sul`), palavra comum ou nome sozinho (`Wire Sul`,
`Max Sul`), versão inclusive anunciada com ponto final
(`Versão 10.0.1.`), hora (`Hora 12:30:45`), ano
(`Localhost: 2026`, `Localhost 2026`), enumeração, atribuição
(`Data=2026`), codificação espaçada dos dois lados
(`Projeto %40 Sul`, `Nota &colon; Sul`), espaço codificado
virando rótulo com espaço (`Cursor&#32;Sul`, `Nota&TAB;Sul`),
palavra que começa como entidade (`&colonial Sul`,
`&ampersand Sul`) nem pontuação de rótulo (`Feed!Sul`,
`Feed+Sul`, `Arquivo/Sul`, `Git+SSH Sul`, `Feed-Sul: Norte`)
(regressão sintética nova
`test_followup11_rejeita_esquema_registrado_e_entidade_caixa`,
217 recusadas e 86 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 45/45 local
em árvore simulada com a biblioteca canônica, `py_compile` ok,
ruff indisponível local declarado, CI é o gate integral na
HEAD final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill, knowledge,
script ou template adicional foi necessário e nenhum serviço,
dependência ou dado novo entrou. Frequência de acesso: o
registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real.
Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Correção do revisor independente (2026-12-18, rodada das 09:50)

Sondagem limitada de variantes do mesmo mecanismo, só com
sintético, sobre a HEAD do produtor reproduziu escapes e
fechou no mesmo gerador: esquema registrado ou de aplicativo
restante na forma de esquema (`acct:exemplo`,
`coaps:exemplo`, `rtp:exemplo`, `weather:exemplo`,
`firefox:exemplo`, `tailscale:exemplo`, `warp:exemplo` e
afins, na lista de palavra comum), entidade real restante do
mesmo separador (`https&frasl;exemplo`,
`https&setminus;exemplo`, `https&ratio;exemplo`,
`https&proportion;exemplo`), `localhost` com pontuação e
porta espaçada (`localhost; 8080`, `localhost, 8080`,
`localhost_ 8080`), IPv4 curto com sublinhado ou hífen
(`127_1`, `10_0_1`, `127-0-1`, `10-0-1`) e endereço MAC com
sublinhado ou agrupado (`00_11_22_33_44_55`,
`0011:2233:4455`), sem sobrebloquear rótulo com espaço
depois dos dois-pontos (`Acct: Sul`, `Weather: Sul`,
`Warp: Sul`, `Content: Sul`, `Max: Sul`, `Wire: Sul`),
palavra comum ou nome sozinho, versão inclusive anunciada
com ponto final (`Versão 10.0.1.`), hora (`Hora 12:30:45`),
ano (`Localhost: 2026`, `Localhost, 2026`), enumeração,
placar (`Placar 10-1`), atribuição (`Data=2026`),
codificação espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &frasl; Sul`, `Nota &colon; Sul`), espaço codificado
virando rótulo com espaço (`Cursor&#32;Sul`,
`Nota&TAB;Sul`) nem pontuação de rótulo (`Feed!Sul`,
`Feed+Sul`, `Arquivo/Sul`, `Git+SSH Sul`) (regressão
sintética nova
`test_followup12_rejeita_esquema_restante_e_entidade_real`,
107 recusadas e 42 legítimas, regra espelhada em
`gerador/README.md`; sondagem local e `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD
final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill,
knowledge, script ou template adicional foi necessário e
nenhum serviço, dependência ou dado novo entrou. Frequência
de acesso: o registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo
de frequência próprio, e nenhum registro foi fabricado
aqui. VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core.
Pendência nomeada inalterada, dono Samuel: VTX-094, semana
de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.

## Follow-up do produtor (2026-12-18, rodada das 09:50, pós-PR #39)

Sondagem limitada de variantes restantes do mesmo mecanismo, só
com sintético, sobre a main pós-PR #39 (`fc157df`, merge do
follow-up anterior, nenhum PR aberto no `vtx-acompanhamento` ao
produzir) reproduziu escapes e fechou no mesmo gerador: esquema
registrado ou de aplicativo restante na forma de esquema,
dois-pontos colado no valor (`dntp:exemplo`, `vls:exemplo`,
`safari:exemplo`, `teams:exemplo`, `dropbox:exemplo`,
`minecraft:exemplo`, `orientdb:exemplo`, `messenger:exemplo`,
`plex:exemplo`, `mapbox:exemplo`, `zcash:exemplo`,
`logmein:exemplo` e afins, na lista de palavra comum), entidade
real restante do mesmo separador (`https&parallel;exemplo`,
`https&middot;exemplo`, `https&lbrace;exemplo`,
`https&mdash;exemplo`, `https&prime;exemplo`,
`mailto&parallel;contato`), `localhost` com outra pontuação na
porta, colada ou espaçada (`localhost+8080`, `localhost=8080`,
`localhost~ 8080`, `localhost. 8080`) ou grafia
`local_host`/`localdomain` (`local_host:8080`,
`localdomain:8080`), MAC/EUI-64 com hífen ou sublinhado
(`aa-bb-cc-dd-ee-ff-00-11`, `aa_bb_cc_dd_ee_ff_00_11`) e agrupado
com hífen ou sublinhado (`aabb-ccdd-eeff`, `aabb_ccdd_eeff`,
`0011_2233_4455`) e IPv4 privado/loopback com outro separador
(`127+0+0+1`, `10~0~0~1`, `192*168*1*1`, `127/0/0/1`,
`10=0=0=1`, curto de três partes `10+0+1`), dois-pontos
(`127:0:0:1`, `192:168:1:1`, `127:1`) ou separador espaçado
(`127 - 0 - 0 - 1`, `127 _ 0 _ 0 _ 1`, `127 , 0 , 0 , 1`), sem
sobreloquear rótulo com espaço depois dos dois-pontos
(`Safari: Sul`, `Teams: Sul`, `Origin: Sul`, `Mega: Sul`,
`Localdomain: Sul`), palavra comum ou nome sozinho, versão
inclusive anunciada com ponto final (`Versão 10.0.1.`), hora
(`Hora 12:30:45`, `Hora 10:0:1`, `10:20:30:40`), ano (`Localhost: 2026`,
`Localhost. 2026`, `Localhost+ 2026`), enumeração, placar
(`Placar 10-1`, `Placar 10 - 1`), soma de duas partes
(`Soma 127+1`), atribuição (`Data=2026`), codificação espaçada
dos dois lados (`Projeto %40 Sul`, `Nota &middot; Sul`,
`Nota &parallel; Sul`), espaço codificado virando rótulo com
espaço (`Cursor&#32;Sul`, `Nota&TAB;Sul`) nem pontuação de
rótulo (`Feed&middot;Sul`, `Feed!Sul`, `Feed+Sul`,
`Arquivo/Sul`, `Git+SSH Sul`) (regressão sintética nova
`test_followup13_rejeita_esquema_restante_e_separador_host`,
238 recusadas e 60 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 47/47 local em
árvore simulada com a biblioteca canônica, `py_compile` ok,
ruff indisponível local declarado, CI é o gate integral na
HEAD final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill, knowledge,
script ou template adicional foi necessário e nenhum serviço,
dependência ou dado novo entrou. Frequência de acesso: o
registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real.
Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Correção do revisor (2026-12-18, rodada das 09:50)

Sondagem limitada de variantes restantes do mesmo mecanismo, só
com sintético, sobre a HEAD do produtor reproduziu escapes e
fechou no mesmo gerador: esquema de banco, busca, nuvem, mídia,
jogo, editor, reunião, carteira e acesso remoto restante na
forma de esquema, dois-pontos colado no valor
(`couchbase:exemplo`, `box:exemplo`, `stremio:exemplo`,
`kate:exemplo`, `zoomus:exemplo` e afins, na lista de palavra
comum), entidade real de símbolo, matemática ou moeda
(`https&infin;exemplo`, `https&ne;exemplo`,
`https&times;exemplo`, `https&copy;exemplo`,
`https&euro;exemplo`, `mailto&infin;contato`), `localhost` com
fechamento ou separador repetido na porta ou antes dos
dois-pontos (`localhost)8080`, `localhost] 8080`,
`localhost--8080`, `localhost..8080`, `localhost..:8080`,
`localhost-:8080`) e nome `loopback` com porta
(`loopback:8080`), MAC/EUI-64 e agrupado com mais ou espaço
entre os grupos (`aa+bb+cc+dd+ee+ff`, `aa bb cc dd ee ff`,
`aabb+ccdd+eeff`, `aabb ccdd eeff`) e IPv4 privado/loopback com
colchete ou aspas colados (`127(0(0(1`, `127[0[0[1`,
`127'0'0'1`) ou separador espaçado (`127 + 0 + 0 + 1`,
`127 / 0 / 0 / 1`, `127 * 0 * 0 * 1`, `127 = 0 = 0 = 1`,
dois-pontos espaçados só no privado não-hora
`127 : 0 : 0 : 1`, `192 : 168 : 1 : 1`), sem sobrebloquear
rótulo com espaço depois dos dois-pontos (`Box: Sul`,
`Spark: Sul`, `Kate: Sul`, `Chime: Sul`, `Loopback: Sul`),
palavra comum ou nome sozinho, versão inclusive anunciada com
ponto final (`Versão 10.0.1.`), hora inclusive espaçada
(`Hora 12:30:45`, `Hora 10:0:1`, `10:20:30:40`,
`Hora 12 : 30 : 45`, `10 : 20 : 30 : 40`), ano
(`Localhost: 2026`, `Localhost) 2026`, `Loopback: 2026`),
enumeração, placar (`Placar 10-1`, `Placar 10 - 1`), soma de
duas partes (`Soma 127+1`, `Soma 127 + 1`), atribuição
(`Data=2026`), codificação espaçada dos dois lados
(`Projeto %40 Sul`, `Nota &infin; Sul`), espaço codificado
virando rótulo com espaço (`Cursor&#32;Sul`, `Nota&TAB;Sul`)
nem pontuação de rótulo (`Feed&infin;Sul`, `Feed!Sul`,
`Feed+Sul`, `Arquivo/Sul`, `Git+SSH Sul`) (regressão sintética
nova `test_followup14_rejeita_esquema_entidade_e_separador_host`,
148 recusadas e 53 legítimas, regra espelhada em
`gerador/README.md`; sondagem local e `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD
final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill, knowledge,
script ou template adicional foi necessário e nenhum serviço,
dependência ou dado novo entrou. Frequência de acesso: o
registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real.
Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Follow-up do produtor (2026-12-18, rodada das 09:50)

Sondagem limitada de variantes restantes do mesmo mecanismo, só
com sintético, sobre a main pós-PR #40 (`61004a4`, merge do
follow-up anterior, nenhum PR aberto no `vtx-acompanhamento` ao
produzir) reproduziu escapes e fechou no mesmo gerador: esquema
de produtividade, terminal, nuvem, mídia, jogo, editor,
carteira, acesso remoto, reunião, backup, navegador e
serviço/host local restante na forma de esquema, dois-pontos
colado no valor (`clickup:exemplo`, `airtable:exemplo`,
`vercel:exemplo`, `jitsi:exemplo`, `grafana:exemplo`,
`local:8080` e afins, na lista de palavra comum), entidade
grega, de seta, símbolo, espaço ou largura zero
(`https&alpha;exemplo`, `https&rarr;exemplo`,
`https&check;exemplo`, `https&ensp;exemplo`,
`https&zwnj;exemplo`, `mailto&alpha;contato`), `localhost` com
porta só com espaço (`localhost 8080`, `loopback 443`,
`localdomain 80`), pontuação antes dos dois-pontos
(`localhost+:8080`, `localhost):8080`, `localhost=:8080`) ou
pontuação repetida colada na porta (`localhost++8080`,
`localhost))8080`, `localhost,,8080`), MAC com e-comercial,
aspas simples ou espaço duplo entre os grupos
(`aa&bb&cc&dd&ee&ff`, `aa'bb'cc'dd'ee'ff`,
`aa  bb  cc  dd  ee  ff`, `aabb  ccdd  eeff`) ou agrupado
numérico com outro separador (`0011~2233~4455`,
`0011/2233/4455`, `0011%2233%4455`) e IPv4 privado/loopback
com separador repetido colado (`127--0--0--1`,
`127++0++0++1`, `127((0((0((1`), espaçado repetido
(`127 - - 0 - - 0 - - 1`, `127 + + 0 + + 0 + + 1`) ou só
espaço entre as quatro partes (`127 0 0 1`, `10 0 0 1`,
`172 16 0 1`), sem sobrebloquear rótulo com espaço depois dos
dois-pontos (`Airtable: Sul`, `Meet: Sul`, `Local: Sul`,
`Camera: Sul`), palavra comum ou nome sozinho, versão
inclusive espaçada e com ponto final anunciado
(`Versão 10 0 0 1`, `Versão 10.0.1.`), hora inclusive espaçada
(`Hora 12:30:45`, `Hora 12 : 30 : 45`, `10:20:30:40`), ano
(`Localhost 2026`, `Localhost: 2026`), enumeração curta
(`Localhost 12`, `Fases 1 2 3 4`), placar (`Placar 10-1`,
`Placar 10--1`), soma de duas partes (`Soma 127 + 1`,
`Soma 127++1`), atribuição (`Data=2026`), codificação espaçada
dos dois lados (`Projeto %40 Sul`, `Nota &alpha; Sul`), espaço
codificado virando rótulo com espaço (`Cursor&ensp;Sul`,
`Cursor&#32;Sul`) nem pontuação de rótulo (`Feed&alpha;Sul`,
`Feed!Sul`, `Arquivo/Sul`, `Git+SSH Sul`) (regressão sintética
nova `test_followup15_rejeita_esquema_entidade_e_espaco_host`,
453 recusadas e 77 legítimas, regra espelhada em
`gerador/README.md`; suíte local e `py_compile` registrados no
PR, ruff indisponível local declarado, CI é o gate integral na
HEAD final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill, knowledge,
script ou template adicional foi necessário e nenhum serviço,
dependência ou dado novo entrou. Frequência de acesso: o
registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real.
Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Correção do revisor corretor independente (2026-12-18, rodada das 09:50)

Sondagem limitada de variantes do mesmo mecanismo, só com
sintético, sobre a HEAD despachada do PR #41 reproduziu escapes e
fechou no mesmo gerador: esquema de produtividade/CRM, terminal,
nuvem, mídia, jogo, editor, carteira, acesso remoto, reunião,
backup, navegador e rede/host local restante na forma de esquema
(`basecamp:exemplo`, `hubspot:exemplo`, `appwrite:exemplo`,
`switch:exemplo` e afins, na lista de palavra comum), entidade
restante (`https&prod;exemplo`, `https&zwsp;exemplo`,
`https&zwnbsp;exemplo`), `localhost` com pontuação mista repetida
colada na porta (`localhost-=8080`, `localhost!.8080`,
`localhost-_8080`) e IPv4 privado/loopback com vírgula repetida
colada (`127,,0,,0,,1`), cifrão espaçado (`127 $ 0 $ 0 $ 1`),
separador espaçado repetido com cifrão, ponto ou dois-pontos
(`127 $ $ 0 $ $ 0 $ $ 1`, `127 . . 0 . . 0 . . 1`,
`127 : : 0 : : 0 : : 1`, `172 - - 16 - - 0 - - 1`) ou só
espaço duplo entre as quatro partes (`127  0  0  1`,
`192  168  1  1`), sem sobrebloquear rótulo com espaço depois
dos dois-pontos (`Basecamp: Sul`, `Hubspot: Sul`,
`Switch: Sul`), nome sozinho, entidade espaçada ou de rótulo
(`Nota &prod; Sul`, `Feed&prod;Sul`, `Cursor&zwnbsp;Sul`),
travessão de ano (`Localhost—2026`), versão inclusive espaçada
(`Versão 10  0  0  1`, `Versão 10 . . 0 . . 0 . . 1`,
`Versão 10.0.1.`), hora inclusive espaçada (`Hora 12:30:45`,
`Hora 12 : 30 : 45`), ano (`Localhost 2026`,
`Localhost: 2026`), enumeração curta (`Localhost 12`,
`Fases 1 2 3 4`), placar (`Placar 10-1`, `Placar 10--1`), soma
de duas partes (`Soma 127 + 1`, `Soma 127 $ 1`), atribuição
(`Data=2026`), codificação espaçada dos dois lados
(`Projeto %40 Sul`, `Nota &alpha; Sul`), espaço codificado
virando rótulo com espaço (`Cursor&ensp;Sul`) nem pontuação de
rótulo (`Feed&alpha;Sul`, `Feed!Sul`, `Arquivo/Sul`,
`Git+SSH Sul`) (regressão sintética nova
`test_followup16_rejeita_esquema_entidade_e_pontuacao_mista`,
170 recusadas e 60 legítimas, regra espelhada em
`gerador/README.md`; sondagem local e `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD final
exata). Reuso: mesmo gerador, fixture sintética `demo-org/*`,
biblioteca canônica `backlog_lib`, testes `unittest` e workflows
existentes; nenhuma skill, knowledge, script ou template
adicional foi necessário e nenhum serviço, dependência ou dado
novo entrou. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real.
Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

## Follow-up do produtor (2026-12-18, rodada das 12:05)

Sondagem limitada de variantes restantes do mesmo mecanismo, só
com sintético, sobre a main pós-PR #41 (`47da0b64`, nenhum PR
aberto ao produzir) reproduziu escapes e fechou no mesmo
gerador: esquema de gestão/dados, pagamento, desenvolvimento,
IA, mídia, editor/terminal e rede/casa conectada restante na
forma de esquema (`zoho:exemplo`, `stripe:exemplo`,
`github:exemplo`, `chatgpt:exemplo`, `wifi:exemplo` e afins, na
lista de palavra comum), entidade restante de seta diagonal,
símbolo, fração, sobrescrito ou letra latina acentuada
(`https&nearr;exemplo`, `https&envelope;exemplo`,
`https&frac12;exemplo`, `https&agrave;exemplo`), `localhost`
com pontuação mista ou repetida espaçada antes da porta
(`localhost - = 8080`, `localhost ! . 8080`,
`localhost -= 8080`, `localhost.. 8080`,
`localhost - - 8080`, `localhost : : 8080`,
`localhost,, 8080`), IPv4 privado/loopback com ponto misto
espaçado (`127 -. 0 -. 0 -. 1`, `127 . - 0 . - 0 . - 1`,
`192 -. 168 -. 1 -. 1`) e MAC com separador misto, repetido ou
espaçado (`aa bb-cc dd-ee ff`, `aa--bb--cc--dd--ee--ff`,
`aa - bb - cc - dd - ee - ff`, `aabb ccdd-eeff`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Wise: Sul`, `Echo: Sul`, `Chef: Sul`, `Rio: Sul`), nome
sozinho, entidade espaçada ou de rótulo (`Nota &nearr; Sul`,
`Feed&agrave;Sul`), ano espaçado (`Localhost - - 2026`,
`Localhost . . 2026`), versão inclusive com ponto misto e
ponto final (`Versão 10 -. 0 -. 0 -. 1`, `Versão 10.0.1.`),
hora inclusive espaçada (`Hora 12:30:45`,
`Hora 12 : 30 : 45`), ano (`Localhost 2026`,
`Localhost: 2026`), enumeração curta (`Localhost 12`,
`Fases 1 2 3 4`, `Fase aa bb-cc`), placar (`Placar 10-1`,
`Placar 10--1`), soma de duas partes (`Soma 127 + 1`,
`Soma 127 -. 1`), atribuição (`Data=2026`), codificação
espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &alpha; Sul`), espaço codificado virando rótulo com
espaço (`Cursor&ensp;Sul`) nem pontuação de rótulo
(`Feed&alpha;Sul`, `Feed!Sul`, `Arquivo/Sul`, `Git+SSH Sul`)
(regressão sintética nova
`test_followup17_rejeita_esquema_entidade_e_host_misto`,
166 recusadas e 63 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 51/51 local
em árvore simulada com a biblioteca canônica, `py_compile` ok,
ruff
indisponível local declarado, CI é o gate integral na HEAD
final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill, knowledge,
script ou template adicional foi necessário e nenhum serviço,
dependência ou dado novo entrou. Frequência de acesso: o
registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo de
frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core. Pendência
nomeada inalterada, dono Samuel: VTX-094, semana de uso real e
decisão continuar/pivotar antes de cliente/repositório real.
Sem A2 executada, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.

Correção do revisor independente do PR #42 (HEAD despachada
`25c34ee6028d7b33c9d959750743751909ce71a9`, CI 2/2 verde e
nenhum comentário/review ao abrir — nenhum veredito a
reconciliar ou duplicar), só com sintético: sondagem limitada
de variantes restantes do mesmo mecanismo reproduziu escapes
e fechou no mesmo gerador — esquema de gestão/RH, pagamento,
comércio, produto/dados, observabilidade, IA, conteúdo e
correio restante na forma de esquema (`netsuite:exemplo`,
`square:exemplo`, `shopify:exemplo`, `sentry:exemplo`,
`openai:exemplo`, `gmail:exemplo` e afins, na lista de
palavra comum), entidade restante de aspas, ligadura ou letra
latina acentuada (`https&lsquo;exemplo`,
`https&OElig;exemplo`, `https&aacute;exemplo`), IPv4
privado/loopback com ponto misto espaçado ou colado
(`127 ,. 0 ,. 0 ,. 1`, `127 ;. 0 ;. 0 ;. 1`,
`127-.0-.0-.1`, `192-.168-.1-.1`) e MAC com outra pontuação
espaçada, mista ou repetida (`aa , bb , cc , dd , ee , ff`,
`aa | bb | cc | dd | ee | ff`,
`aa . . bb . . cc . . dd . . ee . . ff`, `aabb , ccdd , eeff`),
sem sobrebloquear rótulo com espaço depois dos dois-pontos
(`Square: Sul`, `Front: Sul`, `Mode: Sul`, `Heap: Sul`), nome
sozinho, entidade espaçada ou de rótulo (`Nota &lsquo; Sul`,
`Feed&aacute;Sul`), versão inclusive com ponto misto e ponto
final (`Versão 10 ,. 0 ,. 0 ,. 1`, `Versão 10-.0-.0-.1`,
`Versão 10.0.1.`), hora inclusive espaçada (`Hora 12:30:45`,
`Hora 12 : 30 : 45`), ano espaçado (`Localhost - - 2026`),
ano (`Localhost 2026`, `Localhost: 2026`), enumeração curta
(`Localhost 12`, `Fases 1 2 3 4`, `Fase aa , bb , cc`), placar
(`Placar 10-1`, `Placar 10-.1`), soma de duas partes
(`Soma 127 + 1`, `Soma 127-.1`), atribuição (`Data=2026`),
codificação espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &alpha; Sul`), espaço codificado virando rótulo com
espaço (`Cursor&ensp;Sul`) nem pontuação de rótulo
(`Feed&alpha;Sul`, `Feed!Sul`, `Arquivo/Sul`, `Git+SSH Sul`)
(regressão sintética nova
`test_followup18_rejeita_esquema_entidade_e_host_misto`,
212 recusadas e 60 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 52/52
local em árvore simulada com a biblioteca canônica,
`py_compile` ok, ruff indisponível local declarado, CI é o
gate integral na HEAD final exata). Reuso: mesmo gerador,
fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes;
nenhuma skill, knowledge, script ou template adicional foi
necessário e nenhum serviço, dependência ou dado novo
entrou. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR
de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação do
core. Pendência nomeada inalterada, dono Samuel: VTX-094,
semana de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só sintético.

Follow-up pós-PR #42 (merge
`93d24a574af974b60c5da66c166069c9d35dc2ea`, nenhum PR aberto
ao produzir nem imediatamente antes da escrita), só com
sintético: sondagem limitada de variantes restantes do mesmo
mecanismo reproduziu escapes e fechou no mesmo gerador —
esquema de RH, pagamento, comércio, observabilidade, IA,
conteúdo, correio, agendamento/formulário e construtor
restante na forma de esquema (`personio:exemplo`,
`adyen:exemplo`, `wordpress:exemplo`, `grok:exemplo`,
`hey:exemplo` e afins, na lista de palavra comum), entidade
restante de fração ou letra latina estendida
(`https&frac18;exemplo`, `https&Abreve;exemplo`,
`https&IJlig;exemplo`) e MAC com pontuação mista colada
entre espaços (`aa ., bb ., cc ., dd ., ee ., ff`,
`aa .,. bb .,. cc .,. dd .,. ee .,. ff`,
`aabb ., ccdd ., eeff`), sem sobrebloquear rótulo com espaço
depois dos dois-pontos (`Personio: Sul`, `Adyen: Sul`,
`Wordpress: Sul`, `Hey: Sul`), nome sozinho, entidade
espaçada ou de rótulo (`Nota &frac18; Sul`,
`Feed&frac18;Sul`), versão inclusive com ponto misto e ponto
final (`Versão 10 ., 0 ., 0 ., 1`, `Versão 10-.0-.0-.1`,
`Versão 10.0.1.`), hora inclusive espaçada
(`Hora 12 ., 30 ., 45`, `Hora 12:30:45`,
`Hora 12 : 30 : 45`), ano espaçado (`Localhost - - 2026`),
ano (`Localhost 2026`, `Localhost: 2026`), enumeração curta
(`Localhost 12`, `Fases 1 2 3 4`, `Fase aa ., bb ., cc`),
placar (`Placar 10-1`, `Placar 10-.1`), soma de duas partes
(`Soma 127 + 1`, `Soma 127-.1`), atribuição (`Data=2026`),
codificação espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &alpha; Sul`), espaço codificado virando rótulo com
espaço (`Cursor&ensp;Sul`) nem pontuação de rótulo
(`Feed&alpha;Sul`, `Feed!Sul`, `Arquivo/Sul`, `Git+SSH Sul`)
(regressão sintética nova
`test_followup19_rejeita_esquema_entidade_e_mac_misto`,
175 recusadas e 55 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 53/53
local em árvore simulada com a biblioteca canônica,
`py_compile` ok, ruff indisponível local declarado, CI é o
gate integral na HEAD final exata). Reuso: mesmo gerador,
fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes;
nenhuma skill, knowledge, script ou template adicional foi
necessário e nenhum serviço, dependência ou dado novo
entrou. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR
de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação do
core. Pendência nomeada inalterada, dono Samuel: VTX-094,
semana de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só sintético.

Correção do revisor independente no PR #43, só com
sintético: sondagem limitada de variantes restantes do
mesmo mecanismo reproduziu escapes da HEAD despachada
`e46837c58f55491cef2ff3c98714dd7908f3cbd7` e fechou no mesmo
gerador — esquema de RH/contratação, conteúdo, atendimento,
agendamento/formulário e construtor interno restante na
forma de esquema (`remote:exemplo`, `convertkit:exemplo`,
`livechat:exemplo`, `savvycal:exemplo`, `retool:exemplo` e
afins, na lista de palavra comum) e entidade restante de
fração ou letra latina estendida (`https&frac13;exemplo`,
`https&Imacr;exemplo`, `https&napos;exemplo`), sem
sobreloquear rótulo com espaço depois dos dois-pontos
(`Remote: Sul`, `Retool: Sul`), nome sozinho, entidade
espaçada ou de rótulo (`Nota &frac13; Sul`,
`Feed&frac13;Sul`), versão inclusive com ponto misto e ponto
final, hora inclusive espaçada, ano, enumeração curta,
placar, soma de duas partes, atribuição, codificação
espaçada dos dois lados, espaço codificado virando rótulo
com espaço nem pontuação de rótulo (regressão sintética nova
`test_followup20_rejeita_esquema_e_entidade_restantes`, 35
recusadas e 32 legítimas, regra espelhada em
`gerador/README.md`; sondagem local direta do validador e
`py_compile` ok, suíte `test_gerador_projetos` 54 testes
descobertos localmente com skip declarado sem a biblioteca
canônica, ruff indisponível local declarado, CI é o gate
integral na HEAD final exata). Reuso: mesmo gerador, fixture
sintética `demo-org/*`, biblioteca canônica `backlog_lib`,
testes `unittest` e workflows existentes; nenhuma skill,
knowledge, script ou template adicional foi necessário e
nenhum serviço, dependência ou dado novo entrou. Frequência
de acesso: o registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo
de frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core.
Pendência nomeada inalterada, dono Samuel: VTX-094, semana
de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só sintético.

Follow-up VTX-097 do produtor Devi, rodada watchdog das
12:35, só com sintético, sobre a main `bea53a29` (merge do
PR #43) e nenhum PR aberto reconfirmados pela API antes de
produzir: sondagem de variantes restantes do mesmo mecanismo
reproduziu escapes e fechou no mesmo gerador — esquema de
RH/contratação, atendimento, agendamento/formulário, evento
e construtor interno restante na forma de esquema
(`jazzhr:exemplo`, `tidio:exemplo`, `youcanbookme:exemplo`,
`fillout:exemplo`, `tooljet:exemplo`, `eventbrite:exemplo` e
afins, na lista de palavra comum) e entidade restante de
letra matemática (duplo traço, script, fraktur), espaço
negativo/não separável, ligadura ou forma geométrica
(`https&Aopf;exemplo`, `https&Ascr;exemplo`,
`https&Afr;exemplo`, `https&NonBreakingSpace;exemplo`,
`https&blacksquare;exemplo`), sem sobrebloquear rótulo com
espaço depois dos dois-pontos (`Jazzhr: Sul`, `Tidio: Sul`,
`Tooljet: Sul`), nome sozinho, entidade espaçada ou de
rótulo (`Nota &Aopf; Sul`, `Feed&Aopf;Sul`), versão
inclusive com ponto misto e ponto final, hora inclusive
espaçada, ano, enumeração curta, placar, soma de duas
partes, atribuição, codificação espaçada dos dois lados,
espaço codificado virando rótulo com espaço nem pontuação
de rótulo (regressão sintética nova
`test_followup21_rejeita_esquema_e_entidade_restantes`, 223
recusadas e 34 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 55/55
local em árvore simulada com a biblioteca canônica
`backlog_lib` da main do `vtx-core`, `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD
final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill, knowledge,
script ou template adicional foi necessário e nenhum
serviço, dependência ou dado novo entrou. Frequência de
acesso: o registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo
de frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core.
Pendência nomeada inalterada, dono Samuel: VTX-094, semana
de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só sintético.

Correção do revisor independente VTX-097, rodada watchdog das
12:35, só com sintético, sobre a HEAD despachada
`27d8a14580e480475fc403edcb862fa646c757dd`: sondagem limitada
de variantes restantes do mesmo mecanismo reproduziu escapes
e fechou no mesmo gerador — esquema de recrutamento,
avaliação, desenho, projeto, correio, identidade e cofre
restante na forma de esquema (`bullhorn:exemplo`,
`figjam:exemplo`, `shortcut:exemplo`, `klaviyo:exemplo`,
`auth0:exemplo`, `bitwarden:exemplo` e afins, na lista de
palavra comum) e entidade restante de ligadura, bloco, caixa,
ângulo, letra hebraica/matemática, número, telefone ou forma
geométrica (`https&ffilig;exemplo`,
`https&blacklozenge;exemplo`, `https&angle;exemplo`,
`https&aleph;exemplo`, `https&numero;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Bullhorn: Sul`, `Figjam: Sul`, `Auth0: Sul`), nome
sozinho, entidade espaçada ou de rótulo (`Nota &ffilig; Sul`,
`Feed&ffilig;Sul`), versão inclusive com ponto misto e ponto
final, hora inclusive espaçada, ano, enumeração curta,
placar, soma de duas partes, atribuição, codificação
espaçada dos dois lados, espaço codificado virando rótulo
com espaço nem pontuação de rótulo (regressão sintética nova
`test_followup22_rejeita_esquema_e_entidade_restantes`,
99 recusadas e 34 legítimas, regra espelhada em
`gerador/README.md`; sondagem local direta do validador e
`py_compile` ok, ruff indisponível local declarado, CI é o
gate integral na HEAD final exata). Reuso: mesmo gerador,
fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes;
nenhuma skill, knowledge, script ou template adicional foi
necessário e nenhum serviço, dependência ou dado novo
entrou. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no PR
de reconciliação VTX-097); este repositório não mantém arquivo
de frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core.
Pendência nomeada inalterada, dono Samuel: VTX-094, semana
de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só sintético.

Follow-up VTX-097 do produtor Devi, rodada watchdog das
12:35, só com sintético, sobre a main `93ea9b34` (merge do
PR #44) e nenhum PR aberto reconfirmados pela API antes de
produzir: sondagem de variantes restantes do mesmo mecanismo
reproduziu escapes e fechou no mesmo gerador — esquema de
identidade, cofre, desenho, recrutamento, correio, projeto e
CRM restante na forma de esquema (`keycloak:exemplo`,
`1password:exemplo`, `sketch:exemplo`, `avature:exemplo`,
`brevo:exemplo`, `proofhub:exemplo` e afins, na lista de
palavra comum) e entidade restante cirílica, matemática, de
caixa, triângulo, circulada ou cópia (`https&Acy;exemplo`,
`https&bigcap;exemplo`, `https&boxDL;exemplo`,
`https&blacktriangledown;exemplo`, `https&circledR;exemplo`),
sem sobrebloquear rótulo com espaço depois dos dois-pontos
(`Keycloak: Sul`, `Sketch: Sul`, `Brevo: Sul`), nome sozinho,
entidade espaçada ou de rótulo (`Nota &Acy; Sul`,
`Feed&Acy;Sul`), versão inclusive com ponto misto e ponto
final, hora inclusive espaçada, ano, enumeração curta,
placar, soma de duas partes, atribuição, codificação
espaçada dos dois lados, espaço codificado virando rótulo
com espaço nem pontuação de rótulo (regressão sintética nova
`test_followup23_rejeita_esquema_e_entidade_restantes`, 97
recusadas e 34 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 57/57
local em árvore simulada com a biblioteca canônica
`backlog_lib` da main do `vtx-core`, `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD
final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill, knowledge,
script ou template adicional foi necessário e nenhum
serviço, dependência ou dado novo entrou. Frequência de
acesso: o registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo
de frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core.
Pendência nomeada inalterada, dono Samuel: VTX-094, semana
de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só sintético.

Correção do revisor independente VTX-097, rodada watchdog
das 12:35, só com sintético: sondagem limitada de variantes
restantes do mesmo mecanismo reproduziu escapes da HEAD
despachada e fechou no mesmo gerador — esquema de
identidade, recrutamento/HR e correio/CRM restante na forma
de esquema (`kinde:exemplo`, `magic:exemplo`,
`oyster:exemplo`, `sugarcrm:exemplo`, `capsule:exemplo` e
afins, na lista de palavra comum) e entidade restante
cirílica, matemática, diacrítica ou de seta
(`https&Dcy;exemplo`, `https&Dashv;exemplo`,
`https&DiacriticalAcute;exemplo`, `https&ddarr;exemplo`),
sem sobrebloquear rótulo com espaço depois dos dois-pontos
(`Kinde: Sul`, `Magic: Sul`, `Oyster: Sul`,
`Capsule: Sul`), nome sozinho, entidade espaçada ou de
rótulo (`Nota &Dcy; Sul`, `Feed&Dcy;Sul`), versão inclusive
com ponto misto e ponto final, hora inclusive espaçada,
ano, enumeração curta, placar, soma de duas partes,
atribuição, codificação espaçada dos dois lados, espaço
codificado virando rótulo com espaço nem pontuação de
rótulo (regressão sintética nova
`test_followup24_rejeita_esquema_e_entidade_restantes`,
82 recusadas e 36 legítimas, regra
espelhada em `gerador/README.md`; sondagem local direta do
validador e `py_compile` ok, ruff indisponível local
declarado, CI é o gate integral na HEAD final exata).
Reuso: mesmo gerador, fixture sintética `demo-org/*`,
biblioteca canônica `backlog_lib`, testes `unittest` e
workflows existentes; nenhuma skill, knowledge, script ou
template adicional foi necessário e nenhum serviço,
dependência ou dado novo entrou. Frequência de acesso: o
registro canônico é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém arquivo
de frequência próprio, e nenhum registro foi fabricado aqui.
VTX-097 segue parcial nomeada, não concluída, com
`em andamento` preservado na reconciliação do core.
Pendência nomeada inalterada, dono Samuel: VTX-094, semana
de uso real e decisão continuar/pivotar antes de
cliente/repositório real. Sem A2 executada, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só sintético.

Follow-up do produtor VTX-097, rodada watchdog das 12:35,
só com sintético: variantes restantes do mesmo mecanismo
reproduzidas e fechadas no mesmo gerador — esquema de
analítica/feature-flag, RH, financeiro/ERP, formulário e
pagamento restante na forma de esquema (`clarity:exemplo`,
`justworks:exemplo`, `xero:exemplo`, `qualtrics:exemplo`,
`stone:exemplo` e afins, na lista de palavra comum) e
entidade restante cirílica, matemática ou de relação
(`https&Ecy;exemplo`, `https&EE;exemplo`,
`https&eqsim;exemplo`, `https&erarr;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Clarity: Sul`, `Xero: Sul`, `Stone: Sul`), nome sozinho,
entidade espaçada ou de rótulo (`Nota &Ecy; Sul`,
`Feed&Ecy;Sul`), versão inclusive com ponto misto e ponto
final, hora inclusive espaçada, ano, enumeração curta,
placar, soma de duas partes, atribuição, codificação
espaçada dos dois lados, espaço codificado virando rótulo
com espaço nem pontuação de rótulo (regressão sintética
nova
`test_followup25_rejeita_esquema_e_entidade_restantes`,
82 recusadas e 36 legítimas, regra
espelhada em `gerador/README.md`; suíte
`test_gerador_projetos` 59/59 local em árvore simulada com
a biblioteca canônica `backlog_lib` da main do `vtx-core`,
`py_compile` ok, ruff indisponível local declarado, CI é o
gate integral na HEAD final exata). Reuso: mesmo gerador,
fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes;
nenhuma skill, knowledge, script ou template adicional foi
necessário e nenhum serviço, dependência ou dado novo
entrou. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no
PR de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação
do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.

Correção do revisor VTX-097, rodada watchdog das 13:05, só
com sintético: sondagem limitada de variantes do mesmo
mecanismo reproduziu escapes da HEAD despachada e fechou no
mesmo gerador — esquema de atendimento/telefonia/mensagem,
suporte/produto, assinatura, RH/folha e ERP restante na
forma de esquema (`liveperson:exemplo`, `genesys:exemplo`,
`docusign:exemplo`, `paychex:exemplo`,
`dynamics365:exemplo` e afins, na lista de palavra comum) e
entidade restante cirílica, de forma, matemática ou de
relação (`https&Fcy;exemplo`,
`https&FilledSmallSquare;exemplo`, `https&fork;exemplo`,
`https&frown;exemplo`), sem sobrebloquear rótulo com espaço
depois dos dois-pontos (`Liveperson: Sul`, `Docusign: Sul`,
`Paychex: Sul`), nome sozinho, entidade espaçada ou de
rótulo (`Nota &Fcy; Sul`, `Feed&Fcy;Sul`), versão inclusive
com ponto misto e ponto final, hora inclusive espaçada,
ano, enumeração curta, placar, soma de duas partes,
atribuição, codificação espaçada dos dois lados, espaço
codificado virando rótulo com espaço nem pontuação de
rótulo (regressão sintética nova
`test_followup26_rejeita_esquema_e_entidade_restantes`,
57 recusadas e 36 legítimas, regra espelhada em
`gerador/README.md`; sondagem local direta do validador e
`py_compile` ok, ruff indisponível local declarado, CI é o
gate integral na HEAD final exata). Reuso: mesmo gerador,
fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes;
nenhuma skill, knowledge, script ou template adicional foi
necessário e nenhum serviço, dependência ou dado novo
entrou. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no
PR de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação
do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.


Correção do revisor VTX-097, redespacho da rodada watchdog das
13:50, só com sintético: o revisor anterior já havia empurrado a
correção follow-up 26 na HEAD
`82fa2ef4b2b0c653b3dbb1de433250d0b01b8c6f` (CI 2/2 verde, 0
comentários/reviews ao reconciliar — nenhum veredito a duplicar);
sondagem limitada de variantes do mesmo mecanismo reproduziu
escapes dessa HEAD e fechou no mesmo gerador — esquema de CMS
headless e agendamento/produtividade restante na forma de
esquema (`hygraph:exemplo`, `datocms:exemplo`, `cal:exemplo`,
`motion:exemplo` e afins, na lista de palavra comum) e entidade
restante cirílica, grega, matemática ou de relação
(`https&Gcy;exemplo`, `https&gEl;exemplo`,
`https&gtrsim;exemplo`, `https&harrw;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Hygraph: Sul`, `Cal: Sul`, `Motion: Sul`), nome sozinho,
entidade espaçada ou de rótulo (`Nota &Gcy; Sul`,
`Feed&Gcy;Sul`), versão inclusive com ponto misto e ponto
final, hora inclusive espaçada, ano, enumeração curta, placar,
soma de duas partes, atribuição, codificação espaçada dos dois
lados, espaço codificado virando rótulo com espaço nem
pontuação de rótulo (regressão sintética nova
`test_followup27_rejeita_esquema_e_entidade_restantes`,
39 recusadas e 36 legítimas, regra espelhada em
`gerador/README.md`; sondagem local direta do validador e
`py_compile` ok, ruff indisponível local declarado, CI é o
gate integral na HEAD final exata). Reuso: mesmo gerador,
fixture sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes;
nenhuma skill, knowledge, script ou template adicional foi
necessário e nenhum serviço, dependência ou dado novo
entrou. Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no
PR de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação
do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.

Follow-up do produtor VTX-097, rodada watchdog das 13:50,
frente liberada pelo merge do PR #46 parcial nomeada
(`177f4ffac1c6ca4c9a646d61e8be3883b9d6e8f6`), só com
sintético: sondagem limitada de variantes restantes do
mesmo mecanismo (60 casos) reproduziu escapes e fechou no
mesmo gerador — esquema de CMS/construtor, agendamento,
bem-estar e serviços locais restante na forma de esquema
(`builder:exemplo`, `tina:exemplo`, `when2meet:exemplo`,
`fresha:exemplo`, `houzz:exemplo`, `booksy:exemplo` e
afins, na lista de palavra comum) e entidade restante
cirílica, diacrítica, matemática ou de relação
(`https&HARDcy;exemplo`, `https&Hacek;exemplo`,
`https&half;exemplo`, `https&homtht;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Builder: Sul`, `Fresha: Sul`, `Houzz: Sul`), nome
sozinho, entidade espaçada ou de rótulo
(`Nota &HARDcy; Sul`, `Feed&HARDcy;Sul`), versão inclusive
com ponto misto e ponto final, hora inclusive espaçada,
ano, enumeração curta, placar, soma de duas partes,
atribuição, codificação espaçada dos dois lados, espaço
codificado virando rótulo com espaço nem pontuação de
rótulo (regressão sintética nova
`test_followup28_rejeita_esquema_e_entidade_restantes`,
26 recusadas e 34 legítimas, regra espelhada em
`gerador/README.md`; suíte `test_gerador_projetos` 62/62
local em árvore simulada com a biblioteca canônica
`backlog_lib` da main do `vtx-core`, `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD
final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill,
knowledge, script ou template adicional foi necessário e
nenhum serviço, dependência ou dado novo entrou.
Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no
PR de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação
do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.

Correção do revisor corretor independente VTX-097, rodada
watchdog das 13:50, sobre a HEAD do produtor
(`b9e8a472d567693ad2a84df788a8d5f0b962213b`), só com
sintético: sondagem limitada de variantes restantes do
mesmo mecanismo (40 casos) reproduziu escapes e fechou no
mesmo gerador — esquema de construtor, bem-estar e serviços
locais restante na forma de esquema (`duda:exemplo`,
`glofox:exemplo`, `taskrabbit:exemplo`, `phorest:exemplo`
e afins, na lista de palavra comum) e entidade restante
cirílica, matemática ou de relação (`https&Icy;exemplo`,
`https&imath;exemplo`, `https&iprod;exemplo`,
`https&isinsv;exemplo`), sem sobrebloquear rótulo com
espaço depois dos dois-pontos (`Duda: Sul`, `Glofox: Sul`,
`Taskrabbit: Sul`, `Phorest: Sul`), nome sozinho, entidade
espaçada ou de rótulo (`Nota &Icy; Sul`, `Feed&Icy;Sul`),
versão, hora, ano, enumeração curta, placar, soma,
atribuição, codificação espaçada nem espaço codificado
(regressão sintética nova
`test_followup29_rejeita_esquema_e_entidade_restantes`,
20 recusadas e 20 legítimas, regra espelhada em
`gerador/README.md`; testes focados follow-up 28/29 locais
em árvore simulada com a biblioteca canônica
`backlog_lib` da main do `vtx-core`, `py_compile` ok, ruff
indisponível local declarado, CI é o gate integral na HEAD
final exata). Reuso: mesmo gerador, fixture sintética
`demo-org/*`, biblioteca canônica `backlog_lib`, testes
`unittest` e workflows existentes; nenhuma skill,
knowledge, script ou template adicional foi necessário e
nenhum serviço, dependência ou dado novo entrou.
Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no
PR de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação
do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.

Follow-up 30 do produtor VTX-097, rodada watchdog das
14:20, frente liberada pelo merge do PR #47 parcial
nomeada (`8a6266c3d564dc422d5cca567a58e488d7dc1b33`), só
com sintético: sondagem limitada de variantes restantes
do mesmo mecanismo (43 casos) reproduziu escapes e fechou
no mesmo gerador — esquema de agendamento, bem-estar/saúde
e restaurante restante na forma de esquema
(`schedulicity:exemplo`, `strava:exemplo`, `calm:exemplo`,
`opentable:exemplo` e afins, na lista de palavra comum) e
entidade restante cirílica ou matemática
(`https&Jcy;exemplo`, `https&jmath;exemplo`,
`https&kappav;exemplo`), sem sobrebloquear rótulo com
espaço depois dos dois-pontos (`Schedulicity: Sul`,
`Strava: Sul`, `Calm: Sul`, `Opentable: Sul`), nome
sozinho, entidade espaçada ou de rótulo (`Nota &Jcy; Sul`,
`Feed&Jcy;Sul`), versão, hora, ano, enumeração curta,
placar, soma, atribuição, codificação espaçada nem espaço
codificado (regressão sintética nova
`test_followup30_rejeita_esquema_e_entidade_restantes`, 21
recusadas e 22 legítimas, regra espelhada em
`gerador/README.md`). Reuso: mesmo gerador, fixture
sintética `demo-org/*`, biblioteca canônica `backlog_lib`,
testes `unittest` e workflows existentes; nenhuma skill,
knowledge, script ou template adicional foi necessário e
nenhum serviço, dependência ou dado novo entrou.
Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no
PR de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação
do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.

Follow-up 31 do revisor corretor independente VTX-097,
rodada watchdog das 14:20, só com sintético: sondagem
limitada de variantes restantes do mesmo mecanismo
reproduziu escapes da HEAD despachada
(`ff9592dd82471f5d5c36ac9e01e7872f2c865f17`) e fechou no
mesmo gerador — esquema de restaurante e bem-estar/saúde
restante na forma de esquema (`sevenrooms:exemplo`,
`yelp:exemplo`, `noom:exemplo`, `fitbit:exemplo` e afins,
na lista de palavra comum) e entidade restante cirílica,
matemática ou de relação (`https&Lcy;exemplo`,
`https&langd;exemplo`, `https&leq;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Sevenrooms: Sul`, `Yelp: Sul`, `Noom: Sul`,
`Fitbit: Sul`), nome sozinho, entidade espaçada ou de
rótulo (`Nota &Lcy; Sul`, `Feed&Lcy;Sul`), versão, hora,
ano, enumeração curta, placar, soma, atribuição,
codificação espaçada nem espaço codificado (regressão
sintética nova
`test_followup31_rejeita_esquema_e_entidade_restantes`, 21
recusadas e 22 legítimas, regra espelhada em
`gerador/README.md`). Reuso: mesmo gerador, fixture
sintética `demo-org/*`, biblioteca canônica `backlog_lib`,
testes `unittest` e workflows existentes; nenhuma skill,
knowledge, script ou template adicional foi necessário e
nenhum serviço, dependência ou dado novo entrou.
Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no
PR de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação
do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.

Follow-up 32 do produtor VTX-097, rodada watchdog das
14:20, frente liberada pelo merge do PR #48 parcial
nomeada (`37dbb866b5c4f4761571aa65e160a3a8cb7b32ec`), só
com sintético: sondagem limitada de variantes restantes
do mesmo mecanismo (43 casos) reproduziu escapes e fechou
no mesmo gerador — esquema de viagem/hospedagem e entrega
restante na forma de esquema (`tripadvisor:exemplo`,
`booking:exemplo`, `airbnb:exemplo`, `ifood:exemplo` e
afins, na lista de palavra comum) e entidade restante
cirílica, matemática ou de relação (`https&Mcy;exemplo`,
`https&Map;exemplo`, `https&mnplus;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Tripadvisor: Sul`, `Booking: Sul`, `Airbnb: Sul`,
`Ifood: Sul`), nome sozinho, entidade espaçada ou de
rótulo (`Nota &Mcy; Sul`, `Feed&Mcy;Sul`), versão, hora,
ano, enumeração curta, placar, soma, atribuição,
codificação espaçada nem espaço codificado (regressão
sintética nova
`test_followup32_rejeita_esquema_e_entidade_restantes`, 21
recusadas e 22 legítimas, regra espelhada em
`gerador/README.md`). Reuso: mesmo gerador, fixture
sintética `demo-org/*`, biblioteca canônica `backlog_lib`,
testes `unittest` e workflows existentes; nenhuma skill,
knowledge, script ou template adicional foi necessário e
nenhum serviço, dependência ou dado novo entrou.
Frequência de acesso: o registro canônico é o do
`vtx-core` (`registro/frequencia-acesso/2026-12.jsonl`, no
PR de reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na reconciliação
do core. Pendência nomeada inalterada, dono Samuel:
VTX-094, semana de uso real e decisão continuar/pivotar
antes de cliente/repositório real. Sem A2, custo,
publicação, segredo, dado real ou pessoal, ou mudança
administrativa nem de configuração Cloudflare; só
sintético.

Revisão follow-up 33 do revisor independente VTX-097,
rodada watchdog das 14:20, só com sintético: sondagem
limitada de variantes restantes do mesmo mecanismo
reproduziu escapes da HEAD despachada e fechou no mesmo
gerador — esquema de viagem, entrega, transporte e
marketplace restante na forma de esquema
(`priceline:exemplo`, `kayak:exemplo`,
`ubereats:exemplo`, `uber:exemplo` e afins, na lista de
palavra comum) e entidade restante cirílica, matemática
ou de relação (`https&Ncy;exemplo`,
`https&ncap;exemplo`, `https&ngeq;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Priceline: Sul`, `Kayak: Sul`, `Ubereats: Sul`,
`Uber: Sul`), nome sozinho, entidade espaçada ou de
rótulo (`Nota &Ncy; Sul`, `Feed&Ncy;Sul`), versão,
hora, ano, enumeração curta, placar, soma, atribuição,
codificação espaçada nem espaço codificado (regressão
sintética nova
`test_followup33_rejeita_esquema_e_entidade_restantes`, 21
recusadas e 22 legítimas, regra espelhada em
`gerador/README.md`). Reuso: mesmo gerador, fixture
sintética `demo-org/*`, biblioteca canônica
`backlog_lib`, testes `unittest` e workflows existentes;
nenhuma skill, knowledge, script ou template adicional
foi necessário e nenhum serviço, dependência ou dado
novo entrou. Frequência de acesso: o registro canônico
é o do `vtx-core`
(`registro/frequencia-acesso/2026-12.jsonl`, no PR de
reconciliação VTX-097); este repositório não mantém
arquivo de frequência próprio, e nenhum registro foi
fabricado aqui. VTX-097 segue parcial nomeada, não
concluída, com `em andamento` preservado na
reconciliação do core. Pendência nomeada inalterada,
dono Samuel: VTX-094, semana de uso real e decisão
continuar/pivotar antes de cliente/repositório real.
Sem A2, custo, publicação, segredo, dado real ou
pessoal, ou mudança administrativa nem de configuração
Cloudflare; só sintético.
