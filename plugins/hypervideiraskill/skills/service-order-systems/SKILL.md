---
name: service-order-systems
description: "Projete sistemas de ordem de serviço, oficinas, clientes, orçamentos e estoque."
---
# service-order-systems

## Procedimento
Defina ciclo da OS (abertura, diagnóstico, orçamento, aceite, execução, entrega), responsáveis, fotos, histórico, peças, mão de obra, pagamentos e trilha de auditoria; modele preços e descontos explicitamente; teste portal cliente versus administração.

## Entrega e gate
Estados válidos, autorização, totais verificáveis, histórico não sobrescrito, fluxo mobile e backup.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/RamonSilva20/mapos
- https://github.com/bcit-ci/CodeIgniter

## Protocolo original 3.1 — execução e verificação
Defina estados de OS, transições, numeração imutável, orçamento, aprovação e pagamento parcial. Use valores monetários decimais ou centavos inteiros, trilha de alteração e idempotência. Teste total, duplicata, acesso por papel e impressão.
