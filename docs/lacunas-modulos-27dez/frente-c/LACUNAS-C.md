# Aurion BIM — Lacunas Frente C (Apolo · Topos · Stadium) — 27/12/2026

Kernel Python stdlib atrás da tela congelada (nenhuma UI tocada):
`aurion_lacunas_c.py` · testes `test_aurion_lacunas_c.py` (12 testes, OK) ·
evidência `evidencia-testes.txt`. Contexto: kitnets 12×25, 8 un., Lavras/MG,
anteprojeto, RT 0/21 — **selo ferramenta/RT vazio** em toda saída; veredito é do
profissional habilitado. Recusas explícitas sem clamp; ids estáveis
(`APOLO-…`, `TOPOS-…`, `STADIUM-…`, sha256 de JSON canônico, determinístico).

## Tabela lacuna → estado

| Módulo | Lacuna da tela | Estado | O que o kernel faz | Destrave / pendente |
|---|---|---|---|---|
| Apolo | "dimensionamento AC/DC, strings × inversor, diagramas e quantitativos; elétrica FV = ausência (liga no Jupiter)" | **Fechada (kernel)** | Janela de string de 4 limites com correção por temperatura (Voc frio ≤ Vdc máx; Vmp frio ≤ MPPT máx; Vmp quente ≥ MPPT mín; Voc quente ≥ partida); strings série/paralelo por MPPT com checagem Isc/Imp; cabos DC/AC por queda + ampacidade de referência declarada; proteções (fusível gPV se ≥3 strings em paralelo, DPS DC/AC, disjuntor AC); diagrama unifilar em dados + SVG; quantitativos; ligação Jupiter (cobertura vs demanda 46,1 kW) | Premissas reais de módulo/inversor (datasheet) e trajeto de cabos do projeto; RT assina |
| Apolo | Normas FV por número | **Fechada (citação)** | Saída cita ABNT NBR 16690, 5410, 16149, 16150 só por número, sem reproduzir texto normativo | Conferência normativa fina é do RT |
| Apolo | Irradiação local: ausência declarada; geração não dimensionada (R60) | **Fechada como circuito; dado pendente** | Geração só calcula com `irradiacao{valor,fonte,data}` ou `hipotese_geracao{nome,valor}` (rotulada HIPÓTESE NOMEADA); sem isso `geracao=null` + ausência declarada. Fontes públicas localizadas abaixo, **não** embutidas como verdade do lote | Extrair SunData/CRESESB ou Atlas LABREN/INPE nas coordenadas do lote e registrar fonte+data; aí a geração destrava |
| Topos | "Topos é diferencial se certidão/levantamento entrarem como dado com fonte" | **Fechada (kernel)** | Ingestão de certidão com fonte+data+conteúdo obrigatórios e hash sha256 calculado/conferido; TO/CA/vagas/recuos calculados × exigido da certidão; divergência certidão×lote recusa | Certidão real do lote (zoneamento/uso do solo) |
| Topos | LC 156/2008 Anexo III (LC 377/2018): certidão ausente; lote 12×25 hipotético sem levantamento | **Bloqueio implementado** | Sem certidão: índices calculados, `status=BLOQUEADO_SEM_CERTIDAO`, `veredito=null`. Perfil jurisdicional Lavras plugável; recusa multifamiliar em 10×20 citando a lei (200 m²/10 m só unifamiliar/popular; multifamiliar/misto/econômico 300 m²/12 m; hotelaria 1.000 m²/20 m); kitnets 12×25 = 300 m² passa | Levantamento topográfico real (grade de pontos) + certidão |
| Topos | Declividade / curvas de nível | **Fechada (kernel)** | Plano de mínimos quadrados sobre grade de pontos declarada (declividade %, graus, direção, resíduo máx.); curvas de nível por marching squares em grade regular (irregular recusa) | Pontos do levantamento real |
| Stadium | "AltoQi não cobre esporte; módulo de nicho, manter leve" + dimensões oficiais ausência declarada | **Fechada leve, com fonte** | Catálogo enxuto (futsal, handebol, basquete, vôlei, tênis duplas, vôlei de praia) com dimensão oficial + fonte pública citada por modalidade; quadra/recuo/área total, alambrado (perímetro/tela/postes por premissa), marcação (perímetro + internas como premissa declarada), drenagem racional Q=C·i·A por premissa, acessibilidade (rota/vagas PCD por premissa, NBR 9050 por número). Modalidade sem fonte = recusa, ausência mantida. Fora de escopo declarado: arquibancada, iluminação dimensionada, vestiários, famílias fora R58/R60 | Novas modalidades só com regra da federação citada; IDF local p/ drenagem final; RT |

## Fontes públicas (consulta 27/12/2026; nada protegido copiado)

**Apolo — método de strings/inversor** (fórmulas públicas de janela de 4 limites,
correção `V(T)=V_STC·[1+coef/100·(T−25)]`, fusível com ≥3 strings em paralelo):
- https://cursofotovoltaico.concursov8.com.br/artigos/dimensionamento-string-fotovoltaica
- https://pvx.ai/pt/blog/string-sizing-cable-sizing-solar/
- https://kvacalc.com/pt/tools/solar-string-voc-mppt-calculator
- Normas citadas só por número: ABNT NBR 16690 (instalações FV), NBR 5410,
  NBR 16149/16150 (inversor).

**Apolo — irradiação Lavras/MG** (localizada, não embutida como dado do lote):
- Microrregião de Lavras ≈ **5,0 kWh/m²/dia** (média anual, tabela por microrregiões
  de MG) — monografia UFOP aprovada 03/08/2023:
  https://www.monografias.ufop.br/bitstream/35400000/6190/3/MONOGRAFIA_AnáliseTécnicaFinanceira.pdf
- PSH horizontal 5,0274 kWh/m²/dia e PVOUT 4,45 kWh/kWp/dia p/ Lavras (NASA POWER
  2015–2024 / Global Solar Atlas, via relatório público):
  https://www.opensolardesign.com/report-energy/br/15/lavras
- Vias oficiais p/ o destrave: SunData (CRESESB/Cepel) por coordenadas e Atlas
  Brasileiro de Energia Solar (LABREN/INPE, 2ª ed. 2017) — extração direta nas
  coordenadas do lote **não** feita nesta frente (ausência mantida até registrar
  fonte+data no kernel).

**Stadium — dimensões oficiais** (regra da federação citada; páginas públicas de
compilação conferidas na consulta):
- Futsal 25–42×16–25 m, internacional 38–42×20–25 m, referência 40×20, escape
  1,5 m — FIFA Futsal Laws 2025/26 Law 1; CBFS Livro Nacional de Regras:
  https://www.esportelandia.com.br/futsal/tamanho-da-quadra-de-futsal/ ·
  https://eab2a49e06.cbaul-cdnwnd.com/3e580d9de34ffb6298a45bb8d1a05d58/200000002-d39fcd4982/Livro_Nacional_de_Regras_Futsal_2015_.pdf
- Basquete 28×15 m (FIBA Art. 2.1), vôlei 18×9 m zona livre ≥3 m (FIVB Rule 1.1),
  tênis duplas 23,77×10,97 m recuos 6,40/3,66 m (ITF Rule 1), handebol 40×20 m
  (IHF), vôlei de praia 16×8 m (FIVB):
  https://cadtorial.com/pt/area-de-lazer/quadras/ ·
  https://www.socialsporthub.com/journal/which-sports-fix-the-size-of-their-field ·
  https://lp.chartei.com/medidas-quadras-esportivas

**Topos — lei**: LC 156/2008 Anexo III (LC 377/2018), regra conforme telas/tarefa
(200 m²/10 m só unifamiliar/popular; 300 m²/12 m multifamiliar/misto/econômico;
1.000 m²/20 m hotelaria). Texto da lei não reproduzido; certidão real segue ausente.

## Premissas declaradas no kernel (não são norma nem dado de fonte)
Ampacidade de referência simplificada e ρ do cobre 0,0178 Ω·mm²/m; fp AC ≈ 1;
fusível de string ≥1,5×Isc; disjuntor AC ≥1,25×I_AC; linhas internas de marcação
por modalidade; escape do handebol 1 m. Tudo rotulado na saída p/ o RT confirmar.

## Rota de execução
Pesquisa web pública (fontes acima) → kernel stdlib local → unittest local
(12 testes: janela de string conferível à mão, TO/CA, recusa 10×20 multifamiliar,
área de quadra, recusas sem clamp, determinismo). Sem publicação, contato, gasto,
merge ou push — pai integra. Só esta pasta foi escrita.
