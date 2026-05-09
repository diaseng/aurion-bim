# AURION BIM — BÍBLIA CANÔNICA DO SOFTWARE

Documento canônico para orientar humanos, Codex, ChatGPT, LLMs locais, agentes no Colab e futuros colaboradores com zero conhecimento prévio do Aurion BIM.

> Regra-mãe: **produto real é a fonte da verdade; demo HF é build derivado; GitHub é source of truth; Colab é runtime; nenhuma demo paralela é permitida.**

---

## 1. Identidade do produto

Aurion BIM é uma plataforma BIM brasileira, AI-native e cloud-first, criada para projeto, documentação, orçamento, visualização e validação de edificações. O objetivo é competir progressivamente com Revit, AltoQi, Promob, SketchUp, Edificius e ferramentas de paisagismo, porém com uma proposta própria: simplicidade operacional, edição 2D profissional, inteligência assistida, demo rápida e orçamento integrado.

O Aurion não deve ser entendido como um conjunto solto de módulos. Ele é um sistema BIM centralizado, com um modelo único, múltiplas vistas derivadas e módulos disciplinares que leem e escrevem sobre a mesma verdade de projeto.

---

## 2. Princípios absolutos

1. GitHub é a fonte da verdade.
2. O código real vem antes da demo.
3. A demo Hugging Face é build derivado do produto real.
4. Nunca criar demo paralela.
5. Colab é runtime oficial remoto.
6. VSCode Web/code-server no Colab é IDE oficial cloud-first.
7. Android é camada leve de comando, revisão e prompt; não compila, não renderiza, não executa IA pesada.
8. Edição principal é sempre 2D em planta.
9. 3D é visualização, não modo principal de edição.
10. 2D e 3D nunca devem competir simultaneamente no estado inicial.
11. O modelo BIM é central e único.
12. Todas as vistas são derivadas do modelo.
13. Documentação e quantitativos são derivados; não duplicar geometria.
14. Nenhuma ação do usuário pode falhar silenciosamente.
15. Canvas deve responder sempre.
16. Catálogo nunca deve ficar vazio em demo ou fluxo guiado; deve haver fallback.
17. UI deve parecer produto comercial, não ferramenta interna.
18. Toda sprint deve gerar documentação em `docs/reports`.
19. Toda correção relevante deve beneficiar o produto real e a demo derivada.
20. Toda IA deve priorizar evidência do repositório sobre narrativa antiga.

---

## 3. Estado consolidado do produto

Classificação operacional atual: **produto BIM em evolução, com núcleo funcional e pipeline cloud-first consolidado**.

O projeto já evoluiu por fases de UX, interação, validação real, demo HF, core paramétrico, documentação automática e migração para Colab/VSCode Web. O estado correto não é mais “ideia” nem “protótipo visual”; é um produto em validação e endurecimento, com ambição de se tornar BIM profissional.

Marcos consolidados:

- UX Clarity Lock.
- Canvas 2D como centro da experiência.
- Vesta como núcleo arquitetônico.
- Módulos canônicos definidos.
- Demo HF como vitrine derivada.
- GitHub como source of truth.
- Colab como ambiente remoto.
- VSCode Web + Cloudflare Tunnel como caminho operacional.
- Pipeline Codex/ChatGPT/LLM local definido.
- Blender headless como engine auxiliar futura.
- Family/Type/Instance como base paramétrica.
- DependencyGraph/Event/Update engine como caminho para consistência paramétrica.
- Documentação automática derivada do modelo.

---

## 4. Arquitetura geral

### 4.1 Camadas

```txt
Aurion BIM
├── Frontend / Workstation
├── Shared BIM Model / ProjectStore
├── BIM Core Engine
├── Documentation Engine
├── Discipline Modules
├── Catalog / Families / Assets
├── Tests / QA / E2E
├── Deploy / HF Demo
├── Colab Runtime
├── AI Assistants / Minerva / LLM Local
└── Reports / Codex / Contexts
```

### 4.2 Modelo central

O ProjectStore deve ser a fonte única para entidades como:

```txt
walls
openings
floors
stairs
furniture
terrain
pools
vegetation
systems
electrical
hydraulic
structure
costItems
families
types
instances
levels
views
documentation
```

Nenhum módulo deve manter entidade BIM crítica apenas em estado local se essa entidade precisa aparecer em outra vista, relatório, orçamento ou módulo.

### 4.3 Views

As views são representações derivadas:

- Planta 2D.
- Corte.
- Fachada.
- 3D ortogonal/perspectivo.
- Quantitativos.
- Orçamento.
- Pranchas.

Regra: alterar o modelo deve refletir nas views derivadas.

### 4.4 Levels

Levels estruturam pavimentos, alturas e hospedagem dos elementos. Todo elemento BIM relevante deve pertencer a um nível ou contexto espacial.

### 4.5 Documentation Engine

A documentação deve ser derivada do modelo, gerando:

- planta baixa;
- cortes;
- fachadas;
- cotas;
- quantitativos;
- pranchas;
- alertas de inconsistência.

Nunca armazenar geometria duplicada de documentação se ela puder ser derivada do snapshot do modelo.

---

## 5. UX canon

### 5.1 Clarity Lock

O Clarity Lock é a regra visual central:

- uma ação dominante por vez;
- hero central no estado inicial;
- HUD só durante ação ativa;
- catálogo acessível, mas não concorrendo com canvas;
- topo minimal;
- erro leve, sem overlay agressivo;
- usuário deve entender o primeiro gesto em até 5 segundos.

### 5.2 Canvas-first

O canvas é o centro real do produto. Deve dominar a tela e sempre responder.

Obrigatório:

- grid técnico;
- zoom/pan com limites;
- auto-fit;
- preview/ghost geometry;
- snap visível;
- feedback imediato;
- seleção clara;
- Delete funcional;
- cancelamento por Escape.

### 5.3 Edição 2D / Visualização 3D

Regra:

```txt
2D = edição
3D = visualização
```

O modo padrão de abertura deve ser 2D/planta. O 3D pode ser acessado por toggle ou view específica, mas não deve confundir o fluxo de edição.

### 5.4 Planta ABNT

Padrão obrigatório:

```txt
CUT_HEIGHT = 1.20
```

Representação:

- parede cortada: linha grossa;
- parede abaixo: linha média;
- elementos acima: tracejado;
- porta: folha + arco;
- janela: abertura/corte;
- mobiliário: símbolo simplificado;
- cotas: derivadas da geometria;
- elementos não cortados devem respeitar hierarquia visual.

---

## 6. Módulos canônicos

### 6.1 Vesta — Arquitetura

Missão: ser o núcleo arquitetônico do Aurion. Tudo começa aqui.

Escopo:

- paredes;
- portas;
- janelas;
- pisos;
- escadas simples;
- níveis;
- planta ABNT;
- documentação arquitetônica;
- edição por grips;
- seleção profissional;
- constraints;
- geometria fechada;
- view sync.

Status: núcleo mais avançado e prioritário.

Regras:

- não abrir forçando wall-draw;
- iniciar em modo neutro/select;
- parede deve permitir desenho contínuo/polilinha;
- retângulo simples deve fechar em poucos segundos;
- portas/janelas devem ser hospedadas em parede;
- toda alteração deve propagar para documentação e orçamento.

Prioridades:

1. robustez de parede;
2. openings hospedados;
3. pisos;
4. escadas simples;
5. níveis;
6. cotas e documentação;
7. exportação/interoperabilidade.

---

### 6.2 Lares — Interiores

Missão: gerar percepção comercial imediata com catálogo de móveis e interiores.

Escopo:

- sofá;
- mesa;
- cama;
- armários;
- cozinha/pia;
- posicionamento em planta;
- preview no cursor;
- seleção/remoção;
- integração com ambientes e Saturno.

Regras:

- catálogo nunca pode estar vazio;
- fallback obrigatório para demo;
- item selecionado deve gerar preview;
- clique deve inserir;
- estado deve persistir ao trocar módulo.

Prioridades:

1. catálogo visual;
2. preview/inserção;
3. edição/rotação;
4. associação com ambientes;
5. quantitativos.

---

### 6.3 Naiade — Externo / Piscinas / Lazer

Missão: criar impacto visual e demonstrar integração arquitetura + área externa.

Escopo:

- piscina;
- deck;
- área externa;
- lazer;
- implantação no terreno;
- integração com Topos.

Regras:

- módulos ligados a terreno devem operar como 2D ancorado ao Topos;
- piscina deve inserir com preview;
- não depender de catálogo remoto sem fallback.

Prioridades:

1. piscina funcional;
2. deck simples;
3. ancoragem ao terreno;
4. visual 3D derivado;
5. orçamento.

---

### 6.4 Topos — Terreno / Topografia

Missão: ser a base espacial do projeto.

Escopo:

- terreno plano;
- limites;
- cotas;
- curvas de nível;
- inclinação;
- corte/aterro básico;
- implantação;
- base para Naiade, Flora, Stadium.

Regras:

- Topos define coordenadas e Z;
- módulos externos não desenham em plano genérico quando houver terreno;
- devem usar planta projetada/ancorada ao terreno.

Prioridades:

1. terreno plano para demo;
2. limites e cotas;
3. curvas de nível;
4. corte/aterro;
5. compatibilização com arquitetura.

---

### 6.5 Flora — Paisagismo / Vegetação

Missão: inserir vegetação e paisagismo, ancorados ao terreno.

Escopo:

- árvores;
- arbustos;
- gramados;
- canteiros;
- biblioteca visual;
- quantificação.

Regras:

- sempre integrado ao Topos quando houver terreno;
- 2D para edição;
- 3D como visualização derivada.

---

### 6.6 Jupiter — Elétrica

Missão: instalações elétricas.

Escopo planejado:

- pontos;
- circuitos;
- quadros;
- tomadas;
- interruptores;
- cargas;
- validações;
- quantitativos.

Status: planejado/parcial dependendo do código real; precisa sempre ser auditado antes de claim comercial.

Prioridades:

1. pontos elétricos 2D;
2. circuitos;
3. quadro;
4. quantitativos;
5. compatibilização.

---

### 6.7 Netuno — Hidráulica

Missão: instalações hidráulicas.

Escopo planejado:

- pontos de água;
- esgoto;
- conexões;
- redes;
- tubos;
- shafts;
- quantitativos.

Prioridades:

1. pontos hidrossanitários;
2. redes simples;
3. conexões;
4. quantitativos;
5. compatibilização com Vesta.

---

### 6.8 Vulcano — Estrutura

Missão: estrutura, pilares, vigas, fundações.

Escopo planejado:

- pilares;
- vigas;
- fundações;
- lajes;
- leitura estrutural básica;
- compatibilização.

Prioridades:

1. pilares;
2. vigas;
3. lajes;
4. fundações;
5. interferências.

---

### 6.9 Saturno — Orçamento / Quantitativos / SINAPI

Missão: ser diferencial comercial do Aurion.

Escopo:

- área construída;
- perímetro de paredes;
- quantitativos;
- custo estimado;
- mock SINAPI inicialmente;
- SINAPI real futuramente;
- relatórios.

Regras:

- custo não pode retornar R$ 0,00 em demo quando há elementos;
- orçamento deve ser derivado do ProjectStore;
- não inserir quantitativos manualmente se eles podem ser calculados.

Prioridades:

1. métricas confiáveis;
2. custo mock realista;
3. base SINAPI;
4. exportação;
5. composição por ambiente/módulo.

---

### 6.10 Mercurio — IFC / Interoperabilidade

Missão: importação/exportação e ponte com ecossistema BIM.

Escopo planejado:

- IFC import;
- IFC export;
- validação;
- mapeamento de entidades;
- compatibilidade com modelo central.

Prioridades:

1. mapeamento interno para IFC;
2. export simples;
3. import robusto;
4. validação;
5. round-trip.

---

### 6.11 Stadium — Esportivo / Grandes áreas

Missão: equipamentos esportivos, quadras, arenas e implantação externa.

Regra: 2D ancorado ao Topos quando houver terreno.

Escopo:

- quadras;
- arquibancadas simples;
- equipamentos;
- implantação;
- quantitativos.

---

### 6.12 Apolo — Energia / Solar / Insolação

Missão: estudos de energia, insolação e placas solares.

Escopo:

- painéis solares;
- orientação;
- insolação;
- área útil;
- estimativa energética;
- integração com cobertura.

---

## 7. Family / Type / Instance

Aurion deve seguir paradigma paramétrico:

```txt
Family = definição/categoria do elemento
Type = variação com parâmetros compartilhados
Instance = ocorrência posicionada no projeto com overrides locais
```

Exemplo:

- Family: Porta
- Type: Porta 80x210 madeira
- Instance: porta específica na parede W-12, com posição e abertura

Regras:

- alteração em Type deve propagar para instances, respeitando overrides;
- conflito entre Type e override deve ser explícito;
- update em massa deve ser eficiente;
- DependencyGraph deve evitar cascatas inconsistentes.

---

## 8. DependencyGraph / Event Engine / Update Engine

Essas camadas sustentam comportamento BIM real.

Devem garantir:

- propagação automática;
- invalidação de views;
- recalculo de documentação;
- recalculo de quantitativos;
- consistência de constraints;
- detecção de conflito;
- atualização previsível.

Exemplo:

```txt
wall length changes
→ hosted door position remains valid or reports conflict
→ floor area updates
→ documentation updates
→ Saturno updates quantity/cost
```

---

## 9. Pipeline cloud-first

### 9.1 Papéis

```txt
GitHub = fonte da verdade
Colab = execução remota
VSCode Web = IDE
Cloudflare Tunnel = acesso ao VSCode Web
Codex = agente de implementação
ChatGPT = estratégia, auditoria, prompts
LLM local/Colab = filtro e análise
Hugging Face = vitrine pública
Blender = engine auxiliar
Android = comando leve
```

### 9.2 Regras

- não depender de `C:/Users`, OneDrive ou ambiente local;
- runtime Colab preferencial em `/content/aurion-bim-runtime`;
- Drive apenas como persistência/cache;
- tokens nunca no repo;
- cada sprint deve começar com `git status`, `git remote -v`, branch e sync;
- Actions podem estar indisponíveis por billing; Colab assume papel de runner;
- HF deve ser atualizado a partir do build derivado.

---

## 10. Hugging Face Demo

A demo HF é vitrine pública, não produto paralelo.

Deve conter:

- build estático ou Docker leve;
- Vesta/Lares/Naiade como fluxo mínimo;
- catálogo mock/fallback;
- dados sem segredo;
- README;
- FEEDBACK;
- VALIDATION;
- AUTHORSHIP;
- LIMITATIONS.

Nunca publicar:

- tokens;
- engines privadas sensíveis;
- código separado não refletido no produto real;
- lógica crítica fora do controle.

Critério da demo:

- usuário entende em 5 segundos;
- cria forma arquitetônica simples;
- insere interior;
- adiciona elemento externo;
- Saturno mostra valor;
- não há clique sem resposta.

---

## 11. QA e validação

Validações mínimas por sprint:

```txt
npm run build
npx tsc --noEmit
npm test
npm run build:demo
Playwright/E2E quando aplicável
```

Validações de produto:

- teste dos 5 segundos;
- abrir Vesta e desenhar retângulo;
- inserir porta;
- inserir janela;
- trocar para Lares e inserir móvel;
- trocar para Naiade e inserir piscina;
- conferir persistência;
- conferir orçamento;
- conferir console sem erro crítico;
- conferir views sincronizadas.

Relatório obrigatório:

```txt
docs/reports/<sprint>_<tema>.md
```

---

## 12. Roadmap canônico

### Fase 1 — Núcleo Vesta/Core BIM

- parede robusta;
- openings hospedados;
- pisos;
- escadas;
- levels;
- views;
- documentação;
- constraints;
- parametric consistency.

### Fase 2 — Experiência vendável

- Lares catálogo visual;
- Naiade piscina/deck;
- Saturno custo confiável;
- HF demo forte;
- captação de testers.

### Fase 3 — Topos e módulos ancorados

- terreno;
- cotas;
- curvas;
- Naiade/Flora/Stadium ancorados.

### Fase 4 — Engenharia

- Jupiter elétrica;
- Netuno hidráulica;
- Vulcano estrutura;
- compatibilização.

### Fase 5 — Interoperabilidade

- Mercurio IFC;
- import/export;
- validação.

### Fase 6 — IA e automação

- Minerva/RAG;
- LLM local/Colab;
- geração assistida;
- análise automática;
- QA inteligente.

### Fase 7 — Asset pipeline

- Families;
- Element Creator;
- Blender headless;
- thumbnails;
- 3D Warehouse strategy;
- otimização 3D.

---

## 13. Regras para Codex e agentes

Antes de agir:

1. ler esta bíblia;
2. ler `contexts/aurion_master_context.md` se existir;
3. identificar módulo afetado;
4. confirmar se é produto real ou build derivado;
5. nunca criar demo paralela;
6. respeitar 2D como edição;
7. preservar ProjectStore;
8. documentar mudanças;
9. rodar validações;
10. registrar relatório.

Ao implementar:

- pequenas mudanças com impacto claro;
- não reescrever arquitetura sem necessidade;
- preservar testes;
- não mascarar erro real;
- não criar fallback que esconda bug estrutural sem relatório;
- separar implementado/parcial/planejado.

---

## 14. Glossário

- **Aurion BIM**: plataforma BIM principal.
- **Vesta**: arquitetura.
- **Lares**: interiores.
- **Naiade**: externo/piscina/lazer.
- **Topos**: terreno/topografia.
- **Flora**: paisagismo.
- **Jupiter**: elétrica.
- **Netuno**: hidráulica.
- **Vulcano**: estrutura.
- **Saturno**: orçamento/SINAPI.
- **Mercurio**: IFC/interoperabilidade.
- **Stadium**: esportivo.
- **Apolo**: energia/solar.
- **ProjectStore**: estado central BIM.
- **Family**: família paramétrica.
- **Type**: tipo paramétrico.
- **Instance**: ocorrência no modelo.
- **View**: representação derivada do modelo.
- **Level**: nível/pavimento.
- **Clarity Lock**: padrão UX com ação única e canvas dominante.
- **HF Demo**: demo pública no Hugging Face, derivada do produto real.
- **Colab Runtime**: execução remota oficial.
- **Minerva**: camada futura de IA/RAG do Aurion.

---

## 15. Critério de verdade

Sempre que houver conflito entre documentos:

1. código real e testes recentes;
2. relatórios de validação mais recentes;
3. esta bíblia canônica;
4. contexts canônicos;
5. prompts antigos;
6. conversas antigas.

Prompts antigos são histórico, não verdade final.

---

## 16. Conclusão

Aurion BIM deve ser desenvolvido como produto BIM profissional, não como coleção de demos. A prioridade é consolidar Vesta/Core BIM, manter UX simples e comercial, derivar demo pública do produto real, usar Colab como runtime e documentar cada avanço. O objetivo final é um BIM brasileiro, AI-native, acessível, com orçamento integrado e fluxo mais simples que ferramentas tradicionais.
