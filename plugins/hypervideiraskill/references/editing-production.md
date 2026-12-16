# Edição audiovisual — produção original por etapas

Adaptação metodológica própria de conceitos de um kit de edição fornecido pelo usuário. Nenhum catálogo, instalador, template, identidade de criador ou peso de modelo foi redistribuído. As licenças citadas pelo material não constituem verificação independente.

## Fluxo

1. Preparo: preservar fonte, limpar voz sem destruir características, medir áudio e transcrever com motor autorizado.
2. Montagem: decidir cortes com base no sentido, marcar pausas intencionais e remapear os intervalos por frames.
3. Storyboard: selecionar uma direção original, prever cenas, lettering, legendas, ritmo, movimento e zonas seguras; aprovar antes de renderizar.
4. Ativos: confirmar direitos e preservar cenário e identidade; usar máscara somente quando necessária.
5. Composição: reutilizar motor existente, validar CSS/SVG e inspecionar quadros de abertura, transições e encerramento.
6. Câmera: enquadramento suave por sujeito, sem cortes de boca ou gestos relevantes; travar câmera quando a máscara exigir.
7. Som: priorizar inteligibilidade; escolher efeitos com direitos comprovados; medir loudness e pico conforme destino. Para uma prévia social, avaliar alvo de -14 LUFS e teto de -1 dBTP, sem impor a todas as plataformas.
8. Revisão: verificar MP4, frames, som, continuidade, acessibilidade, licenças e aprovação por revisão. Guardar lições por projeto e perfil, somente após revisão.

## Direções originais

- Editorial: composição modular, contraste entre superfícies, tipografia expressiva e cores semânticas; não copiar paletas de terceiros.
- Glass HUD: interfaces sobrepostas, profundidade e transparência controladas, leitura acima da decoração; preservar ambiente real e zona do rosto.
- Teatral: lettering em movimento, planos físicos, curvas, escala, gestos e cortes dramáticos, sem imitar identidade de criador.

A marca controla tipografia, acento e identidade, mantendo cores funcionais. Lettering só substitui legenda quando a informação falada for preservada. Use alternativas legíveis para movimento reduzido quando apropriado.

## Ferramentas opcionais

FFmpeg e ffprobe para medição e montagem; HyperFrames para composições web; RNNoise e faster-whisper para voz; PySceneDetect para cortes; YuNet e MediaPipe para rastreamento consentido; BEN2 para máscaras; Depth Anything V2 Small e SAM 2.1 small para profundidade e segmentação; CLAP para busca de áudio. Cada motor, modelo e conjunto de pesos exige revisão própria de origem, versão, licença, recursos e autorização. O kit alerta para restrições de variantes Depth Anything V2 e uso interno de Demucs. Não assumir direito comercial, custo zero ou instalação. Não baixar pesos nem executar instaladores em lote.

## Contrato local

Use tools/editing_contract.py com JSON de schema 1: fps, source_frames, profile, keep, scenes, captions e lettering. Os intervalos start/end são frames semiabertos; keep refere-se à fonte, demais listas ao resultado. Os perfis permitidos são editorial, glass-hud e theatrical; cenas camera, hud, canvas, demo, split e impact. O campo equivalent_caption é booleano e declaratório; a validação subtrai intervalos de lettering equivalente sem descartar demais legendas. O relatório contém mapa temporal, revisão e oito etapas pendentes de evidência. Não renderiza nem aprova conteúdo. Combine com o validador criativo, fila editorial e media QA já existentes.
