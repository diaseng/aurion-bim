# Aurion BIM — lacunas das telas dos 9 módulos complementares (27/12/2026, noite)

Ordem do dono 19:28: usar as lacunas mostradas em cada tela, pesquisa
avançada, cobrir tudo rumo a 100%, autonomia total e todo o poder
computacional. Telas: kitnets 12×25, 8 unidades, Lavras/MG,
anteprojeto RT 0/21. Interface congelada: `index.html` sha256
`843f17724f7d3ca9…` idêntico ao da rodada anterior, screenshot
viewport congelada idêntica (`81d072b2…`). Tudo atrás da tela.
Software é ferramenta; veredito é do profissional habilitado.
Cleber Dias, projetista.

## % honesto

Partida ~98,29% (após seleção SINAPI por autonomia). **+0,03 →
~98,32%, falta ~1,68%.** Incremento contido de propósito: fechou o
cálculo/modelagem atrás da tela nos 9 módulos, mas RT 0/21, SINAPI
confirmado RT 0/147 (selecionado Muse 54/147), certidão/levantamento
0, catálogos fabricante 0, merge+CI/PR #2, gateway/NF/termos,
produção/TLS, corpus Minerva e cliente seguem 0/pendentes. Tela→API
segue congelada por ordem do dono.

## Tabela lacuna → cobertura

| Módulo | Lacuna da tela | Fechado atrás da tela | Pendente nomeada / destrave |
|---|---|---|---|
| Vulcano | pórtico espacial, MEF/grelha não-linear, ELU/ELS, protendido/pré-moldado/alvenaria/metálico, detalhamento/pranchas; sem análise global | pórtico espacial 3D rigidez direta (ΣRz ELU-declarada 2.268 kN, N pilar máx 309,1 kN), grelha laje, ELU/ELS verificação com premissas, lista barras/kg, prancha SVG | MEF não-linear pendente; protendido/metálico/alvenaria sem premissa/RT recusados; fundação sem sondagem (circuito pronto, tipo = RT) |
| Jupiter | rede completa, normativo concessionária, uni/multifilar, SPDA, cabeamento, FV integrado; proteção/ampacidade/SPDA ausência | rede C1–C4 lançada, queda trecho a trecho, Ib≤In≤Iz por tabela de entrada, uni/multifilar dados+SVG, SPDA circuito geometria/quantitativo, cabeamento; OA elétrico ambiente→circuito→quantitativo reconciliado (fluxo limpo playlist OA BIM, sem copiar AltoQi): 96 pontos/24 ambientes → 24 circuitos → 51.840 W reconciliado, clash nomeado; provas 8.672 W, 5,16 mm², 46,1 kW | ampacidade sem tabela RT recusa; nível SPDA/risco RT; critério concessionária |
| Netuno | rede AF/AQ/esgoto/pluvial lançada, peças/conexões, detalhamento/quantitativos; AQ/peças/isométrico ausência | rede 8 un. 96 trechos AF/AQ/esgoto + pluvial com IDF, peças contadas, pressão residual Hazen-Williams, pesos, reserva, energia AQ, quantitativos, isométrico SVG; 2.400 L/dia, reserva 4.800 L, Q 1,20 L/s | UHC/DN sem tabela RT; pluvial sem IDF local recusa; residual 2,10 mca/D 53,2 mm/Q 5,34 L/s da tela preservados como referência sem premissa |
| MEP | rede hidrantes/sprinklers dimensionada, gás, climatização; rede/gás/HVAC ausência | hidrantes/sprinklers lançados (Hazen-Williams C declarado, reserva Q×t), rota fuga grafo 7,0 m, gás por premissa declarada, HVAC carga simplificada + seleção conceitual; dispensa sem fonte = recusa | parâmetros IT 17/18 CBMMG e norma gás = premissa RT/PSCIP; limite percurso com fonte/edição |
| Flora | ligar permeável à certidão e irrigação ao Netuno | permeável calculado 102/300=34% hipótese com circuito certidão (sem certidão veredito bloqueado), irrigação ligada Netuno L/dia/pressão/reservatório, catálogo fonte+data ou ausência, sombra/manutenção dados | certidão zoneamento Lavras; catálogo espécies real fonte/data; premissas campo |
| Naiade | sem dimensionamento hidráulico completo provado | lago 31,86 m²: volume, renovação Q=V/t, filtro/Ø, bomba ρgQH/η, perda carga, casa máquinas, bordas/deck, checklist segurança sem veredito | norma piscina edição ausência mantida; profundidade premissa campo; lago fora programa kitnets |
| Apolo | dimensionamento AC/DC, strings×inversor, diagramas, quantitativos; elétrica FV ausência | janela string 4 limites c/ temperatura (demo 6–19 mód., 56 mód.=30,8 kWp), MPPT Isc/Imp, cabos DC/AC, proteções gPV/DPS/disjuntor, unifilar dados+SVG, quantitativos, ligação Jupiter 46,1 kW | geração só com irradiação fonte+data ou hipótese nomeada (fontes Lavras localizadas, não embutidas); datasheets |
| Topos | certidão/levantamento como dado com fonte | certidão dado fonte+data+sha256 conferido, TO/CA/vagas/recuos × exigido, sem certidão bloqueado, perfil Lavras recusa multifamiliar 10×20 citando LC 156/2008 Anexo III (LC 377/2018), kitnets 12×25 passa, declividade mínimos quadrados + curvas nível marching squares | certidão + levantamento do lote real |
| Stadium | nicho, manter leve; dimensões oficiais ausência | catálogo leve fonte pública por modalidade (futsal 40×20, basquete 28×15, vôlei 18×9+3, tênis 23,77×10,97, handebol, praia), recuo/alambrado/marcação/drenagem Q=C·i·A/acessibilidade premissa | modalidade sem fonte recusa; arquibancada/iluminação fora escopo |

Comum às telas: RT 0/21 e executivo bloqueado não mudam (ato do RT);
rótulo SINAPI 0/11 da tela é antigo — base completa ingerida, seleção
Muse 54/147 por autonomia, confirmado RT 0/147, tela intocada.

## Testes e rota

67 testes reexecutados pelo integrador: frente-a 26+6 OA, frente-b 23,
frente-c 12, todos OK (`evidencia-testes.txt`). Kernels Python stdlib
locais CPU; pesquisa web pública só métodos/fontes citáveis com data
em LACUNAS-A/B/C.md; nenhuma tabela normativa paga transcrita,
coeficiente sem fonte = premissa declarada fail-closed, recusas sem
clamp, selo RT vazio em toda saída. Pool gratuito/Colab/LetsCloud não
usados: cálculo determinístico leve local, GPU seria desperdício;
unidades Colab intactas. Descartado: inventar tabela/IDF/irradiação,
assinar RT, tocar UI, publicar/contatar/gastar, merge, PR #2.

## Concorrentes

AltoQi (~R$ 10.704/ano) ganha em QiEstrutural/QiElétrico/
QiHidrossanitário/QiIncêndio/QiGás/QiClimatização/QiFotovoltaico
maduros com bibliotecas e normativos embutidos; Aurion responde com
os 9 módulos num modelo federado, cálculo atrás da tela com premissa
nomeada e recusa honesta, Flora/Naiade/Stadium que AltoQi não cobre.
Revit (~R$ 10.735/ano) ganha autoria/famílias; Archicad
(R$ 8.205–9.652/ano) autoria/render. Valores relatados pelo dono
27/12, não reverificados nesta rodada.

## Falta / destravas

RT confirmar SINAPI e premissas/tabelas, assinar 0/21; certidão +
levantamento Lavras; sondagem; IDF local; irradiação coordenadas
fonte+data; datasheets FV; catálogos fabricante fonte/data; MEF
não-linear; tela→API ao descongelar; merge+CI/PR #2 dono;
gateway/NF/termos Asaas por último; produção/TLS; Minerva corpus;
cliente.
