---
name: yt-retention
description: "Analise retenção de YouTube a partir de exportação autorizada e transcrição."
---
# yt-retention

## Procedimento
Leia colunas/unidades, duração e população; converta percentual em segundo quando houver duração; alinhe curva e transcript, compare quedas locais e trechos estáveis; priorize mudança acionável; não confunda correlação e causa; diferencie dados amostrados de timestamps exatos.

## Entrega e gate
Tabela tempo, variação em pontos percentuais, trecho falado, hipótese e alteração; sem arquivo, entregue plano e peça dados, sem inventar curva.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- Brief fornecido pelo usuário; metodologia e rubricas originais. Consultar `references/youtube-playbook.md` na raiz do plugin quando necessário.

## Reforço de homologação 3.0.1
Valide duração positiva, posições finitas dentro do vídeo e unidades; retenção relativa pode superar 100% em replays. Reporte pontos percentuais, não queda relativa, e precisão da amostragem.

## Protocolo original 3.1 — execução e verificação
Valide duração, escala e janela amostral; converta posição percentual em segundos só se unidade confirmada. Relacione quedas à fala real com tolerância de amostra e rotule hipótese causal. Retenção acima de 100% pode refletir replay; não trunque.

Se houver Python local autorizado e acesso aos arquivos do plugin, use `python tools/hypercheck.py retention ...` com JSON de parâmetros conforme `references/hypercheck.md`. Caso contrário, aplique a regra manualmente; não invente execução.
