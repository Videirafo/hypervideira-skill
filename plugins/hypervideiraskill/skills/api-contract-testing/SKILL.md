---
name: api-contract-testing
description: "Teste contratos de API e compatibilidade produtor-consumidor."
---
# api-contract-testing

## Procedimento
Defina schema, status, autenticação e erros; cubra versões, valores limite, retries e autorização cruzada. Compare contratos publicados e reais em sandbox. Evite credenciais nos fixtures.

## Entrega
Matriz de contratos e testes negativos.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Resposta 200 com schema quebrado. Critério: Falhar contrato mesmo com status de sucesso. Combine com architecture + clean-engineering apenas quando necessário.
