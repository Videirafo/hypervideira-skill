---
name: secret-scanning
description: "Detecte segredos em código, commits e artefatos usando Gitleaks quando disponível."
---
# secret-scanning

## Procedimento
Identifique escopo autorizado, use versão fixa, execute scan redigido em mudanças/histórico conforme necessidade; não imprima valores de segredos; trate achado com revogação/rotação, correção e revisão de histórico; não reescreva histórico sem aprovação.

## Entrega e gate
Relatório redigido com localização e tipo, gate CI, falso positivo justificado; nenhuma credencial exposta.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/gitleaks/gitleaks

## Protocolo original 3.1 — execução e verificação
Verifique árvore e histórico autorizado com ferramenta disponível. Redija valor e não reproduza segredos; oriente revogação/rotação e prevenção. Diferencie scanner heurístico de auditoria; não altere histórico sem autorização explícita.
