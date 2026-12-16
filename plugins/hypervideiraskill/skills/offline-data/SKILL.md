---
name: offline-data
description: "Projete persistência SQLite e sincronização offline-first, inclusive .NET."
---
# offline-data

## Procedimento
Defina tabelas, chaves, índices, migrações e transações; separe dados locais e servidor; modele fila de sync idempotente, conflitos e exclusões; proteja dados sensíveis, valide backup/restore e recuperação após falha.

## Entrega e gate
Teste criação/migração, consultas, reinício, sincronização e conflito; escolha sqlite-net apenas se stack .NET adequada.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/praeclarum/sqlite-net

## Protocolo original 3.1 — execução e verificação
Defina schema versionado, transações, índices e chaves estáveis. Teste migração de versão anterior, erro intermediário, reinício e conflito de sync. Use outbox idempotente quando necessária; dados locais sensíveis exigem proteção adequada.
