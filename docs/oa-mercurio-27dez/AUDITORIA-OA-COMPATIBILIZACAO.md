# Auditoria — OA de compatibilização / coordenação 3D (Construa Brasil / GT TIC ANTAC)

**Data da auditoria:** 27/12/2026 · **Candidato único:** Objeto de Aprendizagem (OA) nº 5 — Compatibilização de projetos
**Método:** engenharia reversa limpa de fluxo, só a partir de fontes públicas. Nenhuma tela, texto, dataset, vídeo ou arquivo protegido do Solibri, do Navisworks ou do OA foi baixado, copiado ou reproduzido. Nomes de produtos aparecem apenas como referência factual de plataforma. Nada foi publicado nem houve gasto.
**Regra da casa aplicada:** software é ferramenta; veredito, furo em elemento estrutural e aceite de interferência são do profissional habilitado (RT), nunca do Aurion.

> **Limite honesto desta auditoria:** as fontes públicas descrevem o OA de forma agregada (escopo, plataformas, estrutura de módulos, dataset do piloto). Os títulos internos dos módulos M2–M4 do OA nº 5, as premissas numéricas e os datasets em si **não estão expostos** no material público consultado — estão no Portal BIM Acadêmico / vídeos. Onde isso ocorre, está marcado como *lacuna documental*, e o fluxo foi reconstruído a partir da prática pública de coordenação 3D (matriz, tolerâncias, agrupamento, BCF), não do conteúdo do OA. As "lacunas Aurion Mercurio/MEP" são hipóteses de cobertura a confirmar no repositório antes de virar backlog — esta auditoria não leu o código do Aurion.

---

## 1. Escopo do OA de compatibilização

### 1.1 Onde ele se encaixa

O Projeto Construa Brasil (MDIC + Recepeti) desenvolveu dois instrumentos de formação em BIM: o Plano de Implementação BIM Curricular (PIBc) e os Objetos de Aprendizagem, para cursos técnicos e superiores, reutilizáveis em uma unidade formativa específica ou organizados em módulos educacionais [1][2]. Em maio/2024 o MDIC registrou 27 instituições aderentes às Células BIM e encontros sobre os usos — incluindo "compatibilização 3D" — com as demais instituições orientadas pela ANTAC, que adotou os protocolos do Construa Brasil [3].

São **10 escopos / usos do BIM**, cada um com competência associada e **duas plataformas alternativas (A e B)** — a lógica é ensinar o *uso*, não a ferramenta: o mesmo uso é executado nas duas plataformas e os aprendizados são comparados, porque "a tecnologia adotada altera o mapa de processo" [1][2].

| Nº | Escopo | Uso do BIM | Competência | Plataforma A | Plataforma B |
|---|---|---|---|---|---|
| 1 | Modelagem arquitetônica | autoria de projeto | modelagem | Graphisoft Archicad | Autodesk Revit |
| 2 | Modelagem estrutural | autoria de projeto | modelagem | AltoQi Eberick e Builder | Autodesk Revit & Robot |
| 3 | Modelagem hidrossanitária | autoria de projeto | modelagem | AltoQi Builder | Autodesk Revit |
| 4 | Modelagem elétrica | autoria de projeto | modelagem | AltoQi Builder | Autodesk Revit |
| **5** | **Compatibilização de projetos** | **detecção de interferências ou coordenação 3D** | **simulação** | **Nemetschek Solibri** | **Autodesk Navisworks** |
| 6 | Documentação | documentação | representação | Graphisoft Archicad | Autodesk Revit |
| 7 | Planejamento da obra | planejamento da construção | simulação | AltoQi Visus Planning | Autodesk Navisworks |
| 8 | Orçamentação | estimativa de custos | quantificação e simulação | AltoQi Visus Cost | Orçafascio |
| 9 | Colaboração em CDE | colaboração / gerenciamento de fluxo | gerenciamento | AltoQi Visus Collab | Trimble Connect |
| 10 | As-is de infraestrutura urbana | modelagem do terreno, parcelamento e vias | modelagem | Cloud Compare / Autodesk Recap | Autodesk Civil 3D |

Fonte: tabela de escopos do pôster dos OA [1] (transcrição factual de escopo/plataforma; nenhuma arte ou texto do pôster reproduzido).

**Leitura para o Aurion:** o OA nº 5 é o único cujo objeto não é *autoria* — é *verificação sobre modelos de terceiros/disciplinas*. Isso define o Mercurio: ele não modela; ele federa, testa, agrupa, comunica e acompanha até o fechamento. Se o Mercurio for desenhado como "mais um módulo de modelagem MEP", ele erra o uso do BIM que o OA ensina.

### 1.2 Objetivo educacional

- Competência-alvo: **simulação** (não modelagem), em nível operacional, domínio cognitivo da *aplicação* — instrumental [2].
- Aprendizado declarado do conjunto de OA: agentes precisam incorporar lógica de **projetação aberta**, buscando **mitigar interferências entre disciplinas**; profissionais precisam de formação que abranja a gama de usos, e processos de modelagem demandam diversidade em colaboração e tecnologia [1].
- Dinâmica de apropriação prevista no Guia PIBc: apresentação do OA → experimentação na plataforma A → discussão → experimentação na plataforma B → discussão → brainstorming de uso na disciplina; ao final, competências BIM entre básica e intermediária [2].

Tradução operacional do objetivo (o que um aluno — e, por analogia, o Mercurio — deve saber fazer ao fim): receber modelos de disciplinas distintas, federar com origem comum, definir o que testar contra o quê e com que tolerância, rodar a detecção, separar interferência real de ruído, agrupar por causa, comunicar ao responsável com vista e localização, e verificar o fechamento numa nova rodada. É esse ciclo, e não um botão de "clash", que o mapa da seção 3 cobra do Aurion.

### 1.3 Módulos

Estrutura pública comum a todos os OA [1][2]:

- **Mapa de processo** por plataforma (A e B têm mapas diferentes para o mesmo uso);
- **M1 — interface da plataforma e visão geral**; **M2, M3, M4 — módulos de processo** (nos exemplos publicados de outros OA há até M5/M6, ex.: modelagem arquitetônica e estrutural repetidas em duas plataformas [2]);
- Cada módulo traz: **vídeo, datasets e descrição** contendo objetivo educacional do módulo, conteúdos relacionados, **premissas de projeto**, datasets disponibilizados para uso e material extra de consulta [1].

*Lacuna documental:* os títulos e objetivos específicos de M2–M4 do OA nº 5 não constam do material público consultado. Não inventar: se o Aurion quiser paridade didática/comercial com o OA, o caminho é acessar o Portal BIM Acadêmico pela via oficial e registrar os títulos — sem baixar dataset protegido para dentro do produto.

### 1.4 Datasets e premissas

- O projeto-piloto do Construa Brasil é uma **residência multifamiliar de interesse social** perpassando os 10 usos; para cada uso foi desenvolvido o modelo associado — **um dataset em duas plataformas diferentes** [2]. Ou seja: o dataset de compatibilização é o conjunto de modelos das disciplinas desse piloto (arquitetura, estrutura, hidrossanitário, elétrico) federável para detecção.
- Premissas de projeto fazem parte da descrição de cada módulo [1], mas os valores (origem/ponto zero, unidades, nível de desenvolvimento, tolerâncias adotadas no exercício) não estão no material público consultado — *lacuna documental*.
- Consequência para o Aurion: **não reutilizar o dataset do piloto** (licença não verificada nesta auditoria). O equivalente próprio é um dataset sintético da casa — o golden case Lavras 10×20 com interferências plantadas e gabarito conhecido (seção 4). Isso dá teste de cobertura mensurável sem tocar material de terceiros.

---

## 2. Fluxo típico de clash detection (reconstruído de fontes públicas)

### 2.1 Tipos de interferência

| Tipo | Definição operacional | Exemplo MEP × estrutura/arquitetura |
|---|---|---|
| **Hard clash** | dois elementos ocupam o mesmo volume | tubo de esgoto atravessando viga sem furo previsto; eletrocalha cortando pilar |
| **Soft / clearance clash** | elemento invade a zona de folga exigida de outro, sem tocar | duto sem espaço para isolamento; quadro elétrico sem área livre de abertura/manutenção; registro atrás de prumada |
| **Duplicate** | mesmo elemento modelado duas vezes (ex.: laje da arquitetura × laje da estrutura) | duplicidade gera hard clash falso em massa se não for filtrada antes |
| **Workflow / 4D** | conflito no tempo, não no espaço | instalação em ambiente já fechado; área de estoque sobre atividade em curso |

Fontes: [4][5][6]. Hard é o mais fácil de achar e frequentemente o menos importante (muito erro de modelagem sem consequência); soft/clearance e 4D são os que custam na obra porque não aparecem no desenho [4].

### 2.2 O ciclo de coordenação (9 passos)

1. **Premissas antes do teste** — BEP/plano de execução: ponto zero/origem compartilhada, unidades, shafts, representação das instalações, quem é dono de cada disciplina, hierarquia de quem cede espaço [7][4]. Sem isso, o teste mede desalinhamento, não interferência.
2. **Federação** — modelos das disciplinas reunidos num modelo federado (IFC ou nativo), no estado compartilhado do CDE, com coordenadas e unidades comuns [4][5]. Conferir alinhamento antes de testar.
3. **Matriz de interferência** — tabela disciplinas/categorias × disciplinas/categorias dizendo **quais pares testar, com que tipo de teste e que tolerância**; é simétrica, preenche-se metade [4][6]. Tolerância é **por par**, nunca única: tolerância zero global gera milhares de resultados inúteis [4]. Faixas típicas de prática (não norma): hard 0–25 mm conforme o par; clearance 25–100 mm para isolamento/suportes e até ~600 mm para acesso/manutenção [6][8]. Valores finais são do projeto e ficam registrados.
4. **Execução dos testes** da matriz sobre o federado [4].
5. **Triagem** — remover falsos positivos (duplicidades, elementos embutidos esperados — ex.: eletroduto embutido na laje é esperado, atravessando viga não; passante vertical por laje é previsto, mas exige furo avisado ao calculista) e classificar: crítica impeditiva × funcional de cota × manutenção × tolerável [9][10].
6. **Agrupamento** — resultados agrupados por zona/pavimento, disciplina, sistema e causa: um duto cruzando uma fileira de vigas é **um** problema, não vinte [4][11]. Relatório bruto com centenas de clashes não se envia a projetista; entrega-se o impeditivo agrupado, com coordenada e vista [9].
7. **Atribuição e comunicação (BCF)** — cada grupo vira um tópico com responsável, prazo, prioridade e viewpoint [4]. BCF (BIM Collaboration Format, buildingSMART) é o formato aberto de troca de *issues* separado do modelo: tópico com título, descrição, status, prioridade, responsável, comentários, **viewpoint** (câmera, planos de corte, elementos selecionados/ocultos/coloridos identificados pelo **GlobalId IFC**) e snapshot; não carrega geometria [12][13]. Versões em uso: 2.1 (mais suportada) e 3.0 [13]. Armadilha conhecida: se o elemento é apagado e redesenhado, o GlobalId muda e o viewpoint perde o alvo — o fechamento precisa re-vincular [12].
8. **Relatório** — nome/data dos testes, versões dos modelos testados, matriz usada, resumo de grupos por status e por par de disciplinas; por grupo: imagem, pavimento/eixo, elementos, responsável, descrição e decisão; aprovados com o motivo do aceite [11]. Status usuais do ciclo: **New** (primeira detecção) → **Active** (persiste) → **Reviewed** (visto, aguardando decisão) → **Approved** (aceito como está, ex.: tubo por luva planejada) → **Resolved** (sumiu na rodada seguinte) [11]. *Reviewed não é fechamento; Approved exige autoridade e motivo registrados.*
9. **Correção na origem e reteste** — corrige-se no modelo de autoria da disciplina dona, exporta-se nova versão, refedera-se e roda-se de novo: o que sumiu vira Resolved, o que surgiu vira New, e verifica-se se a solução não criou clash novo nem comeu folga de acesso [11][14]. Coordenação é loop semanal, não evento único.

### 2.3 Mitigação no lançamento (antes de virar clash)

A parte que separa coordenação madura de "rodar clash no fim": projetar já evitando a interferência.

- **Zonas técnicas e shafts contínuos** reunindo as instalações, reduzindo travessia de vigas/pilares e regiões críticas de laje [10]; ponto zero, shafts e representação definidos no BEP desde o início [7].
- **Hierarquia de quem cede**: estrutura tem prioridade absoluta — nunca cortar armadura ou alterar seção sem cálculo e aprovação formal do estrutural; instalações por gravidade (esgoto, com declividade) cedem menos que pressurizadas; eletrocalha/eletroduto, mais flexíveis de rota, cedem primeiro [9][10][4].
- **Furo é solicitação rastreável, não improviso**: interferência que exige abertura vira pedido ao responsável estrutural, e só a solução aprovada entra no modelo e nos documentos executivos; furo, abertura, reserva (prevista antes da concretagem) e shaft são coisas distintas [10]. Pilares, paredes estruturais e fundações não são rota de instalação [10].
- **Cota Z manda**: sobreposição 2D esconde interferência vertical; esgoto desce com declividade ao longo do percurso até o shaft — o choque com a viga e o rebaixo de forro só aparecem em 3D com inclinação real [9]. Pé-direito/forro/esquadria se protegem modelando caimento, espessura de viga e drenos reais.
- **Clearance nasce no lançamento**: isolamento, suporte, abertura de porta de quadro, acesso a registro/válvula e espaço de manutenção são volumes de projeto, não sobra — se não forem modelados como zona, o soft clash nunca é detectado [4][6].

**Leitura para o Aurion:** como o Aurion é modelo único federado com MEP próprio (hidráulica/elétrica), ele pode ir além do OA: em vez de só detectar no fim, **prevenir no lançamento** — o roteador de instalações já nasce sabendo onde estão viga, pilar, shaft e zona de folga. Esse é o diferencial vendável do Mercurio; clash detection puro é commodity dos dois concorrentes do OA.

---

## 3. Mapa objetivo → operação → lacuna Aurion Mercurio/MEP → teste de cobertura

Lacunas = hipóteses a confirmar no repositório (ver limite no topo). Testes usam dataset sintético próprio (seção 4), nunca o dataset do OA.

| # | Objetivo (OA / fluxo) | Operação que o Mercurio precisa executar | Lacuna provável Aurion Mercurio/MEP | Teste de cobertura (aceite) |
|---|---|---|---|---|
| 1 | Federar disciplinas com origem comum | Importar/federar arquitetura, estrutura, hidráulica, elétrica (modelo próprio + IFC de terceiros), conferir ponto zero, unidades e alinhamento antes de testar; recusar teste com desalinhamento acima do limiar | Federação hoje é do modelo único interno; IFC externo desalinhado pode gerar clash fantasma sem aviso | Dataset com um modelo deslocado 50 mm: sistema bloqueia o teste e aponta o desalinhamento; com origem correta, zero clash fantasma |
| 2 | Matriz de interferência por par | Editor de matriz disciplinas/categorias × pares, com tipo de teste (hard/clearance/duplicate), tolerância por par, prioridade e dono; matriz versionada e salva com o projeto | Tolerância provavelmente global ou fixa no código; sem matriz, não há como reproduzir nem auditar uma rodada | Rodar mesma federação com duas matrizes distintas produz contagens diferentes e rastreáveis à matriz; relatório cita a versão da matriz |
| 3 | Hard clash confiável | Interseção volumétrica real (não só bounding box) com profundidade de penetração e ponto de contato; ignorar toque de face dentro da tolerância | Bounding box gera falso positivo em tubo inclinado/curva; penetração não quantificada impede priorizar | Gabarito plantado: 20 hard conhecidos → recall ≥ 95% e precisão ≥ 90%; tubo tangente à viga (toque) não conta |
| 4 | Soft/clearance clash | Zonas de folga geradas por regra: isolamento de tubo, abertura/manutenção de quadro, acesso a registro, pé-direito livre sob duto; teste de invasão de zona | MEP modela o elemento, não a zona; sem zona, soft clash é invisível — é o clash que custa na obra | Quadro com prumada a 200 mm da frente (folga exigida parametrizada) é apontado como clearance; afastando para a folga exigida, some |
| 5 | Duplicate e passante esperado | Detectar duplicidade entre disciplinas e classificar embutido/passante previsto (eletroduto em laje, prumada por laje) como "previsto — avisar calculista", fora da lista crítica | Sem essa classe, relatório infla e o usuário aprende a ignorar o Mercurio | Laje duplicada arquitetura×estrutura vira 1 item duplicate, não N hard; prumada por laje sai como previsto com aviso, não como crítica |
| 6 | Agrupamento por causa | Agrupar por elemento causador, zona/pavimento, sistema e par de disciplinas; grupo = 1 tarefa com contagem de ocorrências | Lista plana de clashes; um duto × 12 vigas vira 12 itens e ninguém assume | Duto cruzando 12 vigas gera 1 grupo com 12 ocorrências e 1 responsável sugerido |
| 7 | Triagem e prioridade | Classificar crítica impeditiva × cota × manutenção × tolerável; ordenar por consequência (quebra de concreto > rebaixo de forro > acesso), não por ordem de detecção | Sem severidade, tudo parece igual; coordenador perde tempo no ruído | Nos 20 plantados, os 5 impeditivos (esgoto×viga sem furo etc.) aparecem no topo; toleráveis ficam fora da lista crítica |
| 8 | Status e ciclo de vida | New → Active → Reviewed → Approved (com motivo e quem aprovou) → Resolved só por reteste; histórico por grupo entre rodadas | Sem persistência entre rodadas, cada execução recomeça do zero e não prova progresso | Rodada 2 após correção: corrigidos viram Resolved, persistentes Active, novos New; Approved não reaparece como novo |
| 9 | BCF interoperável | Exportar/importar BCF 2.1 (e ler 3.0): tópico por grupo com viewpoint (câmera, corte, GlobalIds), snapshot, status, responsável, prazo; importar resposta e atualizar status | Sem BCF, o Mercurio fala só consigo mesmo — quebra a projetação aberta que o OA ensina e trava venda para quem coordena com terceiros | Round-trip: exportar 10 tópicos, importar em ferramenta BCF de referência (ou validador aberto) sem perda de viewpoint/GlobalId; reimportar com status alterado atualiza o grupo |
| 10 | Relatório de coordenação | Relatório (PDF/HTML) com versões dos modelos, matriz, resumo por status/par, e por grupo: imagem, pavimento/eixo, elementos, responsável, decisão; aprovados com motivo | Relatório sem versão de modelo/matriz não é auditável nem serve de prova em reunião | Relatório gerado do dataset gabarito contém os 4 blocos (versões, matriz, resumo, grupos com imagem) e bate com a contagem da tela |
| 11 | Mitigação no lançamento — rota que evita | Roteador MEP consulta estrutura/arquitetura ao traçar: desvia de viga/pilar, respeita declividade do esgoto, mantém pé-direito/forro, prefere shaft/zona técnica | Se o MEP lança sem enxergar estrutura, o Mercurio só constata o estrago — igual ao concorrente | Ligar ponto de esgoto ao shaft em planta com viga no caminho: rota proposta desvia mantendo declividade e forro, ou pede furo (item 12) — nunca atravessa em silêncio |
| 12 | Furo como solicitação ao RT | Ao detectar travessia inevitável de elemento estrutural, gerar solicitação rastreável (posição, diâmetro, elemento) para aprovação do RT; só após aprovado vira reserva/furo no modelo e na prancha | Furo "automático" no modelo sem aprovação viola a regra pétrea (veredito do profissional) e cria risco estrutural | Travessia plantada gera solicitação pendente; sem aprovação, modelo/prancha não mostram furo; com aprovação registrada, reserva aparece e o clash vira Approved com motivo |
| 13 | Hierarquia de quem cede | Regras de prioridade configuráveis (estrutura > gravidade > pressurizada > elétrica/dados) sugerindo quem se move em cada grupo | Sugestão genérica "resolver conflito" não ajuda; decisão errada (mover esgoto sem declividade) cria problema novo | Grupo esgoto×eletrocalha sugere mover a eletrocalha; grupo tubo×viga nunca sugere mover/cortar a viga |
| 14 | Regras além de geometria (model checking) | Checagens de regra: furo sem luva/reserva, shaft sem acesso, quadro sem folga normativa parametrizada, elemento sem disciplina/dono | Clash geométrico sozinho não pega ausência de informação — metade da coordenação real | Shaft sem porta de acesso e furo sem reserva são apontados como regra, separados dos clashes geométricos |

**Prioridade sugerida:** P0 = itens 1–3, 5, 6, 8 (sem isso não há coordenação confiável); P1 = 4, 7, 9, 10 (sem isso não há comunicação com terceiros nem prova); P2/diferencial = 11–14 (é aqui que o Aurion passa o OA e os dois concorrentes de plataforma, porque modela o MEP e a estrutura no mesmo modelo federado).

---

## 4. Dataset de teste próprio (substituto limpo do dataset do OA)

Não usar o dataset do piloto Construa Brasil. Construir gabarito sintético sobre o golden case Lavras 10×20:

- **Plantar** ~20 interferências conhecidas cobrindo: hard (esgoto×viga, eletrocalha×pilar, duto×laje), clearance (quadro×prumada, tubo sem isolamento), duplicate (laje ×2), previsto (prumada×laje, eletroduto embutido), tolerável (eletroduto flexível × alvenaria de vedação) e regra (shaft sem acesso).
- **Gabarito** em arquivo versionado: par de elementos, tipo esperado, severidade esperada, grupo esperado.
- **Métricas por rodada:** recall e precisão por tipo, nº de grupos vs. nº bruto, tempo de execução. Regressão: rodada nova não pode derrubar recall dos plantados.
- **Ciclo completo:** corrigir 5, aprovar 2 com motivo, deixar o resto; rodada 2 deve mostrar Resolved/Approved/Active/New exatamente como o gabarito manda; exportar BCF dos abertos e reimportar.

Isso reproduz a *função* do dataset do OA (exercitar o uso com premissas conhecidas) sem tocar material de terceiros — e vira prova comercial: número real, um por vez, com gabarito aberto.

---

## 5. Fontes (consultadas em 27/12/2026)

1. Ruschel, R. C. et al. *Objetos de Aprendizagem BIM do Projeto Construa Brasil: desenvolvimento* — pôster, ENEBIM/ANTAC (ano não legível na extração pública). Escopos, usos, competências, plataformas A/B, estrutura M1–M4, vídeo/datasets/descrição com premissas. https://eventos.antac.org.br/enebim/article/download/7865/5417/33030
2. RECEPETI/MDIC. *Guia Orientativo para Planos de Implementação BIM Curricular*, março/2024 (Creative Commons 4.0). Projeto-piloto residência multifamiliar de interesse social, 10 usos, dataset em duas plataformas, dinâmica de apropriação dos OA. https://www.gov.br/mdic/pt-br/assuntos/sdic/construa-brasil/idv-neutra-defeso-eleitoral-2026/arquivos/26-06-construa-brasil-guia-para-planos-de-implementacao-bim-curricular.pdf/@@download/file/26%2006%20Construa%20Brasil%20Guia%20Para%20Planos%20de%20Implementa%C3%A7%C3%A3o%20BIM%20Curricular.pdf
3. MDIC. *Tecnologia BIM chega a 27 instituições de ensino superior*, maio/2024. Células BIM, ANTAC orientando instituições, encontros incluindo compatibilização 3D. https://www.gov.br/mdic/pt-br/assuntos/noticias/2024/maio/tecnologia-bim-chega-a-27-instituicoes-de-ensino-superior
4. BIMON. *Clash detection in BIM: how coordination really works* (página sem data de publicação exposta; acessada 27/12/2026). Tipos hard/soft/4D, matriz, tolerância por par, hierarquia, agrupamento, BCF. https://bimon.it/en/blog/clash-detection-bim-coordination
5. AECOTECH. *Coordinación BIM y Clash Detection* (sem data exposta; acessada 27/12/2026). Ciclo em seis passos, federação IFC, matriz de tolerâncias, BCF. https://aecotech.com/coordinacion-bim-clash-detection/
6. Dokteq. *BIM Clash Detection Matrix and Clash Test Setup* (sem data exposta; acessada 27/12/2026). Matriz, hard × clearance, faixas típicas de tolerância. https://dokteq.com/news/bim-clash-detection-matrix-setting-up-hard-and-soft-clash-tests
7. Coordenação e compatibilização de modelos BIM: ensino e aprendizagem colaborativos — ENEBIM/ANTAC (experiência TATE/UFC 2024.1). BEP, ponto zero, shafts, IFC, relatório de colisões. https://eventos.antac.org.br/enebim/en/article/download/7606/5705/33477
8. Orbit/Skillsfolio. *Evaluate federated models through clash detection…* (atualizado 08/11/2026 segundo a página). Tolerâncias por finalidade, BCF com GUID/responsável/prazo. https://orbit.skillsfolio.co.ke/lesson?o=20542&n=1796363698
9. 4build. *Como fazer compatibilização de projetos entre estrutura e instalações antes de iniciar a obra*, 03/12/2026. Filtro de falsos positivos, prioridade de desvio, furos/shafts antes da concretagem. https://4build.app/blog/como-fazer-compatibilizacao-projetos-estrutura-mep-obra/
10. Master em Modelagem. *Furos em vigas e lajes: compatibilização BIM* (sem data exposta; acessada 27/12/2026). Furo × abertura × reserva × shaft, solicitação rastreável ao estrutural, responsabilidade do RT. https://www.masteremmodelagem.com.br/post/furos-em-vigas-e-lajes-como-compatibilizar-estrutura-e-instala%C3%A7%C3%B5es-no-bim
11. ScanM2. *Navisworks Clash Detection* (sem data exposta; acessada 27/12/2026) — usado só como descrição pública de fluxo/status/relatório, sem copiar tela ou texto. https://scanm2.com/post/navisworks-clash-detection/
12. Imhora. *BCF Issues: BIM Collaboration Format Explained* (sem data exposta; acessada 27/12/2026). Tópico, viewpoint, GlobalId, armadilha de redesenho. https://imhora.com/disciplines/bim-2d-to-9d/bcf-issues/
13. Bimlyte. *What is a BCF file?* (sem data exposta; acessada 27/12/2026). Estrutura BCF 2.1/3.0, markup/viewpoint/snapshot. https://www.bimlyte.com/blog/what-is-a-bcf-file/
14. CrownAxis. *BIM Clash Detection Reports* (sem data exposta; acessada 27/12/2026). Conteúdo de relatório, leitura de status, reteste. https://crownaxis.sa/bim-clash-detection-reports-saudi/

*Nota de proveniência:* páginas comerciais/educacionais (4–6, 8–14) descrevem prática corrente de mercado, não norma; faixas de tolerância citadas são exemplos de prática a parametrizar por projeto, nunca valores normativos do Aurion. Nenhuma fonte protegida foi baixada; nenhum dataset, vídeo ou tela de Solibri/Navisworks foi reproduzido.
