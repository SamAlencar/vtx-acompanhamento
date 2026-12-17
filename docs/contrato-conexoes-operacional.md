# Contrato da fonte operacional de conexões — VTX-118

A aba "Ferramentas e conexões" tem duas fontes com o mesmo formato de
documento (`meta`, `catalog`, `projects`) e validação estrita em
`web/conexoes-logica.js`:

- **Sintética** (`kind: synthetic-project-connections`): fixture
  `data/conexoes.synthetic.json`, projetos `demo-*`, usada na prévia
  pública. Não representa configuração operacional.
- **Privada declarativa** (`kind: private-project-connections`):
  gerada por `gerador/conexoes.py` a partir dos manifestos do contrato
  VTX-115 do `vtx-core` (`projects/<projeto>/conexoes.yaml`,
  schema_version 1) explicitamente listados e de um payload de
  catálogo declarado com as fichas F12. Só deve ser servida atrás do
  Access da VTX-096, como `web/data/conexoes.private.json`; sem esse
  arquivo (404), a aba volta para a fixture sintética. Fonte privada
  presente mas inválida é erro explícito, nunca troca silenciosa.

## Geração

    python3 gerador/conexoes.py \
      --manifesto ../vtx-core/projects/vtx-core/conexoes.yaml \
      --catalogo-json ../dados-privados/catalogo-ferramentas.json \
      --output ../dados-privados/conexoes.private.json

`--manifesto` é repetível (1 a 50). O gerador não descobre, clona nem
consulta repositórios ou serviços: lê somente os arquivos declarados.
Exemplo sintético do payload de catálogo:
`gerador/conexoes-catalogo.synthetic.json`.

## Regras

- Campos exatos em todos os níveis, espelhando o schema VTX-115 e o
  validador web; campo desconhecido, inclusive credencial, recusa a
  fonte inteira sem ecoar o valor.
- `segredo_ref` é validado no formato `env:`/`github_secret:`/`vault:`
  do contrato e **descartado**: não entra na saída, nem como
  presença/ausência. Nenhuma referência é resolvida.
- Ferramenta da conexão precisa existir no catálogo declarado; a URL
  da ficha precisa apontar para `knowledge/ferramentas/` do `vtx-core`.
- Escopos no formato `recurso:ação` (ação obrigatória), sem
  duplicidade, até 100 por conexão e 80 caracteres cada (teto do
  schema VTX-115); enums de tipo, ambiente e estado idênticos ao
  contrato VTX-115, inclusive recusando enum/escopo em tipo não
  textual (lista/mapa YAML) como erro nomeado, nunca traceback.
- Tetos espelhados no gerador e no validador web: catálogo até 200
  ferramentas, até 50 projetos e 50 conexões por projeto; ids de
  ferramenta, projeto e conexão no padrão do contrato (sintético
  `demo-*` no mesmo padrão); nome exibido até 120 caracteres, sem
  caractere de controle/bidi/largura zero e sem conteúdo sensível
  conhecido (credencial em formatos usuais, atribuição
  `senha:`/`token:` e afins, e-mail, CPF/CNPJ, telefone); aviso até
  500 caracteres nas mesmas regras; `generated_at` é instante ISO
  com fuso. Catálogo passado direto a `construir_conexoes`, sem
  `carregar_catalogo`, passa pela mesma validação, e a leitura de
  manifesto/catálogo lê no máximo o teto de arquivo + 1 byte.
- Fixture sintética não declara conexão `ativa`: a prévia pública
  não exibe estado operacional fictício. Na fonte privada, `ativa`
  continua sendo só declaração, não medição.
- Chaves YAML duplicadas no manifesto e chaves JSON duplicadas no
  catálogo (em qualquer nível, inclusive na forma escapada — sem isto
  o primeiro valor ficaria escondido atrás do segundo), projeto
  duplicado entre manifestos e id de conexão duplicado no projeto são
  recusados (fail-closed), sem ecoar a chave ou o valor recusado.
  Constantes não-JSON (`NaN`/`Infinity`), aninhamento excessivo,
  inteiro acima do limite de dígitos e texto com surrogate não
  pareado no catálogo também são erro nomeado, nunca traceback nem
  saída inválida; aninhamento excessivo e inteiro acima do limite
  no manifesto YAML idem.
- Manifesto vazio é verdade declarada: o projeto aparece com zero
  conexões. Sem manifesto declarado não há fonte — a CLI exige ao
  menos um e não inventa projetos.
- O estado (`planejada`/`ativa`/`desativada`) é declarativo: não
  comprova conectividade, autenticação ou saúde, e nenhuma conexão é
  ativada, testada ou consultada por esta fonte.
- Saída privada fora da árvore Git com modo 0600, reusando
  `gravar_privado` de `gerador/gerar.py`; nenhum JSON gerado é
  versionado.

## Limites

Publicação protegida, Access e teste negativo sem login seguem na
VTX-096 (dono Samuel). Alimentar a fonte com os manifestos reais e
servi-la atrás do Access é o passo operacional seguinte; até lá, a
prévia pública mostra somente a fixture sintética. Sem custo, conta,
token, segredo, dado pessoal ou mudança administrativa.
