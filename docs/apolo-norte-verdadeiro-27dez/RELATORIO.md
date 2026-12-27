# Apolo norte verdadeiro + seletor de norte do projeto — Aurion ~98,42% -> ~98,43%
Falta ~1,57% interno, fora de legenda. Interface congelada
(index.html sha256 843f1772... identico), cobertura atras da tela.
Ordens do dono 27/12 20:02-20:03. Coordenado com E2 Flora/OSM
(executado, ~98,42%): obstaculos consomem camadas OSM do E2
(predio/vegetacao) + terreno Topos, sem colisao de arquivos.

## Seletor de norte do projeto inteiro
Referencia unica do projeto: verdadeiro | magnetico | projeto,
valendo Topos/Vesta/Apolo/Jupiter/Flora/Naiade/Stadium/Mercurio/
Documentacao. Declinacao magnetica com fonte+data+coordenadas
obrigatorias (az_verdadeiro = az_magnetico + D, leste +); angulo do
norte do projeto com declarante+data (az_verdadeiro = az_projeto + A).
Conversao entre os tres explicita; azimute carrega a referencia e
comparar referencias distintas sem converter = recusa
MISTURA_REFERENCIAS_NORTE_SEM_CONVERSAO. Trocar o seletor versiona,
nunca reinterpreta azimute antigo. Rotulo de prancha com referencia,
declinacao/fonte/data, angulo do projeto/declarante/data, coordenadas,
NAO APROVADO prefeitura, RT vazio.

## Apolo placas solares
Azimute da placa declarado em qualquer referencia, convertido p/
verdadeiro/magnetico/projeto na saida. Ideal hemisferio sul = norte
verdadeiro (0), desvio nomeado, inclinacao referencia |latitude|
premissa declarada, fator cos do desvio premissa simplificada.
Posicao solar Cooper+hora solar premissa declarada. Sombreamento
amostra horaria 9-15h obstaculos predio OSM (altura estimada rotulada
nao levantamento)/vegetacao/terreno, fracao amostra separada, nao e
perda anual. Geracao so com irradiacao fonte+data + PR declarado;
sem isso geracao=null ausencia declarada (SunData/CRESESB ou Atlas
LABREN/INPE nas coordenadas). Ligacao Jupiter cobertura potencia.

## Prova ensaio declarado kitnets 12x25 Lavras
Declinacao -21 e angulo projeto +12 ENSAIO rotulado, nao dado do lote.
Placa 348 projeto = 0 verdadeiro = 21 magnetico, desvio ideal 0,
inclinacao 21, 30,8 kWp, demanda Jupiter 46,1 kW, geracao ausencia
declarada, sombra amostra dia 355: 0/7h. 15/15 testes OK.

Pendentes: declinacao real NOAA/IGRF nas coordenadas do lote, angulo
do projeto do levantamento/RT, irradiacao fonte+data, sombreamento
horario anual/geometria real, tela seletor ao descongelar, merge/CI.
RT vazio, veredito do profissional, SINAPI por estado preco fora.
Nada publicado/contatado/gasto, Asaas por ultimo, zero cliente.
