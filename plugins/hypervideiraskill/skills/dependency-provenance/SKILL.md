---
name: dependency-provenance
description: "Avalie dependências, SBOM, licenças e cadeia de fornecimento."
---
# dependency-provenance

## Procedimento
Inventarie dependências diretas e transitivas por lockfile; verifique origem, licença, manutenção, advisories e hashes disponíveis. Priorize risco explorável e alternativas. Não instale código não revisado.

## Entrega
Inventário, riscos, decisão e evidências.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Dependência sem licença clara. Critério: Não incorporar até revisão de direitos. Combine com security-privacy + research apenas quando necessário.
