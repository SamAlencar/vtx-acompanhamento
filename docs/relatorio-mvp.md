# Relatório do MVP — plataforma de acompanhamento (VTX-094)

> **Estado em 2026-12-17: preparação completa; uso real NÃO iniciado.**
> Este documento é o relatório modelo e o roteiro de avaliação das
> etapas 5 (exposição e medição) e 6 (aprendizado e decisão) do fluxo
> MVP/PoC. Nenhum dia de uso real foi registrado, nenhuma hipótese foi
> aprovada ou reprovada e nenhuma decisão continuar/pivotar/parar foi
> tomada. A VTX-094 segue **parcial nomeada**: falta a semana de uso
> real e a decisão de Samuel (portão da tarefa). O exemplo preenchido
> é sintético (`data/relatorio-mvp.synthetic.json`) e não é evidência
> de uso.

Critérios: hipóteses H1–H4, limiares e apetite aprovados por Samuel em
14/12/2026 no [PRD do MVP](prd-mvp.md) (§5–§6, §10). Este roteiro não
altera limiar nenhum; se um limiar precisar mudar, é nova decisão de
Samuel antes da medição, nunca depois de ver o resultado.

## 1. Pré-condições da semana de uso real

A semana só começa quando todos os itens estiverem marcados com
evidência; começar antes mede fixture sintética, não uso real.

- [ ] VTX-096 fechada: interface interna publicada atrás do
  Cloudflare Access (decisão A2-2026-008) e teste negativo sem login
  registrado (sem login = bloqueio). Dono: Samuel (cartão da escrita
  agrupada na Cloudflare).
- [ ] Fonte com dado real ligada atrás do Access, gerada das fontes
  oficiais (backlog/diários do vtx-core, PRs/CI, conexões), com
  allowlist de campos e sem segredo, dado pessoal ou nota privada.
- [ ] Módulos em uso identificados por aba e estado conhecido:
  portfólio (VTX-096), atividade/handoffs (VTX-091, parcial nomeada:
  falta fonte operacional real de eventos), aprovações/decisões
  (VTX-092, concluída com sintético), ferramentas/conexões (VTX-118,
  parcial nomeada: falta fonte real de conexões) e métricas, custos
  e alertas (VTX-093, concluída com sintético). Aba cuja fonte real
  ainda não existe entra no registro como limitação, não como sucesso.
- [ ] Registro da semana criado a partir do exemplo sintético, com
  `origem: "real"`, fora de qualquer artefato público e sem dado
  pessoal, segredo ou URL privada.
- [ ] Apetite confirmado: cinco dias úteis consecutivos de uso
  (timebox do PRD §10, dentro da semana da VTX-094) e custo adicional
  R$ 0. Qualquer custo, conta, cartão ou serviço novo para a medição
  é decisão prévia de Samuel.

## 2. Roteiro diário (H1 — visibilidade operacional)

Em cada um dos cinco dias úteis consecutivos, Samuel abre a
plataforma uma vez, cronometra e registra no mesmo dia:

| Dia | Data | Minutos | Estado geral, bloqueio principal, conexões e próxima ação identificados? | Reconstrução manual? | Informação essencial ausente? | Bloqueios encontrados |
|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |
| 4 |  |  |  |  |  |  |
| 5 |  |  |  |  |  |  |

- **Sucesso (PRD H1):** até 5 minutos em pelo menos 4 dos 5 dias, sem
  reconstruir manualmente o portfólio.
- **Falha (PRD H1):** mais de 5 minutos em 2 ou mais dias, ou
  informação essencial ausente em qualquer dia.
- Dia sem registro não é dia aprovado: com menos de 5 dias o
  avaliador devolve `incompleto` e nenhuma conclusão é válida.

## 3. Conferência de confiança (H2) e frescor (H3)

- **H2 — confiança e rastreabilidade:** conferir no mínimo 20
  tarefas, distribuídas entre estados e fases existentes, contra o
  backlog/diário de origem (status efetivo, fase, dependências e link
  de origem), além de manifestos e referências de conexões quando
  disponíveis. Sucesso: 100% de concordância na amostra, 100% dos
  itens com fonte, falhas de leitura marcadas como desconhecidas.
  Falha: qualquer divergência silenciosa, fonte ausente ou falso
  positivo de saúde. O registro guarda só IDs e resultado, sem copiar
  notas privadas nem valores de segredos.
- **H3 — atualização compreensível:** conferir o timestamp visível em
  todas as telas em uso, provocar uma alteração controlada na fonte,
  gerar de novo e confirmar que a atualização é detectável; simular
  falha da fonte/verificador e confirmar que ela nunca aparece como
  dado atual. Sucesso: timestamp em todas as telas, atualização
  detectável e nenhuma falha silenciosa.

## 4. Prévia pública sintética (H4) — fora desta semana

H4 avalia somente a prévia demonstrativa separada, estática, gratuita
e sintética. Ela **não** é avaliada nesta preparação e não entra na
semana de uso real: só pode ser considerada após aprovação específica
de Samuel para publicar a prévia (PRD §6), que não foi dada. No
registro, `h4.estado` fica `nao_avaliado`; o avaliador recusa
`avaliado` sem `aprovacao_publicacao` e H4 não avaliada não bloqueia
a recomendação, conforme o PRD. Sucesso de H4, quando houver
aprovação: custo adicional R$ 0, zero dado interno/pessoal/segredo/
URL privada e nenhum caminho para o painel interno.

## 5. Custo, débitos e Supabase + auth

- **Custo observado:** registrar o custo adicional total da semana
  (esperado R$ 0). Custo acima do apetite aprovado reprova o
  experimento nos critérios do PRD e exige decisão de Samuel; não se
  absorve em silêncio.
- **Débitos técnicos:** listar o que foi feito rápido e o que falta
  para evoluir (fonte real de eventos da VTX-091, fonte real de
  conexões da VTX-118, publicação/teste negativo da VTX-096 enquanto
  abertos). Débito não listado não entra na decisão.
- **Supabase + auth só se justificado** (visão da plataforma, etapa
  3): justifica-se apenas com necessidade comprovada durante a semana
  de histórico consultável (séries de status) ou de ações gravadas,
  **e** com a alternativa de histórico em arquivos no repositório
  demonstrada insuficiente, **e** justificativa escrita no registro.
  Sem os três, a recomendação é não adotar. Mesmo justificado, conta,
  plano e qualquer custo são decisão de Samuel; este relatório não
  cria conta nem autoriza contratação.

## 6. Matriz de recomendação (sugestão; Samuel decide)

O avaliador `gerador/relatorio_mvp.py` aplica os limiares do PRD ao
registro e sugere uma linha desta matriz. A sugestão não é a decisão:
o portão da etapa 6 é de Samuel, incluindo o destino do código
(evoluir ou descartar).

| Resultado | Recomendação sugerida |
|---|---|
| H1 ou H2 ou H3 incompleta (menos de 5 dias, amostra menor que 20 ou nenhuma tela conferida) | `incompleto` — completar a medição; nenhuma conclusão |
| H2 reprovada, H3 reprovada, H4 reprovada (se avaliada) ou custo > R$ 0 | `parar` — corrigir a causa e repetir a medição, ou encerrar |
| H1 reprovada com H2 e H3 aprovadas | `pivotar` — base confiável, valor não provado no formato atual |
| H1 e H2 aprovadas, H3 sem falha silenciosa, custo R$ 0 | `continuar` — critérios de sucesso do PRD §6 atendidos |

Consequências registradas de cada decisão, para Samuel decidir com o
efeito à vista:

- **Continuar:** libera a VTX-097 operacional (incluir projetos de
  cliente e outros repositórios, por código/apelido e sem dados
  pessoais) e abre a transição da etapa 7 (nova triagem, débitos
  listados, ADR evoluir × reescrever se aplicável).
- **Pivotar:** define o que muda (formato, público ou escopo) e repete
  o ciclo a partir da hipótese de maior risco restante; VTX-097 segue
  bloqueada.
- **Parar:** aprendizado arquivado neste relatório, recursos desligados
  e VTX-097 não é liberada.

## 7. Como registrar e avaliar

1. Copiar `data/relatorio-mvp.synthetic.json` para o registro da
   semana (arquivo local/privado, sem dado pessoal nem segredo) e
   trocar `origem` para `"real"`, preenchendo dia a dia.
2. Ao fim dos cinco dias, rodar o avaliador sobre o registro:

       python3 -m gerador.relatorio_mvp <registro-da-semana>.json

3. Transcrever para a seção 8 o resultado por hipótese, custo,
   débitos, avaliação de Supabase + auth e a recomendação sugerida,
   com os dados brutos do registro (IDs e contagens, sem notas
   privadas).
4. Samuel registra a decisão na seção 9. Só então a VTX-094 pode ser
   marcada concluída no backlog do vtx-core, com este relatório
   preenchido como evidência.

Exemplo sintético de preenchimento (não é uso real): o registro
`data/relatorio-mvp.synthetic.json` tem dias de 4, 5, 3, 6 e 4
minutos (H1 aprovada, 4/5), amostra 20/20 concordante e com fonte
(H2 aprovada), timestamp em 6/6 telas (H3 aprovada), H4 não avaliada,
custo R$ 0 e Supabase não justificado; o avaliador sugere `continuar`
para esse exemplo, com a decisão ainda pendente. Os testes em
`tests/test_relatorio_mvp.py` travam esse comportamento e as
variações de pivotar, parar e incompleto.

## 8. Resultado da semana de uso real

> Não preenchido: a semana de uso real ainda não aconteceu
> (pré-condições da seção 1 abertas, VTX-096 parcial nomeada).

- Período (cinco dias úteis consecutivos):
- H1 — visibilidade operacional:
- H2 — confiança e rastreabilidade:
- H3 — atualização compreensível:
- H4 — prévia pública sintética: não avaliada (sem aprovação de
  publicação)
- Custo observado:
- Débitos técnicos:
- Supabase + auth se justifica?
- Recomendação sugerida pelo avaliador:

## 9. Decisão de Samuel (portão da VTX-094)

> Em branco de propósito: preencher somente após a semana de uso real
> e o resultado da seção 8. Nenhum agente preenche esta seção por
> inferência.

- Decisão (continuar / pivotar / parar):
- Destino do código (evoluir / descartar):
- Justificativa e próximos passos:
- Data:
