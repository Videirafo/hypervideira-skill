---
name: database-migration-safety
description: "Planeje migrações compatíveis, backfill e rollback de dados."
---
# database-migration-safety

## Procedimento
Use expand-contract, mudanças compatíveis e lotes idempotentes; estime bloqueios e custos. Teste dados sintéticos e concorrência, checkpoint e contagem pré/pós. Prefira roll-forward se rollback destruir dados.

## Entrega
Migração, testes, estratégia de rollback e critérios.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Coluna ainda usada por versão anterior. Critério: Adiar remoção até comprovar ausência de consumidores. Combine com architecture + offline-data apenas quando necessário.
