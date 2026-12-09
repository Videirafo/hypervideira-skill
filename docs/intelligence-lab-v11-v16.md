# Intelligence Lab V11–V16 — extensão experimental local

Executar da raiz deste repositório em Python 3.11+ (Windows: py -3.12). Não altera serviços existentes nem instala dependências automaticamente. Mantenha bancos, vídeos, modelos, logs e evidências reais fora do Git. Os exemplos são fictícios. Use um diretório privado de saída já existente.

## V11 — ingestão com proveniência
`python -m scripts.intelligence_lab_v16 ingest --db /path/private/lab.sqlite --project pesquisa --input roteiro.md`

Aceita TXT, Markdown, DOCX (parágrafos do documento principal), PDF textual (pdftotext, primeiras 100 páginas; sem OCR), SRT, MP4/MOV/MKV/WAV/MP3. Para mídia forneça SRT revisado (`--sidecar legenda.srt`) ou modelo Faster-Whisper local (`--model /path/model`, dependência opcional, CPU int8). O primeiro usa legenda fornecida, não reconhecimento de fala. O segundo transcreve localmente e exige revisão. Não analisa semanticamente os quadros de vídeo. Hash da fonte, localização/página/timestamp, método e hash da legenda são preservados; importações repetidas são idempotentes. Direitos e privacidade devem ser verificados antes de importar.

`python -m scripts.intelligence_lab_v16 search --db /path/private/lab.sqlite --project pesquisa --query "voz neural"`

Busca lexical padrão. O backend opcional FastEmbed usa uma pasta de modelo multilíngue previamente instalada (`--model /path/model`); instalação e homologação desta opção no novo ambiente são gates separados. V10 permanece independente.

## V12 — memória persistente e planejamento
`python -m scripts.intelligence_lab_v16 remember --db /path/private/lab.sqlite --project pesquisa --role voice --kind decision --query "Comparar amostras de locução"`

`python -m scripts.intelligence_lab_v16 review --db /path/private/lab.sqlite --project pesquisa --table memory --query ID_RETORNADO`

`python -m scripts.intelligence_lab_v16 plan --db /path/private/lab.sqlite --project pesquisa --role voice --query "Testar locução"`

Memórias não revisadas não entram no contexto aprovado do agente. O planejamento inclui referências marcadas com seu estado, memória por projeto e função, registro durável, custo zero e aprovação humana. Não é um agente LLM autônomo nem dispara tarefas.

## V13 — personagens
Perfil JSON: `{"id":"avatar-demo","environment":"studio","palette":{"cloth":"#2266aa","hair":"#302319"}}`
`python -m scripts.intelligence_lab_v16 character --input profile.json --output avatar.gltf`

Reutiliza o rig glTF 2.0 original, com materiais configuráveis, identidade determinística e animações de caminhada, aceno e expressão. Rig de primitivas articuladas rígidas, não malha deformável nem reconstrução de uma pessoa a partir de fotografia.

## V14 — fonemas
`python -m scripts.intelligence_lab_v16 textgrid --input aligned.TextGrid --audio voice.wav --output phones.json`
`python -m scripts.intelligence_lab_v16 align --input phones.json --audio voice.wav --output aligned.json --fps 30`

Aceita TextGrid longo com exatamente um tier "phones" ou JSON de fonemas temporizados. A classe visual é aproximada, e o tempo vem do alinhamento importado. Confirme que TextGrid e WAV realmente correspondem; o hash vincula o contrato a partir da importação, não prova a origem do TextGrid. Silêncio permanece fechado. Marque fixtures como synthetic_fixture. Revisão auditiva/visual obrigatória.

Opcional: MFA 3.x com dicionário e modelo acústico locais autorizados:
`python -m scripts.intelligence_lab_v16 force-align --audio voice.wav --input transcript.txt --dictionary dictionary.dict --acoustic acoustic.zip --output aligned.json --approve`
Adaptador para a assinatura legacy de MFA 3.x. Não baixa modelos. A execução de MFA/ASR real exige ambiente separado, modelos/licenças e teste real; não foi realizada nesta versão.

## V15 — produção
`python -m scripts.intelligence_lab_v16 render --audio voice.wav --input aligned.json --profile profile.json --output preview.mp4`

Pillow, FFmpeg e ffprobe locais. Produz preview 2D vertical 360x640 com áudio WAV fornecido, visemas e gestos procedurais; não é renderizador 3D fotorealista. Verifica decodificação das duas faixas, metadados e SHA-256. Limites de 60 s e 512 MiB de quadros brutos. Não sobrescreve saídas. Use as vozes locais V10 se disponíveis e autorizadas. Revisão artística permanece pendente.

## V16 — transporte e seleção
`python -m scripts.intelligence_lab_v16 pack --audio voice.wav --input aligned.json --profile profile.json --output job.zip`
`python -m scripts.intelligence_lab_v16 execute-pack --input job.zip --output preview.mp4 --approve`

Transfira manualmente o ZIP por canal autorizado para PC, VPS isolada ou Termux com dependências instaladas. O pacote é privado, não deve ir ao Kaggle. O executor verifica hashes, nomes fixos, tamanho e aprovação. Sem credenciais, scripts ou comandos arbitrários dentro do pacote.

`python -m scripts.intelligence_lab_v16 route --input workers.json`
Formato: {"job":{"purpose":"personal_research","data_class":"synthetic","width":360,"height":640,"segment_frames":30},"workers":[{"id":"pc","kind":"pc","approved":true,"online":true,"terminal_ready":true,"h264":true,"cost_cents":0,"free_bytes":4294967296,"ram_bytes":4294967296,"benchmark_fps":20}]}
Os dados do exemplo são fictícios, não telemetria. Informe benchmarks reais; VPS precisa de isolated_budget_ok, Kaggle requer official_auth e somente pesquisa pessoal elegível e não privada. A recomendação não despacha trabalho. Kaggle deve utilizar o adaptador oficial V3/V10 com notebook privado e dados sintéticos/licenciados. Não contorne cotas.

## Testes
`python -m unittest discover -s tests -p test_intelligence_lab_v16.py -v`
Fixtures de áudio e timing são sintéticas. A execução do preview e a verificação FFmpeg são reais; não certificam naturalidade de voz ou precisão fonética. Não publique sem homologação no destino e revisão das fontes/licenças.

Referências: https://github.com/SYSTRAN/faster-whisper ; https://montreal-forced-aligner.readthedocs.io/en/latest/user_guide/workflows/alignment.html ; https://www.kaggle.com/terms .
