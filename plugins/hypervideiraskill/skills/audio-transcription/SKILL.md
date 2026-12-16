---
name: audio-transcription
description: "Transcreva áudio e vídeo localmente com Whisper.cpp quando disponível."
---
# audio-transcription

## Procedimento
Valide direitos, idioma, formato e duração; estime recursos; selecione modelo compatível e faça teste curto; obtenha timestamps, revise nomes e trechos incertos; exporte SRT/VTT/JSON conforme uso.

## Entrega e gate
Transcrição e timestamps verificáveis, marcação de inaudíveis, qualidade amostrada; não invente fala ou diarização sem suporte.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/ggml-org/whisper.cpp

## Protocolo original 3.1 — execução e verificação
Divida mídia longa com pequena sobreposição e reconcilie duplicatas por timestamps. Distinga fala incerta de ausência de fala. Exporte SRT/VTT com intervalos monotônicos e revise amostra em começo/meio/fim; não invente identificação de locutores.

## Produção audiovisual integrada
Consulte references/editing-production.md para o fluxo de edição, perfis originais, preservação do cenário, intervalos por frames e gates de entrega. Use o contrato local quando houver cortes e lettering; não confunda estrutura com render validado.
