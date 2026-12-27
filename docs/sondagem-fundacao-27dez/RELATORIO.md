# Sondagem e fundações — campo/circuito RT (27/12/2026)
Aurion ~98,34% → ~98,35% (falta ~1,65%), +0,01 honesto: circuito de
sondagem atrás da interface congelada (index sha256 843f1772… idêntico),
sem inflar. Ordem do dono 19:44: RT coloca laudo e projetos de
sondagem, software calcula tudo, RT concordando gera projetos e assina
a responsabilidade técnica.

## O que foi implementado (`aurion_sondagem_fundacao.py`)
1. **Campo/intake do RT** — arquivo do laudo (PDF/qualquer) + dados
   estruturados: furos (id, x, y, cota), camadas (de/ate, Nspt, solo),
   nível de água, responsável/empresa/data. SHA-256 do arquivo,
   quarentena nomeada (campo ausente, descontinuidade de camada,
   camada inválida/sem solo), nenhum valor inventado.
2. **Modelo geotécnico fail-closed** — perfil por Nspt mínimo entre
   furos na faixa de apoio; tensão admissível por coeficiente declarado
   com fonte/data (premissa RT, nenhuma tabela normativa transcrita);
   sondagem rasa para o apoio = recusa nomeada.
3. **Cálculo completo de fundações** — sapatas por tensão admissível
   (lado arredondado para cima, sigma aplicada conferida) ou
   estacas+bloco quando sigma abaixo do limite declarado; quantitativo
   concreto/aço/forma reconciliado, recalque por premissa declarada.
4. **Circuito RT** — concordar/recusar com trilha SHA-256 do cálculo;
   pacote de projetos (prancha SVG + quantitativo + intake) só é
   gerado após concordância registrada e com o cálculo idêntico ao
   concordado; assinatura e ART/RRT vazias para o RT assinar, nunca
   preenchidas pelo software. Sem laudo: recusa nomeada mantida.

## Prova (laudo fictício declarado, premissas de ensaio não normativas)
2 furos SP1/SP2 até 8 m, nível de água 3,5 m, apoio 2 m: Nspt mínimo
5, sigma admissível premissa 100 kPa. 15 pilares kitnets (pilar máx
283,5 kN): 15 sapatas, concreto 17,3862 m³, aço 1.390,896 kg, forma
45,936 m², recalque premissa 10,0 mm, carga majorada 3.336,9 kN.
**16/16 testes OK** (quarentena, recusas, estaca sigma baixo, pacote
sem concordância/recusa/cálculo alterado, assinatura vazia).

## Limites nomeados
Coeficientes são premissa declarada do RT — método normativo de
capacidade (ex.: correlações publicadas) entra como premissa com
fonte/data, não transcrita aqui; laudo real e ART/RRT são atos do RT;
tela→API do campo ao descongelar a interface; merge/CI/PR#2 do dono;
gateway/produção/cliente. Nada publicado/contatado/gasto, Asaas por
último, zero cliente, RT 0/21 selo vazio.
