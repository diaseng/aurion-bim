# Auditoria sequencial — cadwork → Dietrich's → hsbcad (engenharia reversa limpa)

Fontes públicas lidas em 27/12/2026. Fluxo estudado, nada copiado de
tela/texto/dataset/biblioteca/formato proprietário. Nada
publicado/contatado/gasto.

## 1. cadwork
Fluxo público: nós/eixos 3D e elementos lineares/sólidos, encaixes
tradicionais e conectores, listas e interfaces CNC/BTL-BTLx.
Fontes: https://www.cadwork.ca/en/modules/cnc-interface/ ·
https://ftp.cadwork.ch/CADWORK.FTP/MANUALS/english/Timber/old/Version9/man_3d_9_an.pdf
Lacuna Aurion: peça definida por eixo 3D com referencial local da
seção, nós por tolerância, sólido prismático da mesma GUID.

## 2. Dietrich's
Fluxo público: modelo único de madeira/painéis/telhado → listas de
corte, desenhos de montagem e saída CNC BTLx/BVX; construção livre
3D para encaixes complexos.
Fontes: https://www.dietrichsna.com/ · https://www.dietrichsna.com/solutions
Lacuna Aurion: conjuntos de produção/montagem reconciliados e
operações posicionadas ao longo do eixo com face declarada.

## 3. hsbcad / hsbDesign
Fluxo público: detalhamento de madeira/painéis dentro de Revit/
AutoCAD, toolsets timber/stickframe/CLT, documentos de produção e
ligação com CNC.
Fontes: https://www.hsbcad.com/solutions/design-toolset-revit ·
https://www.hsbcad.com/designforoffsitemanufacturingsoftware
Lacuna Aurion: painel como agrupamento de produção com quantitativo
próprio, sem depender de hospedeiro BIM de terceiro.

## BTL — limite honesto
BTL/BTLx é formato de intercâmbio peça+usinagem usado por esses
softwares para CNC. O Aurion exporta **XML próprio, apenas tipo BTL
no conceito**, declarado `nao-btl-btlx`: não é BTL/BTLx, não promete
controlador/máquina. Conversão para formato aberto/licenciado, com
validação em máquina do cliente, é etapa futura nomeada.
Fonte de contexto: https://www.softxpert.ch/en/btlx-cnc-anbindung.php

## Mapa objetivo → operação → lacuna → teste
| Objetivo | Operação adaptada | Lacuna fechada | Prova |
|---|---|---|---|
| Modelar madeira 3D | eixo início/fim + referência de seção | referencial local ortonormal, 8 cantos sólido | diagonal 45°, comprimento √2 |
| Encaixar | ponto do encaixe sobre os dois eixos | posição ao longo, face, ângulo entre eixos, profundidade RT | E5 a 2,0 m no pilar, 45° |
| Produzir | operações genéricas por peça | corte/marcação/espiga/furo/entalhe reconciliados | 79 operações no ensaio |
| Montar | conjunto + painel | volume/massa por conjunto e painel | pórtico 10 + cobertura 3 peças |
| Intercambiar | XML próprio tipo BTL | export + reimportação reconciliada | round-trip 13 peças/79 operações |
| Não errar calado | proximidade sem encaixe | alerta nomeado | remover E13 gera alerta PIL1×FRE1 |
