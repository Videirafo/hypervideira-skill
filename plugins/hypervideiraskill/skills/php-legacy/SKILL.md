---
name: php-legacy
description: "Audite e evolua aplicações PHP e CodeIgniter sem migração desnecessária."
---
# php-legacy

## Procedimento
Identifique versão PHP/framework e suporte; inventarie rotas, controllers, models, views, migrations e auth; preserve contratos; use queries parametrizadas, CSRF e output escaping; escreva testes e migre incrementalmente se necessário.

## Entrega e gate
Compatibilidade e testes no ambiente real, plano de atualização, análise de vulnerabilidades; não confunda CodeIgniter 3 e 4.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/bcit-ci/CodeIgniter

## Protocolo original 3.1 — execução e verificação
Identifique versão de PHP/CodeIgniter e compatibilidade antes de sugerir API. Preserve rotas, sessão, escaping, prepared statements e CSRF; adicione teste de regressão. Planeje migração incremental com backup de banco e rollback.
