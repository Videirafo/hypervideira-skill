# Creative Editing & Sound Design — v1.0.0
Módulo original de planejamento e validação, complementar aos motores existentes.

## Começar
Na raiz do repositório:
```sh
python3 skills/creative-motion/creative-editing/validate.py skills/creative-motion/creative-editing/templates/vertical-30s.json
python3 skills/creative-motion/creative-editing/test_validate.py
```
Sem dependências externas. No Windows substitua python3 por py -3.
Templates são esboços, não mídia renderizada. Estados draft e review são distintos de aprovação. O checker somente avalia consistência estrutural.

## Contrato creative-editing/1
Intervalos em frames inteiros, início inclusivo e fim exclusivo. Cenas contíguas cobrem o projeto. Cada asset tem id, rights ("original", "licensed" ou "pending") e referência local relativa ao projeto. Licença precisa de comprovação humana. Faixas de áudio: id, kind (voice, music, sfx), assetId, start, end, gainDb. Cada efeito deve ter triggerFrame dentro de sua faixa. Legendas têm start, end, text. J-Cuts: sceneId, audioId, leadFrames; início da voz = início da cena menos leadFrames e fim = fim da cena. Esta versão limita o J-Cut a voz que termina com a cena; outros arranjos requerem adaptação explícita. A decupagem deve estar locked. Não execute caminhos importados; resolva dentro de raiz autorizada e confira arquivos e hashes no adapter. Revisão requer voz e captions e aprovação visual, auditiva e alinhamento; isso não comprova a revisão humana.
## Integração
VMotion e Motion Pro: mapeie para suas timelines independentes; converta frames preservando duração e IDs, valide assets, preserve ordem das camadas e diferencie captions de letterings. O renderer deve implementar blur, máscaras, ducking e fade de acordo com seus recursos. Compute Lab: use o manifesto para planejar tarefas locais, sem despacho automático. Não altere contratos, projetos nem deploys existentes.
## Origem e limites
Inspirado nas aulas de edição prática, cores e formatos criativos de um material educacional fornecido privadamente. Regras, esquemas, paletas e templates são implementações originais; não há texto integral do curso, pack de terceiros ou links privados redistribuídos. Alguns resumos são incompletos. Não inferir técnicas das aulas sem conteúdo. Licenças de mídia externa não verificadas.
## QA real antes da entrega
Revisar identidade, continuidade, J-Cut audível, sincronização visual/voz, contraste, margens, português, voz natural, picos e mix, frames reais e metadados. Registrar SHA e aprovação humana vinculada ao artefato. Sem alegar publicação ou renderização com apenas JSON válido.
