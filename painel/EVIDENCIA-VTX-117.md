# Evidência de validação — VTX-117 (2026-12-16)

Painel Markdown de conexões por projeto e alertas, reconciliado com o que já
estava integrado neste repositório e com a lacuna restante fechada nesta
entrega. Só agregados já públicos; nenhum relatório real é versionado.

## Já integrado antes desta entrega

- PR #4 (merge `219f5f74`, 2026-12-15): `gerador/painel.py` gera
  `conexoes.md` a partir dos dois manifestos VTX-115, somente leitura, fora
  da árvore Git, modo 0600, sem exibir `segredo_ref`.
- PR #5 (merge `a3af12f8`, 2026-12-15): contrato temporal local
  `--temporal-json` (`docs/contrato-temporal-vtx-117.md`) com alertas de
  verificação há mais de 48 h, expiração vencida/próxima em 30 dias,
  timestamp futuro inválido e ausência de metadado como desconhecida.

## Lacuna fechada nesta entrega

O alerta de conexão quebrada do aceite nunca era emitido: o status do
manifesto VTX-115 só admite `planejada`, `ativa` ou `desativada`. O contrato
temporal ganha o campo opcional `resultado` (`ok` ou `falha`, declarado pela
origem da observação; outro valor é rejeitado) e `resultado: falha` gera o
alerta "conexão quebrada (falha declarada pela origem da observação)" no
`conexoes.md`. Compatível com entradas anteriores sem o campo.

## Validação

- Testes sintéticos locais: `tests.test_temporal`, `tests.test_temporal_panel`
  e `tests.test_painel` — 21/21 verdes, incluindo falha declarada, `ok`
  recente sem alerta, resultado inválido rejeitado, limites de 48 h/30 dias,
  desconhecido sem metadado e ausência de `segredo_ref` na saída. Ruff
  indisponível no ambiente local do produtor; o CI deste repositório decide.
- Execução com os manifestos reais do `vtx-core` em 2026-12-16 (saída fora
  da árvore, não versionada): 2 manifestos lidos, 0 conexões declaradas,
  verificação desconhecida e nenhum alerta calculado — nenhum número
  inventado e ausência de registros não é tratada como saúde.

## Limites

- Status, timestamp, expiração e resultado são metadados declarados: não
  provam conectividade, autenticação, disponibilidade ou saúde. Nenhuma
  conexão é ativada ou testada; fonte de observação real, credencial ou
  chamada externa exige autorização própria (A2) e está fora deste aceite.
- Relatório real não é versionado nem publicado (repositório público
  temporariamente); quem precisa do painel roda o gerador localmente.
