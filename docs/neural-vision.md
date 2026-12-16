# Visão neural e sincronização de fala — piloto local

O módulo neural-vision recebe fonte, --model-dir e --output-dir privado, fora do repositório. Para selecionar um personagem, --roi X1 Y1 X2 Y2 solicita um recorte explícito antes da inferência, mantendo o alpha na resolução original. --reference recebe uma máscara de referência independente para medir IoU; --clean-plate recebe um fundo sem personagem fornecido pelo operador. O modelo não inventa regiões ocluídas. Sem máscara de referência não há aprovação automática do recorte. A saída inclui PNG RGBA, profundidade de 16 bits e MP4 de 60 frames. A câmera é perspectiva por camadas com profundidade relativa; não é reconstrução métrica 3D. O fundo aproximado pode produzir halos ou duplicações. Revisão humana é obrigatória.

## Modelos revisados

- PramaLLC/BEN2, revisão e48a20765fb421d19dcdb0bf3cc61e802ca5ec8f, BEN2_Base.onnx; MIT declarada no catálogo e no código, versão aprimorada comercial separada. Não redistribuir pesos.
- onnx-community/depth-anything-v2-small, revisão 4472b7362082ad9968fee890ca0f1e5aca36b93d, onnx/model.onnx; Apache-2.0 declarada; deriva do Depth Anything V2 Small. Pesos conferidos por SHA-256 do LFS de origem, inferência CPU ONNX Runtime, duas threads.
- Systran/faster-whisper-tiny, revisão d90ca5fe260221311c53c58e660288d3deb8d356, MIT declarada; Faster Whisper 1.2.1 CPU int8. Nenhuma dependência neural é instalada pelo CLI. O ambiente precisa de NumPy/Pillow/ONNX Runtime para visão, Faster Whisper e FFmpeg para fala. Não carregue código remoto, use pesos locais revisados.

## Timestamps

Use word-captions VOICE.wav --model DIRETORIO --output DIRETORIO_PRIVADO e opcional --expected ROTEIRO.txt. O áudio é decodificado localmente para PCM mono 16 kHz. Os timestamps são estimativas do reconhecimento; valide ordem, limites e confiança. A comparação por distância de edição fornece WER, sem corrigir silenciosamente as palavras. Os arquivos words.json e words.srt são rascunhos, nunca aprovação de publicação.

## Evidência de 16/12/2026

- BEN2 e Depth Anything executaram sobre personagem sintético de 640 x 480; 60 frames de parallax foram decodificados. O recorte global reteve cenário: IoU 0.3360. A região escolhida explicitamente pelo operador atingiu IoU 0.9777 contra a silhueta independente do desenho. Não é benchmark de fotos reais.
- Whisper Tiny gerou 17 palavras para roteiro de 15: cinco edições, WER 0.3333. Transcrição inicial não aprovada.
- Motion Pro executou o próprio importador e pro_engine.py: 360 x 640, 225 frames a 15 fps, 15 segundos, H.264/AAC, áudio silencioso. VMotion executou o importador e exportação web nativa: 960 x 540, VP9, 446 frames, duração remuxada 15.007 s. Não são homologações Full HD de produção; nenhum aplicativo publicado.
- O preflight do VMotion 3D/Remotion bloqueou render com 85.36% de swap utilizado, acima do limite de 75%. Não desativar essa proteção. Use executor independente compatível e revisão de voz/visual. Os testes web 2D são independentes.

### Refinamento verificado
- A seleção explícita da região obteve IoU 0.9777 antes da quantização do alpha (0.9778 depois); a renderização refinada com fundo limpo sintético e perspectiva em camadas obteve 60 frames, 49 distintos, 2 s. Não foi inferida geometria ocluída.
- A opção --scene-manifest recebe uma lista de intervalos start/end em segundos e text. Processa separadamente cada intervalo da faixa de voz, condicionando o reconhecimento ao texto conhecido. No teste de narração sintética, 15/15 palavras coincidiram, WER zero, mas duas palavras tiveram confiança inferior a 0.5. Esse resultado assistido não representa acurácia independente de ASR, nem garante precisão temporal. Revisão obrigatória.
