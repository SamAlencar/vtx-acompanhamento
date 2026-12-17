# Extensão temporal do contrato VTX-117

Estado: proposta de contrato para relatório Markdown privado; não altera o manifesto VTX-115 nem afirma saúde de serviços.

## Entrada opcional

O gerador pode receber um arquivo local privado `--temporal-json` com `schema_version: 1` e uma coleção `checks`. Cada item associa `project_id` + `connection_id` a:

- `checked_at` (obrigatório): instante ISO 8601 com fuso explícito, da última observação concluída;
- `expires_at` (opcional): instante ISO 8601 com fuso explícito, quando conhecido;
- `source` (opcional): identificador curto da origem, nunca URL, token ou payload;
- `resultado` (opcional): `ok` ou `falha`, resultado declarado da observação pela origem; qualquer outro valor é rejeitado.

Chave composta é única. Datas sem fuso, IDs ausentes, duplicidade e timestamps inválidos são rejeitados. Ausência do arquivo ou de item significa “desconhecido”, nunca “saudável”.

Endurecimento de 2026-12-17 (fail-closed, só sintético): `schema_version` precisa ser o inteiro 1 e o documento só tem `schema_version`/`checks` (até 100); `project_id`/`connection_id` seguem o formato de id do schema VTX-115; `source` só aceita identificador curto minúsculo, nunca URL, e-mail ou credencial; timestamp só na forma canônica `AAAA-MM-DDTHH:MM:SS[.ffffff]` com `Z` ou deslocamento `±HH:MM`; check de conexão não declarada nos manifestos recusa a fonte inteira, para `resultado: falha` não sumir por id errado. Correção do revisor: `source` e ids também recusam padrão de credencial/documento, timestamp recusa `-00:00` e deslocamento acima de ±14:00, id/ferramenta/escopo do manifesto recusam padrão de token mesmo no formato de id, âncora/alias YAML é recusado sem expandir e a CLI lê JSON com teto de 16 MiB. Os manifestos do relatório são lidos pela mesma validação da fonte VTX-118 (`gerador/conexoes.py`, schema VTX-115), com `projeto_id` igual ao diretório declarado. Evidência em `docs/evidencias/vtx-117-endurecimento-painel-2026-12-17.md`.

## Regras de alerta

- `resultado: falha`: alerta de conexão quebrada (falha declarada pela origem da observação);
- `checked_at` com mais de 48 horas: alerta de verificação desatualizada;
- `expires_at` vencido: alerta de metadado de expiração vencido;
- `expires_at` dentro dos próximos 30 dias: alerta de expiração próxima;
- `checked_at` mais de cinco minutos no futuro: metadado inválido;
- sem metadado: verificação desconhecida.

O relógio de referência deve ser injetável nos testes e UTC na execução. Limites são inclusivos no instante de 48 h/30 dias conforme a comparação implementada.

## Limites de confiança

`checked_at` informa apenas quando a origem declarou uma observação e `resultado` apenas o que ela declarou ter observado; nenhum dos dois comprova conectividade, autenticação, disponibilidade ou saúde. `expires_at` é metadado declarado, não valida certificado/token/plano. O contrato não aceita valores de segredo, headers, URLs privadas ou respostas de serviços. Não habilita chamadas externas, credenciais, workflow, publicação nem conexão.

O arquivo temporal é entrada local privada e não deve ser versionado nem publicado. A saída continua Markdown privado fora da árvore Git. Testes usam exclusivamente fixtures sintéticas.
