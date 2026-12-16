---
name: public-release-sanitization
description: "Qualifique distribuição pública de software e instruções sem dados privados."
---
# public-release-sanitization

## Procedimento
Inventarie arquivos permitidos, licenças, autoria, dados pessoais, credenciais, histórico Git e artefatos binários. Revise achados sem exibir valores; rotacione exposição confirmada antes de publicar. Verifique versão exata, integridade, público alvo e limitações dos scanners. Não presuma que código público impede cópia.

## Entrega
Manifesto de publicação, gates e riscos residuais.

## Limites
Use somente fontes, ferramentas e ambientes autorizados. Não alegue execução, autorização ou evidência sem verificação. Sem efeitos externos não autorizados.

## Protocolo original 3.1 — execução e verificação
Caso negativo: Scanner sem achados mas histórico não examinado. Critério: Não alegar histórico limpo; verificar escopo ou registrar pendência. Combine com secret-scanning + governance quando pertinente.
