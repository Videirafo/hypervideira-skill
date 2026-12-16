---
name: media-vision
description: "Use visão computacional para landmarks, mãos, pose, tracking e mídia em tempo real."
---
# media-vision

## Procedimento
Defina tarefa, entradas e métricas; escolha modelo MediaPipe compatível, resolução e FPS; trate oclusões e baixa confiança; processe localmente quando possível e use dados consentidos; evite inferências sensíveis e identificação pessoal.

## Entrega e gate
Demo/algoritmo e benchmarks reais quando disponíveis, erro e latência medidos, fallback; não confunda landmarks com identidade.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/google-ai-edge/mediapipe

## Protocolo original 3.1 — execução e verificação
Defina tarefa, consentimento, latência, qualidade da captura e limiar de confiança. Use landmarks/segmentação somente quando apropriado; não identifique pessoas nem infira atributos sensíveis. Teste baixa luz, oclusão e falso positivo; não force resultado.
