---
name: tenant-isolation-testing
description: "Homologue isolamento multi-tenant e autorização em APIs e bancos."
---
# tenant-isolation-testing

## Procedimento
Monte matriz de papéis, tenants, recursos e operações; teste leituras, escritas, exportações, arquivos e jobs com usuários sintéticos. Valide políticas no servidor, inclusive acesso cruzado por IDs e relações. Não use privilégios administrativos como prova do comportamento de um usuário.

## Entrega
Matriz de acesso, testes negativos e evidências por revisão.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidência sem verificação. Sem efeitos externos não autorizados.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Usuário de A adivinha ID de B. Critério: Negar acesso e não revelar existência ou conteúdo. Combine com security-privacy + api-contract-testing quando pertinente.
