---
name: evidence-provenance
description: "Registre origem, revisão e integridade de evidências operacionais."
---
# evidence-provenance

## Procedimento
Defina identificador de artefato, origem autorizada, data, revisão e hash quando aplicável. Vincule gates à revisão exata; rotule hipótese e fixture. Não inclua identificadores privados em distribuição.

## Entrega
Manifesto de evidência e lacunas.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidências não verificadas. Sem mudanças externas ou de produção por padrão.

## Protocolo original 3.1 — execução e verificação
Caso negativo: CI verde em outro commit. Critério: Não reutilizar aprovação para o commit atual. Combine com documentation-handoff + qa-release apenas quando necessário.
