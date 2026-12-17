# VTX-306 — prévia técnica do cartão de decisão por projeto

## Estado e limite de desenho

Este incremento é uma prévia técnica exploratória, não o desenho final aprovado.
A concepção em etapas com Samuel permanece aberta: a triagem/etapa 1 foi
respondida, mas não se presume aprovação de layout, conteúdo final, hierarquia
visual ou comportamento adicional. A implementação fica deliberadamente
restrita ao padrão já existente da aba Aprovações e decisões.

## Comportamento implementado

- O cartão aparece dentro do cartão do projeto correspondente quando há pelo
  menos um item com estado `aguardando` na fila de decisões daquele projeto.
- Sem itens pendentes para o projeto, nenhum bloco/cartão é inserido no DOM.
- O cartão mostra apenas título, tarefa, contexto, opções, recomendação e link
  já presentes no contrato VTX-092.
- O link abre a issue/PR do GitHub, onde a decisão oficial acontece. A
  plataforma continua somente leitura: não aprova, recusa, registra nem chama
  a função de servidor.
- A fila é obtida exclusivamente de `data/aprovacoes.synthetic.json` nesta
  prévia e validada por `aprovacoes-logica.js`. Não há fonte real ou fallback
  para dado real.

## Segurança e dependências

- Nenhum token, chave, segredo, dado real ou dado pessoal é carregado no front.
- A VTX-305 (função de servidor e token dedicado) ainda é dependência externa
  a este componente; sua integração não é simulada nem antecipada.
- A VTX-096 continua sendo o portão de publicação protegida/Access. Este PR
  não faz deploy nem altera configuração da Cloudflare.
- A VTX-307 é o protocolo estruturado de registro, não substitui a VTX-305 nem
  autoriza a interface a gravar decisões.
- O componente não substitui o aceite de desenho de Samuel.

## Reuso

Reusa o contrato, a validação fail-closed, a ordenação por prioridade/idade,
a fixture sintética e os links restritos ao GitHub da VTX-092. Reusa também
os cartões, a criação segura de elementos via `textContent`, os estilos e o
fluxo de carregamento da tela de portfólio já existente. Não introduz
dependências externas nem duplica o schema de decisão.
