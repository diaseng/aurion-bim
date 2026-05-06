# Demo Script Go-Live Controlado

Projeto base fixo: `examples/go_to_market_demo.json`

Narrativa:
"Do terreno ao orcamento em minutos" para engenheiros e arquitetos de pequenos escritorios.

Roteiro padrao:
1. `Topos` -> importar terreno (`~10s`)
2. `Topos` -> ver mapa + satelite (`~10s`)
3. `Topos` -> detectar ambiente e converter arvores/agua (`~10s`)
4. `Vesta` -> gerar massa -> edificio (`~20s`)
5. `Structural` -> rodar analise (`~10s`)
6. `Saturno` -> gerar custo (`~10s`)
7. `Vesta` -> gerar documentacao (`~10s`)

Tempo alvo:
- `80s` a `120s`

Checklist de execucao:
- confirmar que OSM/satelite/terreno carregaram ou entraram em fallback controlado
- confirmar que Flora/Naiade nao duplicaram elementos ao reconverter
- confirmar que `POST /vesta/massing/clear` e `POST /vesta/massing/reset` permitem nova tentativa
- confirmar que o PDF final abre como prancha tecnica MVP
- confirmar que a demo termina mesmo com degradacao externa
