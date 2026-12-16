---
name: remotion-video
description: "Crie vídeos programáticos com React e Remotion."
---
# remotion-video

## Procedimento
Defina composição, dimensões, FPS, duração em frames e assets; parametrizar cenas, interpolar motion, inserir legendas e áudio; valide render em amostra, depois completo; verifique licença e direitos de fontes, músicas e imagens.

## Entrega e gate
Código de composição editável, props, render ou comando verificado; sem cortes de texto, frames pretos ou áudio desalinhado.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/remotion-dev/remotion

## Protocolo original 3.1 — execução e verificação
Fixe fps, dimensões e duração; calcule frames com política de arredondamento explícita. Sincronize áudio/legendas e teste frames de início, transição e final. Valide codec, duração e licença antes de distribuir; sem runtime entregue composição ou plano.

Se houver Python local autorizado e acesso aos arquivos do plugin, use `python tools/hypercheck.py frames ...` com JSON de parâmetros conforme `references/hypercheck.md`. Caso contrário, aplique a regra manualmente; não invente execução.
