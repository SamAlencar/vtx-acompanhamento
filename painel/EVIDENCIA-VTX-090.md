# Evidência VTX-090 — Painel Markdown: portfólio, fases e progresso

Data da validação: 2026-12-16. Fonte dos dados: backlog mestre
(`backlog/projeto.yaml`) e diários (`backlog/AAAA-MM-DD.yaml`) de
`SamAlencar/vtx-core`, pelo status efetivo, via JSON privado da VTX-089.
Nenhum relatório real é versionado neste arquivo: só agregados, que conferem
com o `knowledge/ROADMAP.md` público do vtx-core na mesma data.

## O que já existia

O painel foi implementado e integrado no PR #4 deste repositório
(`feat(F11): painéis Markdown de portfólio e conexões`, merge
`219f5f74e08d5b74a9266df152d24b9f1f3addc1` em 2026-12-15, HEAD revisada
`fadd9f9687fe6e6cbf58f131ec4d4e8f29002d0d`): `gerador/painel.py` gera
`portfolio.md` (progresso global, elegíveis, bloqueadas, tabela de tarefas) e
`fases.md` (total, concluídas, em andamento, a fazer, aguardando e progresso
por fase, canceladas fora do denominador), somente leitura, fora da árvore
Git e com permissão POSIX 0600. O backlog do vtx-core, porém, seguia com a
VTX-090 `a fazer`: faltava a reconciliação, feita no vtx-core a partir desta
evidência.

## Lacunas fechadas nesta validação

- `fases.md` não citava fonte nem data da coleta, e `portfolio.md` citava só
  a data. Os dois relatórios agora trazem no cabeçalho a fonte (JSON privado
  VTX-089, backlog mestre + diários do vtx-core, status efetivo) e a coleta em
  UTC (`meta.gerado_em`), com teste sintético cobrindo os dois.
- O comando documentado `python3 gerador/painel.py ...` falhava fora do
  contexto de pacote (`ModuleNotFoundError: gerador`); a importação de
  `temporal` ganhou o caminho de execução direta e o comando do README voltou
  a funcionar como escrito.

## Validação com dados reais (saída fora da árvore, não versionada)

Execução local em 2026-12-16, seguindo o README deste diretório, com o
backlog vigente do vtx-core (main com 60 tarefas pendentes no ROADMAP):

- JSON VTX-089 gerado com 302 tarefas; diários considerados de 2026-10-10 a
  2026-12-16; coleta em 2026-12-16T08:09:47+00:00.
- `portfolio.md`: progresso de 78% (209/269 tarefas não canceladas
  concluídas), 24 em andamento, 15 aguardando, 15 bloqueadas por dependência.
- Pendentes somados do painel (a fazer + em andamento + aguardando): 60,
  iguais aos 60 do ROADMAP gerado do vtx-core na mesma coleta — nenhum número
  inventado, divergência zero.
- `fases.md`: 15 fases; F11 (plataforma de acompanhamento) com 9/20
  concluídas (45%) na coleta.
- Arquivos gerados com modo 0600 fora da árvore Git; o gerador recusa destino
  dentro do repositório (coberto por teste).
- Testes: `python3 -m unittest tests.test_painel` — 7 testes, todos verdes,
  só com fixtures sintéticas.

## Limites

- Relatório real continua privado e local: este repositório está público
  temporariamente, então nomes/estados reais de tarefas não são versionados
  aqui nem no preview. Quem precisa do painel roda o gerador localmente.
- O painel é somente leitura e declarativo: reflete o status efetivo do
  backlog, não prova execução, conectividade ou saúde de serviço algum.
- Não duplica o painel-central: aquele publica o resumo público sanitizado
  das frentes; este é o relatório interno completo de portfólio/fases.
- Conexões e alertas são a VTX-117 (`conexoes.md`), fora do aceite da VTX-090.
- Sem custo, deploy, publicação, segredo, dado pessoal ou mudança
  administrativa.
