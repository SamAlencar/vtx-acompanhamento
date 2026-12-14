# Gerador do JSON privado — VTX-089

O gerador consolida o backlog mestre e os diários do clone local de `vtx-core`, usando a implementação canônica `scripts/backlog_lib.py`. A saída é um único `plataforma.json`, classificado como **privado** e destinado ao consumo somente de leitura pela plataforma interna.

## Dependência

Python 3.12+ e PyYAML, instalado por:

    python3 -m pip install -r requirements.txt

O repositório-fonte `SamAlencar/vtx-core` deve estar clonado localmente e atualizado. Não há chamadas de rede, GitHub API, MCP ou serviços externos durante a geração.

## Execução

Na raiz deste repositório:

    python3 gerador/gerar.py \
      --backlog-dir ../vtx-core/backlog \
      --backlog-lib ../vtx-core/scripts/backlog_lib.py \
      --output ../dados-privados/plataforma.json

O destino é obrigatório e precisa ficar fora da árvore deste repositório. O gerador cria o diretório, grava atomicamente e restringe o arquivo a permissões de leitura/escrita do proprietário (0600 em sistemas POSIX). A saída nunca deve ser adicionada ao Git, anexada a preview público ou compartilhada como fixture.

## Contrato v1

- `schema_version`: versão do documento.
- `meta`: instante UTC, fonte lógica, classificação privada, modo somente leitura e datas dos diários consolidados.
- `projeto`: nome, fases (id/nome) e tarefas.
- Tarefas usam allowlist explícita: id, título, fase, área, prioridade, status, tamanho, dependências, responsável e notas.
- Status efetivo e precedência temporal vêm de `backlog_lib.carregar()`; o gerador não reimplementa a consolidação.
- Chaves fora da allowlist são descartadas. Padrões conhecidos de credenciais, CPF/CNPJ e e-mail bloqueiam a geração; não são mascarados nem exportados parcialmente.

## Limites e segurança

- Somente leitura: nenhuma alteração é feita no clone `vtx-core` nem em serviços.
- A sanitização por padrões é uma barreira adicional, não uma garantia de ausência de toda informação sensível. Revisar a classificação das fontes e o arquivo resultante antes de qualquer consumo operacional.
- Não contém eventos, aprovações, custos ou conexões inventados; este incremento exporta somente o backlog consolidado.
- Nenhum JSON gerado é versionado. A prévia pública sintética continua separada do artefato privado.
- Sem login, publicação, deploy, token novo, MCP, serviço externo ou custo.

## Testes

    VTX_CORE_BACKLOG_LIB=../vtx-core/scripts/backlog_lib.py \
      python3 -m unittest discover -s tests -v

Os testes usam backlog temporário sintético e a biblioteca canônica fornecida pelo clone local.
