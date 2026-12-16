---
name: code-review
description: "Revise código, diffs, pull requests, dependências e mudanças antes de integração."
---
# Code Review

## Procedimento
Analise diff e contexto; priorize bugs, regressões, segurança, concorrência e contratos. Identifique local e evidência de cada achado; proponha correção mínima. Não declare aprovação sem gates reais.

## Entrega
Achados por severidade e decisão fundamentada.

## Limites
Aplique proporcionalmente à tarefa. Respeite políticas da plataforma e do projeto, autorizações e dados disponíveis. Nunca declare ação ou validação não realizada. Consulte referências do pacote quando necessário; não presuma ferramentas instaladas.

## Protocolo original 3.1 — execução e verificação
Reproduza defeitos com exemplo mínimo e diferencie achado de sugestão. Classifique bloqueadores por impacto e probabilidade, cite arquivo/linha e proponha teste. Verifique alterações em contratos, migrations, permissões e rollback; não confunda CI antigo com evidência atual.

## Qualidade 3.3
Em alterações não triviais, aplique clean-engineering e os critérios do projeto; diferencie métricas medidas de estimativas, preserve contratos e exija evidência no SHA avaliado. Não introduza dependência, reescrita ou exclusão de código apenas para melhorar pontuação.
