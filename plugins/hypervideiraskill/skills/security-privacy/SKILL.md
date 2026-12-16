---
name: security-privacy
description: "Audite segurança, autenticação, autorização, RLS, segredos, privacidade e riscos de agentes."
---
# Security Privacy

## Procedimento
Faça threat model e revise limites de confiança. Verifique privilégio mínimo, tenant isolation, validação, rate limits, logs redigidos e tratamento de segredos. Não exponha chaves; use dados mínimos. Teste cenários negativos em ambiente autorizado.

## Entrega
Riscos, remediação e validação auditável.

## Limites
Aplique proporcionalmente à tarefa. Respeite políticas da plataforma e do projeto, autorizações e dados disponíveis. Nunca declare ação ou validação não realizada. Consulte referências do pacote quando necessário; não presuma ferramentas instaladas.

## Protocolo original 3.1 — execução e verificação
Desenhe limites de confiança e matriz de acesso; teste negação, IDOR, sessão expirada e isolamento A/B. Aplique menor privilégio e redija logs. Corrija e reteste; não afirme ausência de vulnerabilidades por scan único.
