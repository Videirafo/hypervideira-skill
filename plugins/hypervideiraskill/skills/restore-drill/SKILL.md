---
name: restore-drill
description: "Comprove recuperação de backups, RPO e RTO em ambiente isolado."
---
# restore-drill

## Procedimento
Inventarie escopo e dependências, valide integridade e acesso autorizado. Restaure em destino não produtivo, confira contagens, checksums e fluxo funcional; registre RPO/RTO medidos. Mantenha originais até aceite.

## Entrega
Relatório de restauração, divergências e rollback.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Backup existente sem teste. Critério: Não declarar recuperável; executar restauração isolada. Combine com infrastructure + qa-release apenas quando necessário.
