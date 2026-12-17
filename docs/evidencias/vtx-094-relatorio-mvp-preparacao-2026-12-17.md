# Evidência — VTX-094: preparação do relatório do MVP

Data: 2026-12-17. Produtor: subagente de Devi, área disjunta (único
PR aberto no vtx-core ao despachar era o #628 da VTX-083; nenhum PR
aberto neste repositório). Somente dado sintético; sem A2 novo, custo,
publicação, segredo ou dado real. Produtor não mescla nem revisa o
próprio PR.

## Aceite

Backlog mestre do vtx-core (main `a7564151`): VTX-094, "Plataforma:
uso real por uma semana e decisão continuar ou pivotar", fase F11,
entregável `vtx-acompanhamento/docs/relatorio-mvp.md`, dependência
VTX-093 (concluída com evidência sintética), notas "Etapas 5 a 6 do
mvp-poc. Portão: Samuel decide. Avaliar se Supabase + auth se
justifica." Hipóteses H1–H4, limiares e apetite (cinco dias úteis,
custo adicional R$ 0) já aprovados por Samuel em 14/12/2026 no
`docs/prd-mvp.md` §5–§6 e §10.

## Entrega (preparação completa; parcial nomeada do restante)

- `docs/relatorio-mvp.md`: relatório modelo e roteiro de avaliação —
  estado "uso real NÃO iniciado", pré-condições da semana (VTX-096
  fechada com publicação protegida e teste negativo, fonte real atrás
  do Access, estado conhecido de cada aba), roteiro diário H1 com
  tabela dos cinco dias, conferências H2 (amostra mínima de 20) e H3
  (timestamp/falha), H4 fora da semana sem aprovação de publicação,
  custo/débitos, critério de Supabase + auth, matriz de recomendação
  continuar/pivotar/parar/incompleto com consequências (continuar
  libera a VTX-097 operacional; pivotar/parar não liberam), seção de
  resultado vazia e seção de decisão de Samuel em branco.
- `gerador/relatorio_mvp.py`: avaliador fail-closed do registro da
  semana (chaves exatas em todos os níveis, tipos estritos, dias
  sequenciais, H4 avaliada sem aprovação de publicação recusada),
  aplicando os limiares do PRD e sugerindo a recomendação; a saída
  declara a decisão pendente de Samuel e não autoriza conta/custo de
  Supabase mesmo quando justificado.
- `data/relatorio-mvp.synthetic.json`: exemplo sintético preenchido
  (dias de 4, 5, 3, 6 e 4 minutos; amostra 20/20; timestamp 6/6; H4
  não avaliada; custo R$ 0), explicitamente não evidência de uso.
- `tests/test_relatorio_mvp.py`: contrato do avaliador e do relatório
  modelo (continuar no exemplo, pivotar com H1 reprovada, parar com
  H2/H3/H4 reprovadas ou custo acima do apetite, incompleto sem
  semana/amostra, Supabase só com necessidade + alternativa
  insuficiente + justificativa, registros malformados recusados).
- README com link para o relatório.

## Evidência executada

- `python3 -m gerador.relatorio_mvp data/relatorio-mvp.synthetic.json`:
  H1/H2/H3 aprovadas no exemplo, H4 `nao_avaliada`, recomendação
  sugerida `continuar`, Supabase não justificado, decisão pendente.
- Testes novos `tests.test_relatorio_mvp`: 13/13. Suíte Python
  completa deste repositório localmente (com `VTX_CORE_BACKLOG_LIB`
  apontando para o vtx-core, como no CI): 91/91.
- Ruff: não instalado no ambiente do produtor (declarado); nenhum
  arquivo Python fora do padrão dos módulos vizinhos.

## Declaração de reuso

Reaproveita os limiares e a estrutura de hipóteses do PRD (VTX-086),
as etapas 5–6 e o portão de decisão do fluxo mvp-poc do vtx-core, a
regra "Supabase + auth só se justificado" da visão da plataforma, o
padrão fixture sintética + validação fail-closed + teste de contrato
das abas VTX-092/093/118 e a fronteira somente-leitura da VTX-096.
Nenhuma dependência nova, nenhum código copiado de fora dos
repositórios.

## Limites nomeados (parcial)

- Semana de uso real (cinco dias úteis consecutivos com dado real
  atrás do Access): não iniciada; depende da VTX-096 (publicação
  protegida e teste negativo, dono Samuel) e da fonte real. Dono do
  uso e do registro diário: Samuel.
- Decisão continuar/pivotar/parar e destino do código: portão de
  Samuel, seção 9 do relatório em branco.
- H4 (prévia pública sintética): não avaliada; publicação exige
  aprovação específica de Samuel, não dada.
- VTX-097 operacional segue bloqueada até a decisão de continuar.
