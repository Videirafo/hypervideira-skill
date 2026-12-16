---
name: yt-viral
description: "Identifique vídeos fora da curva em um nicho, inclusive canais pequenos."
---
# yt-viral

## Procedimento
Colete vídeos públicos comparáveis por canal, formato e idade; use média aritmética de visualizações de 10–20 vídeos anteriores comparáveis como baseline (informe também a mediana para robustez), exclua o vídeo-alvo; calcule razão views/baseline, descarte baseline zero e sinalize amostras pequenas; separe Shorts e longos; classifique por razão, não por views brutas.

## Entrega e gate
Tabela com canal, vídeo, views, média, mediana, razão, data, link e tamanho da amostra; nenhuma métrica inventada.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- Brief fornecido pelo usuário; metodologia e rubricas originais. Consultar `references/youtube-playbook.md` na raiz do plugin quando necessário.

## Reforço de homologação 3.0.1
Rejeite baseline vazio, zero ou valores negativos/não finitos; amostras abaixo de 10 são exploratórias e não equivalentes ao ranking principal. Registre janela de idade e exclusão do alvo.

## Protocolo original 3.1 — execução e verificação
Compare amostras anteriores por canal, formato e idade; exclua alvo, duplicatas e dados inválidos. Informe razão pela média e mediana de controle, amostra e fonte. Use mínimo de 10 para ranking principal; marque casos menores exploratórios e não prometa viralização.

Se houver Python local autorizado e acesso aos arquivos do plugin, use `python tools/hypercheck.py ratio ...` com JSON de parâmetros conforme `references/hypercheck.md`. Caso contrário, aplique a regra manualmente; não invente execução.
