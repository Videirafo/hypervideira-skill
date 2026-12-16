# HyperCheck — utilitários originais
Python 3, biblioteca padrão, sem rede, sem gravação, sem credenciais. Execute somente em ambiente autorizado; não é servidor nem integração automática. A CLI recebe objeto JSON por argumento (ou `-` para stdin), imprime JSON e usa código 2 para entrada inválida. Resultados `valid: false` e `fits: false` são diagnósticos, não erros de execução.

| Operação | Exemplo de objeto JSON | Resultado |
|---|---|---|
| ratio | `{"target":20000,"baseline":[2000,2000]}` | 10x, amostra exploratória |
| retention | `{"duration":60,"position":50,"before":80,"after":55}` | 30s, queda 25 pp |
| chapters | `{"duration":60,"starts":[0,20,50]}` | válido sob regra local |
| intervals | `{"items":[{"id":"a","start":10,"end":11},{"id":"b","start":10.5,"end":12}]}` | conflito a/b |
| frames | `{"fps":30,"seconds":12}` | 360 frames |
| budget | `{"available":8,"tasks":[2,3],"reserve":1}` | 2 horas restantes |
| hook | `{"scores":[2,1,2,2,1]}` | 8/10 editorial |

Exemplo: `python tools/hypercheck.py frames '{"fps":30,"seconds":12}'` (Bash; em PowerShell, prefira enviar JSON por stdin). Entradas devem vir de dados autorizados. A ferramenta não coleta métricas, não verifica comparabilidade, não detecta concorrência de banco, não renderiza vídeo e não verifica políticas vigentes. Use verificação independente quando necessária.
