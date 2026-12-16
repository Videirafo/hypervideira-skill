---
name: qa-release
description: "Teste e homologue software, CI, regressões e releases; prepare publicação e rollback."
---
# Qa Release

## Procedimento
Defina critérios e matriz de testes. Execute apenas testes disponíveis e registre comando, SHA, ambiente e resultado. Diferencie smoke, unitário, integração, E2E e validação manual. Não contorne gates. Merge/deploy requer autorização e rollback preparado.

## Entrega
Relatório de gates, evidências e decisão go/no-go.

## Limites
Aplique proporcionalmente à tarefa. Respeite políticas da plataforma e do projeto, autorizações e dados disponíveis. Nunca declare ação ou validação não realizada. Consulte referências do pacote quando necessário; não presuma ferramentas instaladas.

## Reforço de homologação 3.0.1
Diferencie aprovação estrutural, testes determinísticos de regras, execução real de ferramentas e teste comportamental no host. Uma categoria aprovada não substitui outra. Use NO-GO de publicação quando os gates exigidos não tiverem evidência.

## Protocolo original 3.1 — execução e verificação
Classifique testes por unidade, contrato, integração, E2E, segurança e comportamento. Registre comando, versão/SHA, saída e ambiente; PASS exige prova. Use matriz GO/NO-GO com bloqueadores; não substitua testes de host por fixtures.

## Qualidade 3.3
Em alterações não triviais, aplique clean-engineering e os critérios do projeto; diferencie métricas medidas de estimativas, preserve contratos e exija evidência no SHA avaliado. Não introduza dependência, reescrita ou exclusão de código apenas para melhorar pontuação.
