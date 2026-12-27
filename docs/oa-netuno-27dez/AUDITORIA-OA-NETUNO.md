# Auditoria OA — Netuno hidrossanitária (27/12/2026)

Engenharia reversa limpa a partir de fontes públicas. Resumo próprio, com
atribuição. Nenhuma tela, texto, dataset, família/biblioteca ou tabela de
terceiro foi copiada, baixada ou incorporada. Nada publicado, nenhum gasto.

> **Correção de numeração:** na fila interna é o item 1; nas fontes do
> Construa Brasil, a modelagem hidrossanitária é o **OA nº 3** do escopo
> (1 arquitetônica, 2 estrutural, **3 hidrossanitária**, 4 elétrica,
> 5 compatibilização, 6 documentação, 7 planejamento, 8 orçamentação,
> 9 colaboração em CDE, 10 as-is de infraestrutura urbana) [1][2].
> A filiação específica “GT TIC/ANTAC” não foi confirmada nas páginas
> públicas abertas; o que as fontes confirmam é ANTAC (ENEBIM/SBTIC),
> Portal BIM Acadêmico ANTAC, Núcleo de Inovação BIM (NIB) e Células BIM.

## 1. O que é o OA (síntese atribuída)

- **Programa:** Projeto Construa Brasil (Governo Federal/MDIC), pilares
  desburocratização, digitalização e industrialização; a digitalização
  difunde BIM ligada à Estratégia BIM BR. Células BIM universitárias
  (UFPR e UFPE apoiadas diretamente) e Plano de Implementação BIM
  Curricular (PIBc) geraram os Objetos de Aprendizagem (OAs) como suporte
  didático a disciplinas de engenharia, arquitetura e cursos técnicos [2][3][4].
- **Uso/competência do OA nº 3:** autoria de projeto, competência de
  modelagem, em **duas plataformas para o mesmo conteúdo**: AltoQi Builder
  (plataforma A) e Autodesk Revit (plataforma B) [1][2]. A lição de produto
  é a variação de tecnologia sobre o mesmo processo — não a interface de
  nenhuma das duas.
- **Projeto piloto comum:** conjunto habitacional de interesse social
  Campinas F (CDHU), edifício residencial verticalizado. A estratégia de
  modelagem dos OAs de modelagem segue **apartamento tipo → torre →
  elementos especiais (circulação e distribuição)**, replicada por
  disciplina, inclusive a hidrossanitária [2].
- **Exceção estrutural importante:** enquanto a maioria dos OAs começa por
  um módulo de interface da plataforma, o OA hidrossanitário organiza os
  **módulos por subsistemas** [2]. Para o Netuno, isso valida organizar a
  tela por rede (AF/AQ/esgoto/pluvial), não por ferramenta.
- **Formato de cada módulo:** vídeo + datasets + descrição; a descrição
  traz objetivo educacional, conteúdos relacionados, **premissas de
  projeto**, datasets disponibilizados e material extra [2]. Competências
  majoritariamente operacionais, com pontos funcionais/gerenciais [2].
- **Entrega/acesso:** livre acesso no Portal BIM Acadêmico (ANTAC), lançado
  em janeiro/2022, voltado a professores, alunos e profissionais [2][5].
  No conjunto dos OAs (não só o hidrossanitário): ~50 h gravadas, modelos
  em 21 plataformas e 168 datasets [1]. Livre acesso **não** foi tratado
  aqui como licença para reutilizar dataset/família em produto: nenhum
  dataset foi baixado; a licença dos datasets não foi confirmada nas
  páginas abertas (o artigo de avaliação é CC BY 4.0 [3] — isso cobre o
  artigo, não automaticamente os datasets do portal).
- **Desenvolvimento:** NIB, com colaboração de especialistas AltoQi,
  Triades e SPBIM (e, na avaliação, agradecimentos também a Revit Insano)
  [1][2]. Sequência: arquitetônica, estrutural, hidrossanitária e elétrica,
  depois compatibilização e documentação; os autores registram colaboração
  insuficiente e compatibilização sobrecarregada — aprendizado explícito:
  **mitigação de interferências precisa entrar já na modelagem de cada
  disciplina**, e a plataforma altera o mapa de processo [2].
- **Avaliação (2024, pesquisa-ação):** forças = processo facilitado,
  estrutura/organização, suporte a projeto extraclasse e à teoria;
  fraquezas = excesso de informação, exigir conhecimento prévio do
  processo e plataformas não gratuitas [3]. Tradução para o Netuno: tela
  enxuta, premissa visível e nenhum pré-requisito escondido.

## 2. Mapa objetivo → operação → lacuna da tela Netuno

Operações abaixo são o fluxo genérico de sistemas prediais
hidráulicos/sanitários inferido da organização por subsistemas [2] e do
escopo público das plataformas/normas citadas — **não** transcrição do OA.
Estado Netuno conforme sprint de lacunas de 27/12/2026
(`../lacunas-modulos-27dez/frente-a/LACUNAS-A.md` e `../lacunas-modulos-27dez/RELATORIO.md`):
rede de 8 unidades com **96 trechos** AF/AQ/esgoto (+ pluvial com IDF),
**2.400 L/dia**, reserva **4.800 L** (2 dias), Q por pesos 1,20 L/s,
pressão residual Hazen–Williams, peças contadas, quantitativo por
sistema/DN/peça e **isométrico SVG** por sistema.

| Objetivo (OA nº 3) | Operação genérica (clean room) | Estado Netuno | Lacuna da tela / próximo passo |
|---|---|---|---|
| Modelar água fria do apartamento tipo à torre | Pontos de uso → sub-ramais/ramais → colunas/prumadas → barrilete → reservatório; replicar unidade tipo | **Kernel fechado:** trechos AF lançados, pesos, perda de carga e pressão residual trecho a trecho | Tela: símbolos próprios AF (ponto, registro, coluna, barrilete, reservatório) + esquema vertical da torre; hoje a prova é rede kitnet 8 un., falta prumada de edifício vertical como a do piloto |
| Modelar água quente como subsistema próprio | Fonte/aquecedor → distribuição AQ aos pontos, com premissa térmica declarada | **Kernel fechado:** trechos AQ + energia (volume/ΔT/rendimento declarados); sem premissa → recusa nomeada | Tela: símbolo/legenda AQ distintos da AF e campo de premissa térmica visível; aquecedor (acumulação/passagem/solar) como objeto próprio ainda não é peça de tela |
| Modelar esgoto sanitário (+ ventilação) | Aparelhos → ramais de descarga/esgoto → tubo de queda → caixa de inspeção/gordura → saída; ventilação protegendo desconectores | **Circuito fechado, tabela pendente:** UHC/DN só com tabela do RT; sem tabela → `ESGOTO_SEM_TABELA_UHC_RT` | **Pendente RT:** tabela UHC por aparelho e capacidade DN×UHC (NBR 8160) como entrada assinada — não embutir de memória. Tela: símbolos esgoto/ventilação, declividade por trecho e caixa sifonada/inspeção; ventilação não consta fechada no sprint |
| Modelar águas pluviais | Cobertura/áreas de contribuição → calhas/condutores → caixas → destino, com chuva de projeto local | **Recusa + circuito pronto:** sem IDF local → `PLUVIAL_SEM_IDF_LOCAL`; com IDF declarada (parâmetros + fonte) calcula I e Q = I·A/60 | **Pendente:** IDF local (Lavras) com fonte/data como premissa do RT; tela: símbolos pluvial (calha, condutor vertical, caixa de areia/inspeção) e área de contribuição desenhável |
| Premissas explícitas por módulo | Cada módulo declara objetivo, conteúdos, premissas, dataset e material extra antes de modelar [2] | Parcial: kernel recusa sem premissa (AF/AQ/esgoto/pluvial) | Tela: **cartão de premissas** do Netuno (consumo L/pessoa·dia, dias de reserva, pesos, C, UHC/DN, IDF, fonte+data de cada um) — padrão genérico inspirado na estrutura do OA, sem copiar texto |
| Peças, conexões e quantitativo | Lançar peças/conexões ligadas aos trechos e extrair lista por sistema/diâmetro | **Fechado (contado):** joelho/tê/registro por trecho, comprimento equivalente declarado, quantitativo por sistema/DN/peça | Tela: biblioteca **própria** de símbolos AF/AQ/esgoto/pluvial (não famílias Builder/Revit), com legenda e troca de DN refletindo no quantitativo |
| Documentação do subsistema | Plantas, esquema vertical e isométrico legíveis por rede | **Isométrico fechado em SVG** (cor por sistema) | Tela: isométrico interativo por rede (ligar/desligar AF/AQ/esgoto/pluvial), esquema vertical e prancha com legenda de símbolos próprios |
| Compatibilização desde a modelagem | Mitigar interferências durante a modelagem, não só no clash final [2] | Fora do sprint Netuno (clash MEP é frente própria) | Tela: alerta de cruzamento AF/AQ × esgoto/pluvial × estrutura no lançamento do trecho; não esperar a compatibilização |
| Mesmo processo, duas tecnologias | Mesmo conteúdo em Builder e Revit [1][2] | Aurion é a terceira via: kernel próprio + premissas do RT | Não importar dataset/família; provar equivalência por **caso próprio** (kitnet 8 un. já é esse caso) e registrar divergência quando RT assinar tabelas |

## 3. O que NÃO fazer (fronteira clean room)

- Não baixar/copiar datasets, modelos, famílias, símbolos ou telas do
  Portal BIM Acadêmico, do AltoQi Builder ou do Revit para dentro do Aurion.
- Não embutir tabela normativa paga (pesos, UHC/DN, IDF) de memória ou de
  fonte secundária: entra como premissa assinada pelo RT, com fonte e data
  (regra já vigente no kernel: recusas nomeadas).
- Não prometer “igual ao Builder/Revit”: a equivalência a provar é de
  **processo e resultado no caso próprio**, com veredito do profissional
  habilitado — software é ferramenta.

## 4. Fontes (públicas, acessadas em 27/12/2026)

1. Ruschel, Kehl & Sampaio — Avaliação dos Objetos de Aprendizagem BIM do
   Projeto Construa Brasil, 5º SBTIC, ANTAC, 2025 (quadro de escopo com
   OA nº 3 hidrossanitária Builder/Revit; ~50 h, 21 plataformas, 168
   datasets no conjunto). https://eventos.antac.org.br/sbtic/article/download/7565/5890/34264
2. Ruschel, Brandão, Farias & Farias — Objetos de aprendizagem BIM do
   Projeto Construa Brasil: desenvolvimento, ENEBIM, ANTAC (DOI
   10.46421/enebim.v6i00.7865). https://eventos.antac.org.br/index.php/enebim/article/view/7865
3. Ruschel, Kehl & Sampaio — Objetos de aprendizagem BIM do Projeto
   Construa Brasil: avaliação, ENEBIM, ANTAC, 2025 (CC BY 4.0).
   https://eventos.antac.org.br/index.php/enebim/article/view/7860
4. MDIC — Tecnologia BIM chega a 27 instituições de ensino superior
   (Células BIM, encontros por disciplina incluindo hidrossanitárias).
   https://www.gov.br/mdic/pt-br/assuntos/noticias/2024/maio/tecnologia-bim-chega-a-27-instituicoes-de-ensino-superior
5. Portal BIM Acadêmico (ANTAC) — página inicial e objetivo do portal.
   https://sites.google.com/antac.org.br/portalbimacademico
6. Ruschel & Brandão — Objeto de aprendizagem BIM: proposta do Projeto
   Construa Brasil, ENEBIM, ANTAC, 2023 (projeto piloto CDHU Campinas).
   https://eventos.antac.org.br/index.php/enebim/article/view/3272?articlesBySameAuthorPage=2

Estado interno citado: `~/workspace/your_files/aurion-bim/lacunas-modulos-27dez/`
(RELATORIO.md; frente-a/LACUNAS-A.md).
