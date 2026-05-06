# Core BIM + Infra Predial Library

Data base: 2026-03-13
Modo: SAFE MODE

Esta biblioteca minima organiza ativos BIM iniciais para:

- Vesta
- Vulcano
- Netuno
- Jupiter
- Naiade

Objetivo:

- fornecer um catalogo rastreavel para os fluxos expostos no frontend
- seguir a politica `_proxy`, `_full`, `_hero`
- reutilizar ativos GLB locais ja existentes no repositorio como placeholders seguros

Escopo desta biblioteca:

- `doors`
- `windows`
- `stairs`
- `beams`
- `columns`
- `pumps`
- `lights`
- `outlets`
- `pools`

Contrato desta fase:

- os GLBs desta pasta sao placeholders tecnicos reaproveitados de ativos locais validos
- o catalogo oficial desta biblioteca esta em `catalog.json`
- o consumidor deve tratar `placeholder=true` como sinal para futura substituicao por familias dedicadas
- ainda nao existe picker/frontend dedicado para este catalogo neste sprint
