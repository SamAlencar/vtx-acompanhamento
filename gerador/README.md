# Gerador do JSON privado — VTX-089 / VTX-097

O gerador consolida o backlog mestre e os diários do clone local de `vtx-core`, usando a implementação canônica `scripts/backlog_lib.py`. A saída é um único `plataforma.json`, classificado como **privado** e destinado ao consumo somente de leitura pela plataforma interna.

## Dependências

Python 3.12+ e PyYAML, instalado por:

    python3 -m pip install -r requirements.txt

O repositório-fonte `SamAlencar/vtx-core` deve estar clonado localmente e atualizado. Não há chamadas de rede, GitHub API, MCP ou serviços externos durante a geração.

## Execução — fonte VTX

    python3 gerador/gerar.py \
      --backlog-dir ../vtx-core/backlog \
      --backlog-lib ../vtx-core/scripts/backlog_lib.py \
      --output ../dados-privados/plataforma.json

## Catálogo de projetos e múltiplos repositórios (VTX-097)

O argumento opcional `--projetos-yaml` permite declarar projetos por código/apelido e vários repositórios por projeto. `--repos-root` aponta para uma pasta que contém snapshots locais previamente disponíveis. O gerador **não clona, descobre, consulta ou atualiza repositórios**: lê apenas os caminhos explicitamente declarados e existentes, em modo somente leitura, usando a biblioteca canônica do vtx-core.

Exemplo exclusivamente sintético:

    python3 gerador/gerar.py \
      --backlog-dir ../vtx-core/backlog \
      --backlog-lib ../vtx-core/scripts/backlog_lib.py \
      --projetos-yaml gerador/projetos.synthetic.yaml \
      --repos-root ../repos-sinteticos \
      --output ../dados-privados/plataforma.json

O exemplo `gerador/projetos.synthetic.yaml` usa nomes fictícios e não representa clientes nem repositórios reais. Cada caminho é relativo à raiz indicada; caminhos absolutos, traversal, symlinks que escapem da raiz, repositórios duplicados, URLs e identificadores inválidos são recusados. O catálogo é validado antes de ser anexado ao JSON privado. A saída inclui código, apelido, tipo, repositórios e tarefas allowlist por repositório.

Validação fail-closed do catálogo (endurecimento de 2026-12-17): apelido é rótulo curto por código — sem caractere invisível/de controle (zero-width, bidi, quebra de linha), contato, URL, documento ou telefone, e duplicidade é conferida normalizada (NFC, espaços colapsados, sem caixa). `owner/name` segue as regras do GitHub (owner de 1–39 caracteres com hífen simples; nome de até 100, sem `..`, ponto final nem sufixo `.git`). Caminho local é canônico (sem `./`, `//`, `~` ou componente com ponto/espaço final) e duplicidade de pasta é conferida também sem caixa/normalização. Snapshot sem `backlog/projeto.yaml`, com fase/tarefa malformada ou duplicada, status do mestre desconhecido, diário malformado, arquivo especial, hardlink para fora do snapshot ou YAML acima do teto é recusado com erro nomeado, sem filtrar nem coagir em silêncio. Na sanitização, campo allowlist tem tipo conferido (prioridade inteira, dependências textuais sem duplicidade), chave de mapa é validada/redigida como valor, e valor não exportável como JSON (data, binário, float não finito, surrogate) bloqueia a geração. Padrões de segredo e dado pessoal espelham `gerador/atividade.py`: detecção sobre texto normalizado sem invisíveis (Basic/Token, ASIA/AIza, chave privada em qualquer caixa, atribuição em outra grafia), documento sem formatação redigido só com dígito verificador válido e e-mail `[at]`/`arroba` redigido, sem disparar em `token_count`/`secret_scanning`. Diário do snapshot declara a data do nome do arquivo, com status válido obrigatório em cada entrada e sem id duplicado no dia (status ausente/inválido mascararia o mestre por coerção); link simbólico em qualquer componente do caminho, em `backlog/` ou nos YAML lidos é recusado mesmo apontando para dentro da raiz/snapshot; apelido também recusa domínio nu ou espaçado (inclusive com underscore e unicode); campo curto de tarefa/fase recusa controle, quebra de linha e invisível, e duplicidade de id/dependência é conferida sem caixa, dependência não leva espaço nem invisível e tarefa não depende de si mesma; apelido também recusa domínio/contato em grafia fullwidth ou com ponto unicode (U+3002/U+FF61) e duplicidade de apelido é conferida em NFKC, id de tarefa/fase/dependência/diário é identificador canônico ASCII (fullwidth e homóglifo de outro alfabeto recusados) status fora da grafia canônica (ex.: NFD) é recusado porque a biblioteca canônica o coagiria para `a fazer`, entrada de diário tem de citar id existente no mestre na grafia exata e `depende_de` do snapshot do catálogo tem de apontar para tarefa existente na grafia exata; apelido também recusa domínio com ponto médio/grego/katakana/bullet entre letras (espaçado segue separador legítimo), contato ofuscado `[at]`/`(at)`/`arroba` de rótulo único, documento/telefone em dígito circulado/sobrescrito e esquema com uma barra/contrabarra, duplicidade de apelido também fecha homóglifo cirílico/grego, `fase` de tarefa do snapshot tem de citar fase existente na grafia exata e arquivo de backlog em grafia divergente (caixa, `.yml`, dígitos fullwidth) é recusado em vez de ignorado; apelido também recusa domínio com operador bullet, vírgula ideográfica/fullwidth ou elipse entre letras, contato ofuscado `{at}`/`<at>`/`[a t]`/`℀` de rótulo único e duplicidade de apelido também fecha small caps; apelido também recusa domínio com vírgula árabe/baixa/armênia/invertida ou ponto acima entre letras, contato `at`/`a t`/`-at-`/`_at_`/`℁` e `[at]` em colchetes `【】`/`⟦⟧`/`«»`/`‹›` de rótulo único e duplicidade também fecha small caps X; apelido também recusa domínio com ponto final de outro alfabeto (siríaco, hebraico, armênio, birmanês, etíope, mongol, árabe, vai) entre letras, contato com a circulado/parentesado de rótulo único e duplicidade também fecha homóglifo cherokee/grego/cirílico restante; apelido também recusa domínio com pontuação de frase dos mesmos alfabetos (siríaco, rúnico, etíope, mongol, tibetano, khmer, vai, árabe) ou bullet entre letras, contato com A maiúsculo circulado/quadrado/parentesado ou small caps sem espaço (espaçado segue enumeração) e duplicidade também fecha sigma lunado, cirílico qa/we/u reto/ha com descendente/palochka, alfa/g latinos, armênio oh/seh, cherokee e lisu latinos; apelido também recusa domínio com pontuação de frase de outros alfabetos (devanágari, hebraico, tifinague, nko, samaritano, mandaico, tailandês, birmanês, georgiano, filipino, balinês, kayah li, javanês, cham, tai tham) entre letras (espaçado segue separador legítimo), contato com A/a e marca envolvente combinante sem espaço (espaçado segue enumeração) e duplicidade também fecha cirílico shha, grego digamma/koppa arcaico/yot e armênio seh/tiwn/vew/vo; apelido também recusa domínio com pontuação de frase dos alfabetos restantes sondados (canadense, limbu, buginês, lepcha, ol chiki, cingalês, copta antigo, lisu, vai, bamum, phags-pa, saurastra, kayah li, rejang, javanês, tai viet, meetei) entre letras, contato com A/a envolvente círculo-com-barra/tela/keycap sem espaço e duplicidade também fecha homóglifo copta; apelido também recusa domínio com qualquer pontuação de frase de outro alfabeto entre letras (inclusive alfabetos suplementares e formas que a normalização converteria em ASCII; espaçada segue separador legítimo, e apóstrofo/adaga/e-comercial não viram separador), contato com A/a em qualquer grafia e qualquer marca envolvente combinante ou A negativo circulado/quadrado sem espaço e duplicidade também fecha letra modificadora, cherokee/lisu latino, símbolo grego e armênio men/feh; apelido também recusa domínio com bullet geométrico/estrela/operador de ponto, barra partida, seção/parágrafo ou dois-pontos modificador entre letras (espaçado segue separador legítimo), contato com A alfa maiúsculo ou cherokee minúsculo e marca envolvente sem espaço e duplicidade também fecha a caixa oposta do homóglifo já mapeado (cherokee minúsculo, grego/cirílico/armênio); apelido também recusa domínio/contato com qualquer pontuação ou símbolo repetido entre segmentos sem espaço (dois-pontos, barra, cerquilha, pipe, til, moeda, coração, seta, colchete, aspa ou forma pequena; conector de rótulo — hífen/travessão, sublinhado, apóstrofo, e-comercial e mais — e símbolo espaçado ou único seguem legítimos), contato com letra de qualquer alfabeto e marca envolvente combinante sem espaço, glifo sem atribuição ou de uso privado, e duplicidade também fecha homóglifo de alfabeto não mapeado que só difere do comum em posições de outro alfabeto no mesmo tamanho (sozinho, outro alfabeto segue legítimo); corrida de separadores (`::`, `//`, `##`, `((`, `-:`) conta como um separador só entre segmentos e duplicidade também fecha dígito de outro alfabeto na posição do dígito comum (corrida única ou de conector, hora e dígito comum diferente seguem legítimos); apelido também recusa separador repetido em forma de apresentação que a normalização dobraria em letra/dígito comum (sobrescrito, circulado, romano, letra circulada/quadrada, modificadora), esquema conhecido sem barra (`https:exemplo`, `mailto:contato`), `www` com espaço ou outro separador e contato `atsign`/`at_sign` (apresentação única ou espaçada, enumeração, `Projeto WWW` e rótulo com dois-pontos de palavra comum seguem legítimos); apelido também recusa apresentação Lo/Ll/Lu que dobra em ASCII repetida entre segmentos (ordinal ª/º, ligadura, fullwidth, matemática, ℓ/K, micro), esquema conhecido inequívoco sem barra (`ssh:`, `urn:`, `javascript:`) ou com ponto-e-vírgula/espaço/dois-pontos afim, `www` com qualquer pontuação ou espaçado letra a letra e `at__sign`/`atsigns` (ordinal/enumeração, ligadura em palavra, `Git Sul`, `www` sozinho e `atsign` no fim seguem legítimos); apelido também recusa esquema de palavra comum sem barra na forma de esquema (`file:documento`, `feed:exemplo`, `geo:-23,-46`, `about:config`, `web+exemplo:valor`), esquema inequívoco restante (`sip:`, `xmpp:`, `ipfs:`, `filesystem:`) ou com outra pontuação colada (`https|exemplo`, `mailto_contato`), esquema soletrado (`m a i l t o:contato`, `h-t-t-p-s:exemplo`), `www`/`vvv` soletrado ou com hífen/sublinhado/ponto (`w-w-w exemplo`, `vvv exemplo`) e host numérico curto (`10.0.0.1`, `::1`, `localhost:8080`) (rótulo com espaço depois dos dois-pontos — `Data: 2026`, `Feed: Sul`, `Arquivo: documento` —, palavra comum sozinha, versão, hora, enumeração e `www`/`vvv` no fim ou sozinhos seguem legítimos); apelido também recusa esquema de aplicativo/banco/mensagem na forma de esquema (`vscode:`, `mongodb:`, `tg:`, `zoom:`), esquema de palavra comum com ponto-e-vírgula ou pipe colado (`data|exemplo`, `file;documento`), esquema soletrado de duas letras (`t v:canal`, `w s:exemplo`), IPv4 com ponto final, parte extra ou zero à esquerda, IPv4 privado/loopback curto (`192.168.1`, `127.1`), IPv4 hexadecimal, IPv6 completo com letra hexadecimal ou entre colchetes e `localhost` com ponto final ou outra pontuação colada (`localhost.:8080`, `localhost;8080`) (nome de aplicativo como rótulo com espaço depois dos dois-pontos — `Zoom: Sul`, `Discord: Canal` —, versão anunciada, hora e enumeração seguem legítimos); apelido também recusa separador codificado colado no valor (percentual, inclusive duplo — `contato%40exemplo`, `file%3adocumento`, `contato%2540exemplo` — e entidade HTML nomeada — `https&colon;exemplo`, `contato&commat;exemplo`), `www` com dígito seguido de valor (`www2 exemplo`), domínio com hífen na borda do segmento (`exemplo-.com`), rótulo punycode (`xn--exemplo`), IPv4 com octeto hexadecimal ou octal curto, ponto espaçado ou ponto-e-vírgula/pipe (`0x7f.0.0.1`, `0177.1`, `8 . 8 . 8 . 8`, `127;0;0;1`), IPv6 comprimido só de letras hexadecimais ou completo de oito grupos (`dead::beef`, `[::]`, `1:2:3:4:5:6:7:8`) e `localhost` com pontuação de host colada ou no fim e nome de host local conhecido (`localhost.`, `localhost,8080`, `ip6-localhost`) (rótulo com espaço depois dos dois-pontos, palavra comum sozinha, versão inclusive espaçada, hora, enumeração, codificação espaçada — `Projeto %40 Sul`, `Nota &colon; Sul` —, percentual comum e `www2`/`xn--` sozinhos ou no fim seguem legítimos).

**Portão VTX-094:** o suporte técnico e seus testes sintéticos não ativam projetos reais de clientes. A inclusão operacional de clientes continua bloqueada até Samuel decidir continuar após a etapa de uso real da VTX-094. Não preencher o manifesto com nomes, dados, URLs privadas ou conteúdo de clientes antes desse portão.

## Atividade e handoffs (VTX-091)

A seção `atividade` do JSON privado é derivada dos diários do backlog
(eventos `status_registrado`, allowlist sem as notas livres, data com
granularidade de dia) por `gerador/atividade.py`. Handoffs entram só
por payload declarado no contrato `handoff.schema.json` do vtx-core,
fornecido localmente:

    python3 gerador/gerar.py \
      --backlog-dir ../vtx-core/backlog \
      --backlog-lib ../vtx-core/scripts/backlog_lib.py \
      --handoffs-json ../dados-privados/handoffs.json \
      --output ../dados-privados/plataforma.json

Sem `--handoffs-json`, a cobertura declara `handoffs_estado:
nao_fornecidos` (ausência de fonte não é zero handoffs). Exemplo
sintético do arquivo de entrada: `gerador/handoffs.synthetic.json`.
Contrato completo em `docs/contrato-atividade-handoffs.md`. No catálogo
de projetos (VTX-097), cada repositório ganha a própria seção
`atividade` derivada dos diários do snapshot, sem handoffs.

## Contrato

- `schema_version`: versão do documento.
- `meta`: instante UTC, fonte lógica, classificação privada, modo somente leitura e datas dos diários consolidados.
- `projeto`: visão legada VTX, fases (id/nome) e tarefas.
- `atividade`: eventos e handoffs da VTX-091 (contrato em `docs/contrato-atividade-handoffs.md`).
- `projetos` (opcional): projetos por código/apelido, tipo e lista de repositórios; cada repositório inclui fases, tarefas e diários considerados.
- Tarefas usam allowlist explícita: id, título, fase, área, prioridade, status, tamanho, dependências, responsável e notas.
- Status efetivo e precedência temporal vêm de `backlog_lib.carregar()`; o gerador não reimplementa a consolidação.
- Chaves fora da allowlist são descartadas. Padrões conhecidos de credenciais bloqueiam a geração; dados pessoais conhecidos são redigidos.

## Limites e segurança

- Somente leitura; nenhum clone ou serviço é alterado.
- A sanitização por padrões é barreira adicional, não garantia de ausência de toda informação sensível.
- Não resolve referências de segredos, não acessa APIs, não faz clone/fetch e não usa token.
- Nenhum JSON gerado é versionado. A prévia pública sintética continua separada do artefato privado.
- Sem login, publicação, deploy, token novo, MCP, serviço externo ou custo.
- O arquivo de saída precisa ficar fora da árvore do repositório e recebe permissão 0600 em POSIX.

## Testes

    VTX_CORE_BACKLOG_LIB=../vtx-core/scripts/backlog_lib.py \
      python3 -m unittest discover -s tests -v

Os testes usam backlogs temporários sintéticos e a biblioteca canônica fornecida pelo clone local.


### Follow-up sintético — esquemas de acesso remoto, VCS e proxy

O mesmo bloqueio de URI sem barra também cobre protocolos de acesso
remoto (vnc:, rdp:, telnet:, rlogin:, rsh:), proxy (socks:, socks4:,
socks5:) e controle de versão/transferência (svn:, svn+ssh:, hg:,
hg+ssh:, cvs:, rsync:, bzr:, fossil:, perforce:, p4:, git+ssh:,
git+https:), somente quando o valor vem colado ao separador. Rótulos
como RDP: Sala, SVN: Projeto, Proxy: Sala e Git+SSH Sul continuam
aceitos; a regressão é exclusivamente sintética.

### Follow-up sintético — esquema restante e entidade sem ponto-e-vírgula

O mesmo bloqueio também cobre esquema de proxy, banco, mensagem,
mídia, mapa, editor e acesso remoto na forma de esquema
(`socks5h:`, `sqlite:`, `cursor:`, `anydesk:`), esquema de palavra
comum com fragmento/consulta colados ou ponto antes dos dois-pontos
(`file#documento`, `feed?exemplo`, `file.:documento`), entidade HTML
com zeros à esquerda ou sem ponto-e-vírgula (`&#0058;`,
`&colon exemplo`, `&#58documento`), separador codificado colado em
um só lado (`contato%40 exemplo`), escape literal de separador
(`\u0040`, `\x3a`), `www` com vários dígitos seguido de valor
(`www2026 exemplo`) e `localhost` com dígito (`localhost6:8080`).
Rótulo com espaço depois dos dois-pontos (`Cursor: Sul`,
`Maps: Sul`, `Feed.: Sul`), nome sozinho, versão, hora, enumeração,
codificação espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &colon; Sul`), percentual comum, atribuição (`Data=2026`),
palavra que começa como entidade (`&colonial`) e `www`/`localhost`
com dígito sozinhos ou no fim seguem legítimos; a regressão é
exclusivamente sintética.

### Follow-up sintético — entidade restante e espaço codificado

O mesmo bloqueio também cobre esquema restante de editor, mensagem,
mídia, mapa, proxy/VPN, carteira, banco e acesso remoto na forma de
esquema (`atom:`, `telegram:`, `wireguard:`), caminho ou separador
raro colado em esquema de palavra comum (`file/documento`,
`file~documento`, `file*documento`, `file..:documento`), entidade
nomeada restante (`https&equals;exemplo`, `https&Tab;exemplo`),
espaço codificado colado (`https&#32;exemplo`, `https%20exemplo`),
escape octal (`\100`, `\072`), percentual unicode (`%u0040`),
`localhost` com hífen e porta (`localhost-8080`, `local-host:8080`)
e `www` grafado com v seguido de valor (`wvw exemplo`), transporte
VCS extensível (`git+foo:exemplo`), percentual aninhado em várias
camadas (`contato%25252540exemplo`), octeto binário
(`127.0b0.0.1`) e IPvFuture entre colchetes (`[v1.exemplo]`). Rótulo com
espaço depois dos dois-pontos (`Cursor: Sul`, `Atom: Sul`,
`Feed..: Sul`), palavra comum ou nome sozinho, versão, hora,
enumeração, atribuição (`Data=2026`), codificação espaçada dos dois
lados (`Projeto %40 Sul`, `Nota &colon; Sul`), espaço codificado
virando rótulo com espaço (`Cursor&#32;Sul`) e pontuação de rótulo
(`Feed!Sul`, `Feed+Sul`, `Feed_Sul`, `Arquivo/Sul`) seguem
legítimos; a regressão é exclusivamente sintética.

### Follow-up sintético — esquema registrado e entidade em outra caixa

O mesmo bloqueio também cobre esquema registrado ou de aplicativo
restante na forma de esquema (`aim:`, `content:`, `gemini:`,
`linear:`, `instagram:`), transporte extensível de esquema
conhecido (`https+foo:exemplo`, `https-foo:exemplo`,
`file-foo:documento`), entidade nomeada em outra caixa ou restante
(`https&COLON;exemplo`, `contato&COMMAT;exemplo`,
`https&verbar;exemplo`, `mailto&UnderBar;contato`), `www` com
quatro ou mais letras ou sublinhado espaçado (`wwww exemplo`,
`vvvv exemplo`, `www_ exemplo`), `localhost` com porta espaçada
(`localhost: 8080`), IPv4 curto com ponto final (`127.1.`,
`192.168.1.`) ou privado/loopback com sublinhado ou hífen no
lugar do ponto (`127_0_0_1`, `10-0-0-1`, `172-16-0-1`) e endereço
MAC (`00:11:22:33:44:55`, `aa-bb-cc-dd-ee-ff`). Rótulo com espaço
depois dos dois-pontos (`Content: Sul`, `Notes: Sul`, `Max: Sul`,
`Wire: Sul`), palavra comum ou nome sozinho, versão inclusive com
ponto final anunciado (`Versão 10.0.1.`), hora, ano
(`Localhost: 2026`, `Localhost 2026`), enumeração, atribuição
(`Data=2026`), codificação espaçada dos dois lados
(`Projeto %40 Sul`, `Nota &colon; Sul`), espaço codificado
virando rótulo com espaço (`Cursor&#32;Sul`, `Nota&TAB;Sul`),
palavra que começa como entidade (`&colonial Sul`) e pontuação de
rótulo (`Feed!Sul`, `Feed+Sul`, `Arquivo/Sul`, `Git+SSH Sul`,
`Feed-Sul: Norte`) seguem legítimos; a regressão é exclusivamente
sintética.

### Correção do revisor — esquema restante e entidade real

O mesmo bloqueio também cobre esquema registrado ou de
aplicativo restante na forma de esquema (`acct:`, `coaps:`,
`rtp:`, `weather:`, `firefox:`, `tailscale:`, `warp:`),
entidade real restante do mesmo separador
(`https&frasl;exemplo`, `https&setminus;exemplo`,
`https&ratio;exemplo`), `localhost` com pontuação e porta
espaçada (`localhost; 8080`, `localhost, 8080`), IPv4 curto
com sublinhado ou hífen (`127_1`, `10_0_1`, `127-0-1`) e
endereço MAC com sublinhado ou agrupado
(`00_11_22_33_44_55`, `0011:2233:4455`). Rótulo com espaço
depois dos dois-pontos (`Acct: Sul`, `Weather: Sul`,
`Warp: Sul`), palavra comum ou nome sozinho, versão
inclusive com ponto final (`Versão 10.0.1.`), hora, ano
(`Localhost: 2026`, `Localhost, 2026`), enumeração, placar
(`Placar 10-1`), atribuição (`Data=2026`), codificação
espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &frasl; Sul`), espaço codificado virando rótulo com
espaço (`Cursor&#32;Sul`, `Nota&TAB;Sul`) e pontuação de
rótulo (`Feed!Sul`, `Feed+Sul`, `Arquivo/Sul`,
`Git+SSH Sul`) seguem legítimos; a regressão é
exclusivamente sintética.

### Follow-up sintético — esquema restante e separador de host

O mesmo bloqueio também cobre esquema registrado ou de aplicativo
restante na forma de esquema (`dntp:`, `safari:`, `teams:`,
`dropbox:`), entidade real restante do mesmo separador
(`https&parallel;exemplo`, `https&middot;exemplo`,
`https&lbrace;exemplo`, `https&mdash;exemplo`), `localhost` com
outra pontuação na porta ou grafia `local_host`/`localdomain`
(`localhost+8080`, `localhost= 8080`, `localhost. 8080`,
`local_host:8080`, `localdomain:8080`), MAC/EUI-64 e agrupado com
hífen ou sublinhado (`aa-bb-cc-dd-ee-ff-00-11`, `aabb-ccdd-eeff`,
`aabb_ccdd_eeff`) e IPv4 privado/loopback com outro separador,
dois-pontos ou separador espaçado (`127+0+0+1`, `10~0~0~1`,
`192*168*1*1`, `127:0:0:1`, `127 - 0 - 0 - 1`). Rótulo com espaço
depois dos dois-pontos (`Safari: Sul`, `Teams: Sul`,
`Origin: Sul`, `Mega: Sul`, `Localdomain: Sul`), palavra comum ou
nome sozinho, versão inclusive com ponto final anunciado
(`Versão 10.0.1.`), hora (`Hora 12:30:45`), ano
(`Localhost: 2026`, `Localhost. 2026`, `Localhost+ 2026`),
enumeração, placar (`Placar 10-1`), soma de duas partes
(`Soma 127+1`), atribuição (`Data=2026`), codificação espaçada
dos dois lados (`Projeto %40 Sul`, `Nota &middot; Sul`), espaço
codificado virando rótulo com espaço (`Cursor&#32;Sul`,
`Nota&TAB;Sul`) e pontuação de rótulo (`Feed!Sul`, `Feed+Sul`,
`Arquivo/Sul`, `Git+SSH Sul`) seguem legítimos; a regressão é
exclusivamente sintética.

### Follow-up sintético — esquema, entidade e separador de host restantes

O mesmo bloqueio também cobre esquema de banco, busca, nuvem,
mídia, jogo, editor, reunião, carteira e acesso remoto restante
na forma de esquema (`couchbase:`, `box:`, `stremio:`, `kate:`,
`zoomus:`), entidade real de símbolo, matemática ou moeda
(`https&infin;exemplo`, `https&ne;exemplo`,
`https&times;exemplo`, `https&copy;exemplo`), `localhost` com
fechamento ou separador repetido na porta e nome `loopback` com
porta (`localhost)8080`, `localhost--8080`, `localhost..:8080`,
`loopback:8080`), MAC com mais ou espaço entre os grupos
(`aa+bb+cc+dd+ee+ff`, `aa bb cc dd ee ff`, `aabb ccdd eeff`) e
IPv4 privado/loopback com colchete ou aspas colados ou separador
espaçado (`127(0(0(1`, `127[0[0[1`, `127 + 0 + 0 + 1`,
`127 : 0 : 0 : 1`). Rótulo com espaço depois dos dois-pontos
(`Box: Sul`, `Spark: Sul`, `Kate: Sul`, `Loopback: Sul`), palavra
comum ou nome sozinho, versão inclusive com ponto final anunciado
(`Versão 10.0.1.`), hora inclusive espaçada (`Hora 12:30:45`,
`Hora 12 : 30 : 45`, `10 : 20 : 30 : 40`), ano
(`Localhost: 2026`, `Localhost) 2026`, `Loopback: 2026`),
enumeração, placar (`Placar 10-1`), soma de duas partes
(`Soma 127 + 1`), atribuição (`Data=2026`), codificação espaçada
dos dois lados (`Projeto %40 Sul`, `Nota &infin; Sul`), espaço
codificado virando rótulo com espaço (`Cursor&#32;Sul`,
`Nota&TAB;Sul`) e pontuação de rótulo (`Feed&infin;Sul`,
`Feed!Sul`, `Arquivo/Sul`, `Git+SSH Sul`) seguem legítimos; a
regressão é exclusivamente sintética.

### Follow-up sintético — esquema, entidade e espaço de host restantes

O mesmo bloqueio também cobre esquema de produtividade,
terminal, nuvem, mídia, jogo, editor, carteira, acesso remoto,
reunião, backup, navegador e serviço/host local restante na
forma de esquema (`clickup:`, `airtable:`, `vercel:`, `jitsi:`,
`grafana:`, `local:8080`), entidade grega, de seta, símbolo,
espaço ou largura zero (`https&alpha;exemplo`,
`https&rarr;exemplo`, `https&check;exemplo`,
`https&ensp;exemplo`, `https&zwnj;exemplo`), `localhost` com
porta só com espaço, pontuação antes dos dois-pontos ou
pontuação repetida (`localhost 8080`, `loopback 443`,
`localhost+:8080`, `localhost++8080`, `localhost,,8080`), MAC
com e-comercial, aspas simples ou espaço duplo entre os grupos
ou agrupado numérico com outro separador
(`aa&bb&cc&dd&ee&ff`, `aa'bb'cc'dd'ee'ff`,
`aa  bb  cc  dd  ee  ff`, `0011~2233~4455`, `0011%2233%4455`)
e IPv4 privado/loopback com separador repetido, espaçado
repetido ou só espaço (`127--0--0--1`, `127++0++0++1`,
`127 - - 0 - - 0 - - 1`, `127 0 0 1`, `172 16 0 1`). Rótulo
com espaço depois dos dois-pontos (`Airtable: Sul`,
`Meet: Sul`, `Local: Sul`, `Camera: Sul`), palavra comum ou
nome sozinho, versão inclusive espaçada e com ponto final
anunciado (`Versão 10 0 0 1`, `Versão 10.0.1.`), hora inclusive
espaçada (`Hora 12:30:45`, `Hora 12 : 30 : 45`), ano
(`Localhost 2026`, `Localhost: 2026`), enumeração curta
(`Localhost 12`, `Fases 1 2 3 4`), placar (`Placar 10-1`,
`Placar 10--1`), soma de duas partes (`Soma 127 + 1`,
`Soma 127++1`), atribuição (`Data=2026`), codificação espaçada
dos dois lados (`Projeto %40 Sul`, `Nota &alpha; Sul`), espaço
codificado virando rótulo com espaço (`Cursor&ensp;Sul`,
`Cursor&#32;Sul`) e pontuação de rótulo (`Feed&alpha;Sul`,
`Feed!Sul`, `Arquivo/Sul`, `Git+SSH Sul`) seguem legítimos; a
regressão é exclusivamente sintética.

### Follow-up sintético — correção do revisor (esquema e pontuação mista)

O mesmo bloqueio também cobre esquema de produtividade/CRM,
terminal, nuvem, mídia, jogo, editor, carteira, acesso remoto,
reunião, backup, navegador e rede/host local restante na forma
de esquema (`basecamp:`, `hubspot:`, `appwrite:`, `switch:`),
entidade restante (`https&prod;exemplo`, `https&zwsp;exemplo`,
`https&zwnbsp;exemplo`), `localhost` com pontuação mista repetida
colada na porta (`localhost-=8080`, `localhost!.8080`,
`localhost-_8080`) e IPv4 privado/loopback com vírgula repetida
colada (`127,,0,,0,,1`), cifrão espaçado (`127 $ 0 $ 0 $ 1`),
separador espaçado repetido com cifrão, ponto ou dois-pontos
(`127 $ $ 0 $ $ 0 $ $ 1`, `127 . . 0 . . 0 . . 1`,
`127 : : 0 : : 0 : : 1`, `172 - - 16 - - 0 - - 1`) ou só
espaço duplo entre as quatro partes (`127  0  0  1`,
`192  168  1  1`). Rótulo com espaço depois dos dois-pontos
(`Basecamp: Sul`, `Hubspot: Sul`, `Switch: Sul`), nome sozinho,
entidade espaçada ou de rótulo (`Nota &prod; Sul`,
`Feed&prod;Sul`, `Cursor&zwnbsp;Sul`), travessão de ano
(`Localhost—2026`), versão inclusive espaçada
(`Versão 10  0  0  1`, `Versão 10 . . 0 . . 0 . . 1`,
`Versão 10.0.1.`), hora inclusive espaçada (`Hora 12:30:45`,
`Hora 12 : 30 : 45`), ano (`Localhost 2026`,
`Localhost: 2026`), enumeração curta (`Localhost 12`,
`Fases 1 2 3 4`), placar (`Placar 10-1`, `Placar 10--1`), soma
de duas partes (`Soma 127 + 1`, `Soma 127 $ 1`), atribuição
(`Data=2026`), codificação espaçada dos dois lados
(`Projeto %40 Sul`, `Nota &alpha; Sul`), espaço codificado
virando rótulo com espaço (`Cursor&ensp;Sul`) e pontuação de
rótulo (`Feed&alpha;Sul`, `Feed!Sul`, `Arquivo/Sul`,
`Git+SSH Sul`) seguem legítimos; a regressão
`test_followup16_rejeita_esquema_entidade_e_pontuacao_mista`
(170 recusadas e 60 legítimas) é exclusivamente
sintética.

### Follow-up sintético — esquema, entidade e host misto restantes

O mesmo bloqueio também cobre esquema de gestão/dados,
pagamento, desenvolvimento, IA, mídia, editor/terminal e
rede/casa conectada restante na forma de esquema (`zoho:`,
`stripe:`, `github:`, `chatgpt:`, `wifi:`), entidade restante
de seta diagonal, símbolo, fração, sobrescrito ou letra latina
acentuada (`https&nearr;exemplo`, `https&envelope;exemplo`,
`https&frac12;exemplo`, `https&agrave;exemplo`), `localhost`
com pontuação mista ou repetida espaçada antes da porta
(`localhost - = 8080`, `localhost ! . 8080`,
`localhost -= 8080`, `localhost.. 8080`,
`localhost - - 8080`, `localhost : : 8080`,
`localhost,, 8080`), IPv4 privado/loopback com ponto misto
espaçado (`127 -. 0 -. 0 -. 1`, `127 . - 0 . - 0 . - 1`,
`192 -. 168 -. 1 -. 1`) e MAC com separador misto, repetido
ou espaçado (`aa bb-cc dd-ee ff`, `aa--bb--cc--dd--ee--ff`,
`aa - bb - cc - dd - ee - ff`, `aabb ccdd-eeff`). Rótulo com
espaço depois dos dois-pontos (`Wise: Sul`, `Echo: Sul`,
`Chef: Sul`, `Rio: Sul`), nome sozinho, entidade espaçada ou
de rótulo (`Nota &nearr; Sul`, `Feed&agrave;Sul`), ano
espaçado (`Localhost - - 2026`, `Localhost . . 2026`), versão
inclusive com ponto misto e ponto final
(`Versão 10 -. 0 -. 0 -. 1`, `Versão 10.0.1.`), hora inclusive
espaçada (`Hora 12:30:45`, `Hora 12 : 30 : 45`), ano
(`Localhost 2026`, `Localhost: 2026`), enumeração curta
(`Localhost 12`, `Fases 1 2 3 4`, `Fase aa bb-cc`), placar
(`Placar 10-1`, `Placar 10--1`), soma de duas partes
(`Soma 127 + 1`, `Soma 127 -. 1`), atribuição (`Data=2026`),
codificação espaçada dos dois lados (`Projeto %40 Sul`,
`Nota &alpha; Sul`), espaço codificado virando rótulo com
espaço (`Cursor&ensp;Sul`) e pontuação de rótulo
(`Feed&alpha;Sul`, `Feed!Sul`, `Arquivo/Sul`, `Git+SSH Sul`)
seguem legítimos; a regressão
`test_followup17_rejeita_esquema_entidade_e_host_misto`
(166 recusadas e 63 legítimas) é exclusivamente sintética.

Correção do revisor independente do PR #42, só com sintético,
fechou no mesmo gerador variantes restantes do mesmo
mecanismo: esquema de gestão/RH, pagamento, comércio,
produto/dados, observabilidade, IA, conteúdo e correio
restante na forma de esquema (`netsuite:exemplo`,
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
(`Feed&alpha;Sul`, `Feed!Sul`, `Arquivo/Sul`, `Git+SSH Sul`);
a regressão
`test_followup18_rejeita_esquema_entidade_e_host_misto`
(212 recusadas e 60 legítimas) é exclusivamente sintética.

Follow-up pós-PR #42, só com sintético, fechou no mesmo
gerador variantes restantes do mesmo mecanismo: esquema de
RH, pagamento, comércio, observabilidade, IA, conteúdo,
correio, agendamento/formulário e construtor restante na
forma de esquema (`personio:exemplo`, `adyen:exemplo`,
`wordpress:exemplo`, `grok:exemplo`, `hey:exemplo` e afins,
na lista de palavra comum), entidade restante de fração ou
letra latina estendida (`https&frac18;exemplo`,
`https&Abreve;exemplo`, `https&IJlig;exemplo`) e MAC com
pontuação mista colada entre espaços
(`aa ., bb ., cc ., dd ., ee ., ff`,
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
(`Feed&alpha;Sul`, `Feed!Sul`, `Arquivo/Sul`,
`Git+SSH Sul`); a regressão
`test_followup19_rejeita_esquema_entidade_e_mac_misto`
(175 recusadas e 55 legítimas) é exclusivamente sintética.

Correção do revisor no PR #43, só com sintético, fechou no
mesmo gerador variantes restantes do mesmo mecanismo:
esquema de RH/contratação, conteúdo, atendimento,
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
com espaço nem pontuação de rótulo; a regressão
`test_followup20_rejeita_esquema_e_entidade_restantes`
(35 recusadas e 32 legítimas) é exclusivamente sintética.

Follow-up VTX-097 (rodada watchdog das 12:35), só com
sintético, fechou no mesmo gerador variantes restantes do
mesmo mecanismo: esquema de RH/contratação, atendimento,
agendamento/formulário, evento e construtor interno restante
na forma de esquema (`jazzhr:exemplo`, `tidio:exemplo`,
`youcanbookme:exemplo`, `fillout:exemplo`,
`tooljet:exemplo`, `eventbrite:exemplo` e afins, na lista de
palavra comum) e entidade restante de letra matemática
(duplo traço, script, fraktur), espaço negativo/não
separável, ligadura ou forma geométrica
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
de rótulo; a regressão
`test_followup21_rejeita_esquema_e_entidade_restantes`
(223 recusadas e 34 legítimas) é exclusivamente sintética.

Correção do revisor VTX-097 (rodada watchdog das 12:35), só com
sintético, fechou no mesmo gerador variantes restantes do
mesmo mecanismo: esquema de recrutamento, avaliação, desenho,
projeto, correio, identidade e cofre restante na forma de
esquema (`bullhorn:exemplo`, `figjam:exemplo`,
`shortcut:exemplo`, `klaviyo:exemplo`, `auth0:exemplo`,
`bitwarden:exemplo` e afins, na lista de palavra comum) e
entidade restante de ligadura, bloco, caixa, ângulo, letra
hebraica/matemática, número, telefone ou forma geométrica
(`https&ffilig;exemplo`, `https&blacklozenge;exemplo`,
`https&angle;exemplo`, `https&aleph;exemplo`,
`https&numero;exemplo`), sem sobrebloquear rótulo com espaço
depois dos dois-pontos (`Bullhorn: Sul`, `Figjam: Sul`,
`Auth0: Sul`), nome sozinho, entidade espaçada ou de rótulo
(`Nota &ffilig; Sul`, `Feed&ffilig;Sul`), versão inclusive com
ponto misto e ponto final, hora inclusive espaçada, ano,
enumeração curta, placar, soma de duas partes, atribuição,
codificação espaçada dos dois lados, espaço codificado
virando rótulo com espaço nem pontuação de rótulo; a
regressão `test_followup22_rejeita_esquema_e_entidade_restantes`
(99 recusadas e 34 legítimas) é exclusivamente
sintética.

Follow-up VTX-097 (rodada watchdog das 12:35), só com
sintético, fechou no mesmo gerador variantes restantes do
mesmo mecanismo: esquema de identidade, cofre, desenho,
recrutamento, correio, projeto e CRM restante na forma de
esquema (`keycloak:exemplo`, `1password:exemplo`,
`sketch:exemplo`, `avature:exemplo`, `brevo:exemplo`,
`proofhub:exemplo` e afins, na lista de palavra comum) e
entidade restante cirílica, matemática, de caixa, triângulo,
circulada ou cópia (`https&Acy;exemplo`,
`https&bigcap;exemplo`, `https&boxDL;exemplo`,
`https&blacktriangledown;exemplo`, `https&circledR;exemplo`),
sem sobrebloquear rótulo com espaço depois dos dois-pontos
(`Keycloak: Sul`, `Sketch: Sul`, `Brevo: Sul`), nome sozinho,
entidade espaçada ou de rótulo (`Nota &Acy; Sul`,
`Feed&Acy;Sul`), versão inclusive com ponto misto e ponto
final, hora inclusive espaçada, ano, enumeração curta,
placar, soma de duas partes, atribuição, codificação
espaçada dos dois lados, espaço codificado virando rótulo
com espaço nem pontuação de rótulo; a regressão
`test_followup23_rejeita_esquema_e_entidade_restantes`
(97 recusadas e 34 legítimas) é exclusivamente sintética.

Correção do revisor VTX-097 (rodada watchdog das 12:35), só
com sintético, fechou no mesmo gerador variantes restantes
do mesmo mecanismo: esquema de identidade, recrutamento/HR
e correio/CRM restante na forma de esquema
(`kinde:exemplo`, `magic:exemplo`, `oyster:exemplo`,
`sugarcrm:exemplo`, `capsule:exemplo` e afins, na lista de
palavra comum) e entidade restante cirílica, matemática,
diacrítica ou de seta (`https&Dcy;exemplo`,
`https&Dashv;exemplo`, `https&DiacriticalAcute;exemplo`,
`https&ddarr;exemplo`), sem sobrebloquear rótulo com espaço
depois dos dois-pontos (`Kinde: Sul`, `Magic: Sul`,
`Oyster: Sul`, `Capsule: Sul`), nome sozinho, entidade
espaçada ou de rótulo (`Nota &Dcy; Sul`, `Feed&Dcy;Sul`),
versão inclusive com ponto misto e ponto final, hora
inclusive espaçada, ano, enumeração curta, placar, soma de
duas partes, atribuição, codificação espaçada dos dois
lados, espaço codificado virando rótulo com espaço nem
pontuação de rótulo; a regressão
`test_followup24_rejeita_esquema_e_entidade_restantes`
(82 recusadas e 36 legítimas) é
exclusivamente sintética.

Follow-up do produtor VTX-097 (rodada watchdog das 12:35), só
com sintético, fechou no mesmo gerador variantes restantes
do mesmo mecanismo: esquema de analítica/feature-flag, RH,
financeiro/ERP, formulário e pagamento restante na forma de
esquema (`clarity:exemplo`, `justworks:exemplo`,
`xero:exemplo`, `qualtrics:exemplo`, `stone:exemplo` e
afins, na lista de palavra comum) e entidade restante
cirílica, matemática ou de relação (`https&Ecy;exemplo`,
`https&EE;exemplo`, `https&eqsim;exemplo`,
`https&erarr;exemplo`), sem sobrebloquear rótulo com espaço
depois dos dois-pontos (`Clarity: Sul`, `Xero: Sul`,
`Stone: Sul`), nome sozinho, entidade espaçada ou de rótulo
(`Nota &Ecy; Sul`, `Feed&Ecy;Sul`), versão inclusive com
ponto misto e ponto final, hora inclusive espaçada, ano,
enumeração curta, placar, soma de duas partes, atribuição,
codificação espaçada dos dois lados, espaço codificado
virando rótulo com espaço nem pontuação de rótulo; a
regressão
`test_followup25_rejeita_esquema_e_entidade_restantes`
(82 recusadas e 36 legítimas) é
exclusivamente sintética.

Correção do revisor VTX-097 (rodada watchdog das 13:05), só
com sintético, fechou no mesmo gerador variantes restantes
do mesmo mecanismo: esquema de atendimento/telefonia/
mensagem, suporte/produto, assinatura, RH/folha e ERP
restante na forma de esquema (`liveperson:exemplo`,
`genesys:exemplo`, `docusign:exemplo`, `paychex:exemplo`,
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
rótulo; a regressão
`test_followup26_rejeita_esquema_e_entidade_restantes`
(57 recusadas e 36 legítimas) é
exclusivamente sintética.

Correção do revisor VTX-097 (redespacho da rodada watchdog das
13:50), só com sintético, fechou no mesmo gerador variantes
restantes do mesmo mecanismo: esquema de CMS headless e
agendamento/produtividade restante na forma de esquema
(`hygraph:exemplo`, `datocms:exemplo`, `cal:exemplo`,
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
pontuação de rótulo; a regressão
`test_followup27_rejeita_esquema_e_entidade_restantes`
(39 recusadas e 36 legítimas) é
exclusivamente sintética.

Follow-up do produtor VTX-097 (rodada watchdog das 13:50), só
com sintético, fechou no mesmo gerador variantes restantes
do mesmo mecanismo: esquema de CMS/construtor, agendamento,
bem-estar e serviços locais restante na forma de esquema
(`builder:exemplo`, `fresha:exemplo`, `houzz:exemplo`,
`booksy:exemplo` e afins, na lista de palavra comum) e
entidade restante cirílica, diacrítica, matemática ou de
relação (`https&HARDcy;exemplo`, `https&Hacek;exemplo`,
`https&half;exemplo`, `https&homtht;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Builder: Sul`, `Fresha: Sul`, `Houzz: Sul`), nome
sozinho, entidade espaçada ou de rótulo
(`Nota &HARDcy; Sul`, `Feed&HARDcy;Sul`), versão inclusive
com ponto misto e ponto final, hora inclusive espaçada,
ano, enumeração curta, placar, soma de duas partes,
atribuição, codificação espaçada dos dois lados, espaço
codificado virando rótulo com espaço nem pontuação de
rótulo; a regressão
`test_followup28_rejeita_esquema_e_entidade_restantes`
(26 recusadas e 34 legítimas) é
exclusivamente sintética.

Correção do revisor corretor VTX-097 (rodada watchdog das
13:50), só com sintético, fechou no mesmo gerador variantes
restantes do mesmo mecanismo: esquema de construtor,
bem-estar e serviços locais restante na forma de esquema
(`duda:exemplo`, `glofox:exemplo`, `taskrabbit:exemplo`,
`phorest:exemplo` e afins, na lista de palavra comum) e
entidade restante cirílica, matemática ou de relação
(`https&Icy;exemplo`, `https&imath;exemplo`,
`https&iprod;exemplo`, `https&isinsv;exemplo`), sem
sobrebloquear rótulo com espaço depois dos dois-pontos
(`Duda: Sul`, `Glofox: Sul`, `Taskrabbit: Sul`,
`Phorest: Sul`), nome sozinho, entidade espaçada ou de
rótulo (`Nota &Icy; Sul`, `Feed&Icy;Sul`), versão, hora,
ano, enumeração curta, placar, soma, atribuição,
codificação espaçada nem espaço codificado; a regressão
`test_followup29_rejeita_esquema_e_entidade_restantes`
(20 recusadas e 20 legítimas) é exclusivamente sintética.

Follow-up 30 do produtor VTX-097 (rodada watchdog das
14:20), só com sintético, fechou no mesmo gerador variantes
restantes do mesmo mecanismo: esquema de agendamento,
bem-estar/saúde e restaurante restante na forma de esquema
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
codificado; a regressão
`test_followup30_rejeita_esquema_e_entidade_restantes`
(21 recusadas e 22 legítimas) é exclusivamente sintética.

Follow-up 31 do revisor VTX-097 (rodada watchdog das
14:20), só com sintético, fechou no mesmo gerador variantes
restantes do mesmo mecanismo: esquema de restaurante e
bem-estar/saúde restante na forma de esquema
(`sevenrooms:exemplo`, `yelp:exemplo`, `noom:exemplo`,
`fitbit:exemplo` e afins, na lista de palavra comum) e
entidade restante cirílica, matemática ou de relação
(`https&Lcy;exemplo`, `https&langd;exemplo`,
`https&leq;exemplo`), sem sobrebloquear rótulo com espaço
depois dos dois-pontos (`Sevenrooms: Sul`, `Yelp: Sul`,
`Noom: Sul`, `Fitbit: Sul`), nome sozinho, entidade
espaçada ou de rótulo (`Nota &Lcy; Sul`, `Feed&Lcy;Sul`),
versão, hora, ano, enumeração curta, placar, soma,
atribuição, codificação espaçada nem espaço codificado; a
regressão
`test_followup31_rejeita_esquema_e_entidade_restantes`
(21 recusadas e 22 legítimas) é exclusivamente sintética.

Follow-up 32 do produtor VTX-097 (rodada watchdog das
14:20), só com sintético, fechou no mesmo gerador variantes
restantes do mesmo mecanismo: esquema de viagem/hospedagem
e entrega restante na forma de esquema
(`tripadvisor:exemplo`, `booking:exemplo`,
`airbnb:exemplo`, `ifood:exemplo` e afins, na lista de
palavra comum) e entidade restante cirílica, matemática ou
de relação (`https&Mcy;exemplo`, `https&Map;exemplo`,
`https&mnplus;exemplo`), sem sobrebloquear rótulo com
espaço depois dos dois-pontos (`Tripadvisor: Sul`,
`Booking: Sul`, `Airbnb: Sul`, `Ifood: Sul`), nome
sozinho, entidade espaçada ou de rótulo (`Nota &Mcy; Sul`,
`Feed&Mcy;Sul`), versão, hora, ano, enumeração curta,
placar, soma, atribuição, codificação espaçada nem espaço
codificado; a regressão
`test_followup32_rejeita_esquema_e_entidade_restantes`
(21 recusadas e 22 legítimas) é exclusivamente sintética.

Revisão follow-up 33 do revisor VTX-097 (rodada watchdog
das 14:20), só com sintético, fechou no mesmo gerador
variantes restantes do mesmo mecanismo: esquema de
viagem, entrega, transporte e marketplace restante na
forma de esquema (`priceline:exemplo`, `kayak:exemplo`,
`ubereats:exemplo`, `uber:exemplo` e afins, na lista de
palavra comum) e entidade restante cirílica, matemática
ou de relação (`https&Ncy;exemplo`, `https&ncap;exemplo`,
`https&ngeq;exemplo`), sem sobrebloquear rótulo com
espaço depois dos dois-pontos (`Priceline: Sul`,
`Kayak: Sul`, `Ubereats: Sul`, `Uber: Sul`), nome
sozinho, entidade espaçada ou de rótulo
(`Nota &Ncy; Sul`, `Feed&Ncy;Sul`), versão, hora, ano,
enumeração curta, placar, soma, atribuição, codificação
espaçada nem espaço codificado; a regressão
`test_followup33_rejeita_esquema_e_entidade_restantes`
(21 recusadas e 22 legítimas) é exclusivamente sintética.
