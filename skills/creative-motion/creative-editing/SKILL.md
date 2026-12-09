---
name: hypervideira-creative-editing
description: Direção narrativa, montagem, atuação, composição e som sincronizado para vídeo.
---
# Creative Editing & Sound Design
Competência complementar ao Creative Motion. Use para shorts, diálogos, telepatia, motion graphics e edição de gravações. Comece pelo brief, finalidade, público, formato, direitos e orçamento zero por padrão. Defina intenção narrativa, ações observáveis e identidade. Corrija exposição e balanço de branco antes da montagem. Decupe e congele a revisão antes de deslocar voz; para J-Cut, antecipe áudio da próxima cena mantendo referência ao corte e ponto final sincronizado. Não sobreponha falas por acidente. Revise o trecho antes e depois do corte.
Use inserts para ilustrar, overlays apenas em mudanças motivadas, letterings para informação-chave e captions para transcrever. Fixe identidade tipográfica. Planeje cores pelo SENTIR: sensação, emoção, narrativa, temperatura, intensidade e relevância na identidade. Escolha valores por cena, não por associações universais.
Dinamismo: ação motivada e variação corporal. Diálogo: eixo, olhar, contraste de personagens, reações. Telepatia: voz em off primeiro, atuação sincronizada sem lip-sync dessa voz.
Associe efeitos a eventos visuais, use biblioteca autorizada e trilhas recorrentes por emoção. Preserve voz inteligível, evite clipping e efeitos excessivos. Não invente alinhamento fonético; áudio ausente é pendência.
Use presets.json e templates/*.json. O checker em validate.py verifica a estrutura local; não é renderizador nem aprova qualidade artística. Consulte README.md para o contrato e testes. Manter projetos independentes; adapters devem mapear IDs, frames e recursos para contratos existentes sem perda.

For procedural V2–V10 exports and a bounded 30-second technical preview, see README-v10.md and scripts/creative_editing_v10.py. Reject unsupported imported media rather than lose tracks; review actual audio and frames.

For V11–V20 verified local media conform, use README-v20.md and scripts/creative_editing_v20.py. Never report test tones as narration or upscale as native Full HD; require real model, alignment and artistic review for delivery.

For V21–V30 original two-character native 2D preview, local audio editor and LUT, consult README-v30.md. Distinguish non-neural speech fallback, amplitude-based mouth animation, native local rendering and external neural/Compute Lab gates.

For V31–V40, see README-v40.md: two original independent 3D rigs, sandboxed WebGL2, audio-bound amplitude motion, portable review manifests and recorded neural installation blocker. Do not equate technical QA with listening approval or remote execution.

For V41–V50 neural speech, measured synthesis phoneme intervals, frame-sampled visemes, local audio editor bridge and resumable 3D dialogue film, consult README-v50.md. Do not claim arbitrary recorded-audio alignment, natural acting, photorealism or distributed render without evidence.

V60: see README-v60.md for native Full HD film, prosody presets, portable worker and AV editor contract; technical QA is not artistic approval.

V70: see README-v70.md for verified Windows/VPS round-trip preview, pinned Tiny-Voca voice adapter, experimental 52 facial morphs, cloth solver and native 30fps proof. Separate artistic, reconstruction, grasp, scheduler and release gates.
