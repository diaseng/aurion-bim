# Aurion — pesquisa clean-room exterior + orçamento (28/12/2026)

**Escopo:** Flora, Naiade, Apolo, Topos, Stadium, Saturno em detalhe e os demais
dos 17 módulos em mapa. Concorrentes funcionais: Edificius (ACCA), Civil 3D,
Vectorworks Landmark, Pool Studio/Vip3D, PVsyst / SolarEdge Designer genérico
(designer FV genérico, sem amarra de fabricante) e orçamentação SINAPI.

**Método clean-room:** só comportamento funcional público (páginas oficiais/
ajuda pública listadas em Fontes), norma/premissa brasileira e a matriz da casa.
Nenhum código, texto, ícone, biblioteca, layout ou dado proprietário copiado.
Nomes de concorrentes são referência de função, não de implementação.
Software é ferramenta; veredito/certificação é do profissional habilitado (RT).

**Base da casa lida:**
- `projeto-completo-rufos-calhas-28dez/MATRIZ-COMANDOS.md` — 210 comandos,
  197 ligáveis naquela rodada, 13 sem kernel nomeado; SINAPI MG 2026-11,
  seleção 54/147, confirmado RT 0/147, selo RT 0/21, prefeitura NÃO APROVADO.
- `projeto-completo-rufos-calhas-28dez/RELATORIO.md` — depois: 213/213
  executando (parede curva, render via pacote Colab, importar IFC subset,
  central local de ensaio, rufos/calhas `cob.rufos-calhas*`,
  `ger.projeto-completo`); comercial ~99,24%, falta ~0,76% (deploy staging,
  demo, merges/CI, editor visual de família, colaboração produção, RT,
  SINAPI confirmado, selo, TLS/domínio, cliente).

**Legenda de estado:** `Existente` = comando ligável/executando na matriz/
relatório. `Parcial` = existe ensaio/kernel, falta profundidade, dado real,
validação RT ou produção. `Lacuna` = função concorrente sem comando nomeado.
Prioridade: **P0** bloqueia projeto completo vendável/seguro; **P1** fecha
paridade funcional do módulo; **P2** diferenciação/escala.

---

## 1. Mapa dos 17 módulos × concorrente funcional

| Módulo Aurion | Função | Concorrente funcional de referência | Estado geral |
|---|---|---|---|
| Vesta | Arquitetura/paginação/telhado | Edificius arquitetura | Existente (paginação F1–F5, rufos/calhas) |
| Flora | Paisagismo/vegetação/hardscape | Edificius-LAND, Landmark, Realtime/Rhino+Lands | Existente, catálogo botânico é lacuna |
| Vulcano | Estrutural/steel-wood | Edificius estruturas, fila steel/wood | Existente (2ª ordem, NL física) |
| Jupiter | Elétrica/FV | SolarEdge Designer/PVsyst (FV), MEP | Parcial — FV genérico é lacuna maior |
| Netuno | Hidrossanitário/pluvial/irrigação | Civil 3D pipe, Edificius MEP | Existente (pluvial NBR 10844 no relatório) |
| Minerva | IA/corpus/visibilidade | Assistentes BIM | Parcial (corpus conferido, sem kernel em pacotes) |
| Apolo | Sol/luz/ventilação/render | PVsyst sombreamento, Landmark solar | Parcial — simulação horária é lacuna |
| Naiade | Piscina/água/espelho | Pool Studio/Vip3D, Edificius água | Existente ensaio, hidráulica completa lacuna |
| Topos | Terreno/vias/as-is/leis | Civil 3D, Edificius terreno, Landmark site | Existente, TIN/corredor é lacuna |
| Stadium | Esporte/exteriores | Edificius exterior, Landmark hardscape | Existente ensaio, normas esportivas lacuna |
| Saturno | Orçamento/planejamento SINAPI | PriMus/Edificius BoQ, SINAPI Caixa | Existente pipeline, confirmado RT 0/147 |
| Hermes | Conta/intake/crítica/demo | CDE/comercial | Parcial (pacotes sem kernel) |
| Normas | Pranchas/selo/DXF/documentação | Edificius documentação | Parcial (selo NÃO APROVADO, RT 0/21) |
| Biblioteca | Famílias/objetos externos | Bibliotecas BIM online | Parcial (editor visual falta) |
| Lares | Interiores/mobiliário planejado | Promob/Hellomob | Existente ensaio |
| Muros | Muros/vagas/vias/Landmark | Landmark, Civil 3D parcelas | Existente ensaio |
| Mercurio | Compatibilização/clash/CDE/BCF | Coordenação BIM | Existente (clash 3D, BCF), produção lacuna |

---

## 2. Flora — paisagismo (Edificius-LAND × Landmark)

Existente na matriz: `edificius-e2-flora`, `e6-hardscape`,
`flora-canteiros-area`, `flora-exterior`, `realtime-flora-topos`,
`rhino-lands-topos-flora`, `deckbuild-realtime-chief` (deck/exterior),
`landmark-paisagem` (em Muros). Alerta folhas/entupimento em calha (relatório).

| Ferramenta funcional | Estado | Norma/premissa | Prioridade |
|---|---|---|---|
| Canteiro/área com espécies em massa e contagem | Existente | Espaçamento por porte adulto declarado | — |
| Hardscape: piso externo, caminho, pátio com camadas e borda | Existente/Parcial | NBR 9050 rota acessível; declividade drenagem | P1 detalhe de camadas/juntas |
| Árvore/arbusto paramétrico com porte, copa, raiz | Parcial | Distância a rede, calçada, fundação; espécie nativa MG | **P0 catálogo botânico próprio** (nome, porte, água, poda, tóxico p/ pet/criança) — concorrente vive de biblioteca; Aurion não pode copiar biblioteca |
| Plantio em massa ao longo de caminho/área (scatter com regra) | Parcial | Densidade/m², muda inicial × adulto | P1 |
| Preservação de árvore existente, inventário, proteção de raiz | Lacuna | Lei municipal Lavras/arborização; APP se houver | P1 |
| Crescimento no tempo (ano 1/5/10) e sombra resultante | Lacuna | Premissa de crescimento declarada, não promessa | P2 (liga Apolo/FV) |
| Tabela de plantio (espécie, qtd, porte, cova, tutor) | Parcial | Quantitativo → Saturno SINAPI/cotação | **P0** fechar tabela exportável |
| Grama/forração por área, preparo de solo, adubação | Parcial | m², espessura terra vegetal premissa | P1 |
| Jardim de chuva / canteiro infiltrante | Lacuna | Drenagem urbana, não ligar em esgoto | P1 (liga Netuno/Topos) |
| Telhado verde / parede verde | Lacuna | Carga saturada → Vulcano; impermeabilização | P2 |
| Irrigação por hidrozonas (necessidade hídrica por grupo) | Parcial via Netuno E7 | Vazão/pressão, ver Netuno | **P0** unir Flora↔Netuno |
| Manutenção: poda, rega, reposição, calendário | Lacuna | Premissa operacional do cliente | P2 diferenciador |
| Conflito raiz×tubulação, copa×FV/fio, folha×calha/piscina | Parcial (calha) | Clash Mercurio | P1 estender |

**Leitura:** paridade de desenho existe; o fosso do Landmark/Edificius é
dado botânico + tabela + hidrozonas. Sem catálogo próprio conferido, Flora
vende desenho, não especificação.

## 3. Naiade — piscina e água (Pool Studio/Vip3D × Edificius água)

Existente: `edificius-e5-naiade`, `poolstudio-naiade`, `civil3d-topos-vias`
(também Naiade), `sketchup-vizterra-arcadium`, deck/borda/cascata.
Concorrente é forte em venda visual, GIS/parcela, plano de construção e
quantidade do mesmo arquivo; fraco declarado em hidráulica de engenharia.

| Ferramenta funcional | Estado | Norma/premissa | Prioridade |
|---|---|---|---|
| Tanque forma livre/retangular, profundidade, praia, escada, spa | Existente ensaio | NBR 10339:2018 projeto/execução/segurança | P1 profundidade variável real |
| Borda, deck, cascata, espelho d'água, lago | Existente/Parcial | Impermeabilização, extravasor | P1 |
| Volume, área, perímetro, evaporação premissa | Parcial | Fórmula declarada | P1 |
| Recirculação: bomba, filtro, vazão, tempo de recirculação | Lacuna nomeada | NBR 10339; curva bomba fabricante (dado do usuário) | **P0** |
| Ralo de fundo antiturbilhão, sucção, retorno, aspiração | Lacuna | NBR 10339 segurança sucção | **P0 segurança** |
| Casa de máquinas, tubulação, perda de carga | Lacuna | Hazen-Williams/Darcy premissa declarada | P1 |
| Tratamento: cloro/sal/UV/ozônio, dosagem premissa | Lacuna | Não prescrever químico sem RT/operador | P2 com aviso |
| Aquecimento solar/elétrico/bomba de calor, capa térmica | Lacuna | Balanço térmico premissa; liga Jupiter/Apolo | P1 |
| Acessibilidade: rampa/transferência, faixa pavimentada | Lacuna | NBR 9050; NBR 10339 faixa 1,80 m coletiva / 1,20 m hospedaria-residencial coletiva (conferir texto vigente) | **P0** |
| Cerca/barreira, portão, alarme, profundidade sinalizada | Lacuna | NBR 10339 segurança; lei municipal | **P0** |
| Estrutura do tanque, empuxo, solo, lençol | Parcial via Vulcano | RT estrutural; sondagem | P1 circuito RT |
| Plano de construção cotado, cortes, triangulação/locação | Parcial | Normas prancha; selo RT vazio | P1 |
| Quantitativo: escavação, concreto/fibra/vinil, revestimento, deck | Parcial via Saturno E8 | SINAPI por UF; item sem composição = cotação | **P0** fechar |
| Lago ornamental: liner, bomba, filtro biológico, peixe/planta | Lacuna (pacote lagos sem kernel) | Não prometer equilíbrio biológico | P2 |
| Destino pluvial separado, extravasor visível | Existente (relatório) | Não interligar esgoto sanitário | — |

**Leitura:** Aurion pode ganhar do Pool Studio onde ele é fraco — hidráulica
+ norma BR + SINAPI — se fechar P0. Sem isso, é só visual contra visual.

## 4. Apolo — sol, luz, ventilação, FV (PVsyst × designer genérico)

Existente: `aberturas-luz-ventilacao-lavras`, `apolo-norte-verdadeiro`,
`divulgacao-predio-clube` render, rodada 76 HDRI+PBR próprios. Render
fotorrealista é pacote Colab (relatório), não fingido na tela.

| Ferramenta funcional | Estado | Norma/premissa | Prioridade |
|---|---|---|---|
| Norte verdadeiro × norte do projeto, seletor | Existente | Declinação/local declarado | — |
| Carta solar, sombra por hora/data, máscara de obstrução | Parcial | Latitude Lavras/projeto; geometria solar | **P0** sombra 3D do próprio modelo + entorno |
| Iluminação natural por ambiente, abertura/área piso | Existente ensaio | Código municipal Lavras; NBR 15575 desempenho (conferir) | P1 |
| Ventilação cruzada, abertura efetiva, vento dominante | Parcial | Rosa dos ventos fonte declarada | P1 |
| FV: layout de módulos no telhado, afastamentos, acesso manutenção | Lacuna nomeada | NBR 16690 instalações FV; telhado/rufo clash já alertado | **P0** |
| FV: string, tensão Voc frio/Vmp quente, corrente, MPPT | Lacuna | Datasheet módulo/inversor inserido pelo usuário; sem amarra fabricante | **P0** |
| FV: sombreamento elétrico, mismatch, otimizador genérico | Lacuna | Premissa declarada; não copiar modelo proprietário | P1 |
| FV: produção horária/anual, perdas itemizadas | Lacuna | Irradiação fonte pública declarada (ex. atlas/INPE, PVGIS) com data; PR declarado | **P0** |
| FV: cabo CC/CA, queda tensão, proteção, DPS, aterramento | Parcial via Jupiter | NBR 16690, NBR 5410, NBR 5419 | P1 |
| FV: estrutura, carga vento, fixação em telha/laje | Parcial via Vulcano | NBR 6123 vento; RT | P1 |
| FV: financeiro payback/LCOE, tarifa, fio B | Lacuna | Lei 14.300/2022 e regra ANEEL vigente na data; premissa tarifária do usuário | P1, nunca promessa |
| Conforto térmico: ganho solar fachada, brise, beiral | Parcial | NBR 15220 zoneamento bioclimático | P1 |
| Render/HDRI/PBR apresentação | Existente Colab | Rotular conceito × projeto | P2 |

**Leitura:** PVsyst ganha em simulação horária/perdas; designer de fabricante
ganha em layout+string automático amarrado ao hardware dele. Aurion genérico
deve fazer layout+string+perdas com datasheet do usuário e fonte de
irradiação declarada — sem fingir precisão bancária.

## 5. Topos — terreno, vias, as-is (Civil 3D × Edificius × Landmark)

Existente: `edificius-e1-topos`, `e4-vias`, `dap-lavras-checklist-memorial`,
`leis-municipais`, `oa-topos` as-is, `civil3d-topos-vias`, `landmark-paisagem`,
`vagas-vias-lavras` (Muros), terreno/movimentação no modelo.

| Ferramenta funcional | Estado | Norma/premissa | Prioridade |
|---|---|---|---|
| Levantamento: pontos, curvas de nível, TIN | Parcial | Origem do dado (topógrafo/RT); fotogrametria celular ≠ levantamento | **P0** importação pontos/DXF com origem e precisão declaradas |
| Superfície existente × proposta, corte/aterro, balanço | Existente/Parcial | Empolamento/compactação premissa | P1 mapa corte/aterro |
| Plataforma/platô, talude, muro de arrimo, contenção | Parcial | Estabilidade é RT; drenagem do muro | **P0** alerta + circuito RT |
| Via interna, rampa, garagem, rebaixamento, vagas cotadas | Existente Lavras | Lei municipal; NBR 9050; raio de giro premissa | P1 gabarito veículo |
| Alinhamento/perfil/seção de via, corredor | Lacuna | Civil 3D é infraestrutura pesada; Aurion é lote/condomínio | P2 não perseguir rodovia |
| Parcelamento/loteamento, quadra, lote, recuos | Parcial leis | LC Lavras zoneamento; lote-base 10×20 regra da casa | P1 |
| Drenagem superficial, bacia, sarjeta, boca de lobo, detenção | Parcial via Netuno | Chuva de projeto fonte declarada; não ligar esgoto | **P0** |
| Georreferência, norte, coordenadas, GIS/OSM | Parcial | OSM/ODbL; Google só referência | P1 |
| As-is: nuvem de pontos/fotogrametria, desvio modelo×real | Parcial OA | Precisão declarada por sensor | P1 |
| Checklist DAP Lavras + memorial | Existente | Conferir lei vigente na data do protocolo | P1 versionar lei |
| Quantitativo terraplenagem → Saturno | Existente E8 | SINAPI UF; transporte/distância premissa | P1 |

**Leitura:** não competir com Civil 3D em rodovia/corredor. Ganhar em lote
brasileiro: lei municipal + platô + drenagem + corte/aterro + SINAPI no
mesmo fluxo. TIN honesto com origem do dado é o P0.

## 6. Stadium — esporte e exteriores

Existente: `edificius-e3-stadium` apenas como comando nomeado; exterior
compartilha Flora/hardscape/deck.

| Ferramenta funcional | Estado | Norma/premissa | Prioridade |
|---|---|---|---|
| Quadra poliesportiva: dimensões, linhas, recuos | Parcial ensaio | Regra da modalidade/federação declarada; não inventar dimensão oficial | **P0** biblioteca de modalidades com fonte/data |
| Campo society/futsal/vôlei/basquete/tênis/beach tennis | Lacuna | Fonte por modalidade | P1 |
| Piso esportivo: camadas, amortecimento, drenagem, junta | Lacuna | Fabricante/RT; declividade | P1 |
| Alambrado, tela, portão, proteção | Lacuna | Altura por modalidade/risco | P1 |
| Iluminação esportiva: lux, uniformidade, ofuscamento | Lacuna | NBR ISO/CIE aplicável conferir; premissa luminotécnica | P1 liga Jupiter |
| Arquibancada, banco, vestiário, acessibilidade | Lacuna | NBR 9050; bombeiros lotação | **P0** se houver público |
| Playground, academia ao ar livre, pista/caminhada | Lacuna | NBR 16071 playground conferir vigente | P2 |
| Quantitativo piso/linha/alambrado/iluminação | Parcial Saturno | SINAPI/cotação | P1 |
| Manutenção e troca de piso/linha | Lacuna | Premissa operacional | P2 |

**Leitura:** módulo mais fino dos seis. Sem fonte por modalidade e sem
acessibilidade/bombeiros, Stadium é desenho de quadra, não projeto.

## 7. Saturno — orçamento e planejamento SINAPI

Existente forte em pipeline: `oa-saturno`, `edificius-e8-orcamento`,
`sinapi-api-autoextracao`, `sinapi-diff-virada`, `sinapi-elementos`,
`sinapi-extras-caixa`, `sinapi-rt-decisao` (27 UFs), `sinapi-selecao-autonomia`,
`sinapi-xls-auditoria`, `sprint100` pipeline, `perfil-premissas-usuario`,
`oa-vesta-planejamento`, paginação F4 → candidato SINAPI MG.
Estado honesto: base completa ingerida não é lacuna; seleção 54/147,
confirmado RT 0/147, BDI ausente no parcial citado, preço ausente até
composição confirmada (rufos/calhas).

| Ferramenta funcional | Estado | Norma/premissa | Prioridade |
|---|---|---|---|
| Quantitativo do modelo por elemento/serviço | Existente | Unidade e critério de medição declarados | P1 critério por serviço |
| SINAPI por UF, mês, regime desoneração, sem média entre estados | Existente regra | Caixa/IBGE; um regime por planilha | — manter pétreo |
| Composição analítica: coeficiente × insumo, caderno técnico | Parcial | Conferir descrição inteira; _PS/_PE pendência Caixa | **P0** exibir analítico ao RT |
| Mapeamento elemento↔composição com decisão RT | Existente ficha, 0/147 confirmado | RT confirma; seleção automática é candidato | **P0** fechar auditoria RT |
| BDI, encargos, impostos, lucro separados do custo | Parcial/ausente em parcial | Decreto 7.983/2013 e Lei 14.133/2021 p/ público; privado é premissa da empresa | **P0** nunca embutir sem declarar |
| Curva ABC, itens pesados com cotação local | Lacuna nomeada | Cotação com data/fornecedor do usuário | P1 |
| Composição própria quando SINAPI não cobre (piscina, FV, paisagismo) | Parcial | Coeficiente premissa declarada, não fingir SINAPI | **P0** |
| Perda, transpasse, corte (ex. chapa rufos 10%, peça 2 m) | Existente exemplo | Premissa por material | P1 generalizar |
| Cronograma físico-financeiro, histograma, caminho crítico | Parcial planejamento | Prazo premissa; não prometer obra | P1 |
| Medição, aditivo, reajuste por índice | Lacuna | Contrato do usuário; INCC/SINAPI índice declarado | P2 |
| Diff mensal SINAPI e prévia de virada | Existente | Avisar só se sair/mudar | — |
| Exportação XLS/PDF auditável com fonte/data/UF/regime | Existente XLS auditoria | Rastreabilidade | P1 selo de versão |
| Orçamento exterior: terra, planta, piscina, quadra, FV | Parcial E8 | Item sem composição = composição própria/cotação rotulada | **P0** |

**Leitura:** concorrente BoQ atualiza custo ao mudar entidade; Aurion já tem
pipeline e regra por UF. O fosso é confiança: 0/147 confirmado e BDI.
Fechar RT + analítico + BDI declarado vale mais que nova tela.

## 8. Demais módulos — lacunas que afetam exterior/orçamento

| Módulo | Existente relevante | Lacuna prioritária | Norma/premissa | Pri |
|---|---|---|---|---|
| Vesta | Paginação, telhado, rufos/calhas sistema inteiro | Editor visual de família; parede curva profunda | NBR 10844 calha; código Lavras | P1 |
| Vulcano | Estrutural, steel/wood, peso água calha | Muro arrimo/tanque/piscina circuito RT; fundação com sondagem | NBR 6118/6122/6123 conferir | P0 RT |
| Jupiter | Elétrica OA, unifilar/quadro/DR/SPDA premissa | FV string/proteção; iluminação exterior/quadra; irrigação comando | NBR 5410/16690/5419 | P0 FV |
| Netuno | Hidro OA, pluvial Manning, irrigação E7 | Drenagem lote, detenção, reuso chuva, piscina hidráulica | NBR 10844/5626/8160 conferir | P0 |
| Minerva | Corpus, visibilidade disciplina | Assistente com fonte citada, nunca inventar norma/preço | Corpus conferido | P1 |
| Hermes | Conta/intake/crítica | Demo/cliente real, consentimento, CRM simples | LGPD | P1 |
| Normas | DXF, pranchas Lavras, documentação E9/OA | Selo oficial, RT 0/21, aprovação prefeitura | NBR 6492/ABNT pranchas | **P0** |
| Biblioteca | Objetos externos E10, famílias paramétricas | Editor visual, catálogo botânico/FV/piscina próprio, licença de asset | CC0/MIT registrado | **P0** |
| Lares | Promob/Hellomob ensaio | Corte/plano de corte real, ferragem | Premissa fabricante | P2 |
| Muros | Landmark, vagas/vias Lavras | Muro arrimo × divisa, portão, cerca piscina | Lei municipal, NBR 10339 | P1 |
| Mercurio | Clash 3D, BCF, CDE OA | Central produção multiusuário, IFC terceiro validado | IFC/BCF aberto | P1 produção |

## 9. Ordem recomendada (sprint exterior+orçamento)

1. **P0 confiança:** Saturno analítico+BDI declarado+auditoria RT dos
   54 selecionados; Normas selo/RT; Biblioteca licença/catálogo próprio.
2. **P0 segurança:** Naiade recirculação/sucção/barreira/acessibilidade;
   Topos contenção/drenagem; Stadium público/acessibilidade.
3. **P0 venda completa:** Apolo/Jupiter FV genérico layout+string+produção
   com fonte; Flora tabela plantio+hidrozonas; quantitativo exterior fechado.
4. **P1 paridade:** TIN com origem, sombra 3D, modalidades Stadium com
   fonte, curva ABC/cotação, cronograma.
5. **P2 diferenciação:** crescimento vegetal no tempo, manutenção
   programada, lago biológico, medição/aditivo.

## Fontes públicas consultadas (função, sem cópia)

- Edificius terreno/paisagem: https://www.accasoftware.com/en/3d-terrain-modeling-software ; https://www.accasoftware.com/en/landscape-design-software
- Civil 3D recursos: https://www.autodesk.com/ae/products/civil-3d/features
- Vectorworks Landmark: https://www.vectorworks.net/en-US/design-suite/capabilities
- Pool Studio/Vip3D: https://www.structurestudios.com/blog/pool-design-software-vs-autocad ; https://www.getapp.com/construction-software/a/pool-studio/
- PVsyst: https://www.pvsyst.com/en/products/pvsyst/
- SolarEdge Designer (referência de designer amarrado a fabricante): https://list.solar/apps/tools/solaredge-designer/
- SINAPI metodologia (secundário, conferir Caixa/IBGE na implementação): https://calcgenio.com.br/blog/tabela-sinapi-2026
- Piscina NBR 10339/9050 (secundário, conferir ABNT vigente): https://anapp.org.br/blog/escadas-para-piscinas-seguranca-acessibilidade-e-conformidade-com-as-normas-da-abnt

*Normas citadas são premissa de projeto a conferir na edição vigente pelo RT;
este relatório não certifica conformidade.*
