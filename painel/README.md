# Painel Markdown F11 — VTX-090 / VTX-117

Este diretório contém instruções, não dados operacionais. Relatórios reais são privados e não devem ser gravados neste repositório nem no preview público.

O GitHub informa que este repositório está público, apesar da documentação anterior descrevê-lo como privado. Por isso, esta entrega não versiona relatórios, JSON operacional, nomes/estados reais de tarefas ou conexões. O gerador recusa destinos dentro da árvore Git e grava Markdown com permissão POSIX 0600.

## Gerar localmente

Com o clone atualizado de SamAlencar/vtx-core ao lado deste repositório:

    python3 -m pip install -r requirements.txt
    python3 gerador/gerar.py \
      --backlog-dir ../vtx-core/backlog \
      --backlog-lib ../vtx-core/scripts/backlog_lib.py \
      --output ../dados-privados/plataforma.json
    python3 gerador/painel.py \
      --json ../dados-privados/plataforma.json \
      --projects-dir ../vtx-core/projects \
      --output-dir ../dados-privados/painel

A saída contém portfolio.md, fases.md e conexoes.md. O JSON e os relatórios não devem ser commitados, publicados ou usados como fixture pública.

portfolio.md e fases.md citam no próprio cabeçalho a fonte (JSON privado VTX-089 gerado do backlog mestre e dos diários de SamAlencar/vtx-core, pelo status efetivo) e a data da coleta em UTC (`meta.gerado_em` do JSON), para nenhum número circular sem origem nem data. A validação da VTX-090, com os agregados conferidos contra o ROADMAP público do vtx-core e os limites da entrega, está em [EVIDENCIA-VTX-090.md](EVIDENCIA-VTX-090.md). Este painel privado não duplica o painel-central: aquele é o resumo público sanitizado das frentes; este é o relatório interno completo, somente leitura, gerado localmente fora da árvore Git.

## Limite dos alertas

VTX-115/VTX-116 fornecem metadados e status declarativo. O contrato atual não contém timestamp de verificação nem data de expiração e não comprova conectividade. Assim, VTX-117 exibe esses sinais como não avaliáveis; não converte ausência de dados em conexão saudável. segredo_ref e valores de credenciais nunca são exibidos. Os manifestos são validados fail-closed pelo mesmo validador da fonte VTX-118 (`gerador/conexoes.py`, schema VTX-115) e o metadado temporal pelo contrato em `docs/contrato-temporal-vtx-117.md`; campo livre, enum fora do contrato ou check de conexão não declarada recusa a geração sem ecoar o valor.

## Testes

    python3 -m unittest tests.test_painel -v

Os testes usam somente fixtures sintéticas.
