---
name: yt-chapters
description: "Gere capítulos de YouTube a partir de transcrição temporizada."
---
# yt-chapters

## Procedimento
Detecte mudanças de assunto e agrupe segmentos; use 00:00 no início, pelo menos três capítulos em ordem, duração mínima de 10 segundos por capítulo para requisitos usuais; confirme regras atuais oficiais; revise rótulos e duração final.

## Entrega e gate
Lista copiável com timecodes válidos e títulos; sem duração/transcrição, solicite dados ou entregue rascunho marcado.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- Brief fornecido pelo usuário; metodologia e rubricas originais. Consultar `references/youtube-playbook.md` na raiz do plugin quando necessário.

## Reforço de homologação 3.0.1
Valide a duração do último capítulo até o fim do vídeo, não apenas diferenças entre inícios. Confirme elegibilidade do canal. Fonte: https://support.google.com/youtube/answer/9884579.

## Protocolo original 3.1 — execução e verificação
Use timestamps reais e rótulos específicos. Valide início zero, ordem estrita, quantidade mínima e duração dos intervalos conforme regra oficial atual. Se faltarem timestamps, entregue tópicos sem tempos inventados; confirme contra versão final do vídeo.

Se houver Python local autorizado e acesso aos arquivos do plugin, use `python tools/hypercheck.py chapters ...` com JSON de parâmetros conforme `references/hypercheck.md`. Caso contrário, aplique a regra manualmente; não invente execução.
