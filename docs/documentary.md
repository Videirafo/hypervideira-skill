# Documentários com painel e animação vintage

Use `python hypervideira.py documentary-plan projeto.json saida --chunk-seconds 5`
com um projeto privado de [intercâmbio](creative-validator.md) e uma pasta nova.
Uma cena cujo ID começa com `vintage-` seleciona o motor de animação retrô.
As demais usam o painel. As legendas aceitam duas linhas de até 48 caracteres
cada. O comando gera captions.srt em UTF-8 e plan.json com intervalos absolutos
[início, fim), amostras de revisão e resumo SHA-256 do projeto canônico.
Conserve o projeto original para ler câmera, camadas e áudio. Confira o resumo
após cada edição. Não confunda esse resumo com a verificação das mídias.

O renderizador local deve consumir os blocos em ordem, usar o número absoluto
do quadro para o movimento e a textura e manter a mesma resolução e cadência.
Confira limites das inserções, anotações, legibilidade e voz. Marque diagramas
e reconstituições. Verifique as fontes de cada afirmação e a licença dos recursos.
Use editorial-media-qa para medir o MP4. Planejar não executa scripts externos,
abre mídias, distribui tarefas nem autoriza publicação.
