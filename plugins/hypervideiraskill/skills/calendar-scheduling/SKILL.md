---
name: calendar-scheduling
description: "Implemente agenda, calendários, reservas e eventos responsivos."
---
# calendar-scheduling

## Procedimento
Defina timezone IANA, instantes UTC e eventos de dia inteiro; trate recorrência, horário de verão, sobreposição, recursos e permissões; valide drag/drop e cancelamento com servidor; use FullCalendar somente conforme licença e necessidade.

## Entrega e gate
Testes de conflito, fuso, recorrência e acessibilidade; calendário não é fonte única de disponibilidade sem backend.

## Ferramentas e limites
Descubra ferramentas reais e permissões antes de executar. Referência não significa instalação. Não instale dependências, envie dados ou publique sem autorização pertinente; verifique licença, versão, requisitos e custos. Caso falte ferramenta ou dado, entregue a parte possível e sinalize o bloqueio.

## Referências
- https://github.com/fullcalendar/fullcalendar

## Protocolo original 3.1 — execução e verificação
Use intervalos [início,fim), regras de recursos e transação no servidor. Converta horários na borda do sistema; não interprete horário ambíguo de DST sem política explícita. Simule duas reservas concorrentes e cancelamento; UI não substitui validação.

Se houver Python local autorizado e acesso aos arquivos do plugin, use `python tools/hypercheck.py intervals ...` com JSON de parâmetros conforme `references/hypercheck.md`. Caso contrário, aplique a regra manualmente; não invente execução.
