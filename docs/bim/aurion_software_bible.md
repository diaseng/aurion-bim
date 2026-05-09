# AURION BIM — BÍBLIA CANÔNICA DO SOFTWARE

Status: CANONICAL_SCOPE_UPDATE — Sprint 123

Esta bíblia define a visão oficial, o escopo, as regras de arquitetura, os módulos, o pipeline e o roadmap do Aurion BIM.

---

## 1. Visão oficial

Aurion BIM é um software BIM profissional, cloud-first e AI-native, orientado a:

- modelo central único;
- edição principal em planta 2D;
- visualização 3D separada;
- documentação automática;
- parametria BIM;
- famílias, tipos e instâncias;
- módulos disciplinares integrados;
- IA assistiva Minerva;
- demo pública derivada do produto real;
- pipeline remoto com GitHub, Colab, VSCode Web, Codex e Hugging Face.

Objetivo estratégico:

> Criar um BIM profissional competitivo com Revit, AltoQi, Promob e softwares verticais de paisagismo/render/interiores, mas com experiência mais simples, visual, rápida e acessível.

---

## 2. Regra absoluta de produto

```txt
produto real = fonte da verdade
HF demo = build derivado
não existe demo paralela
GitHub = source of truth
Colab = runtime oficial
VSCode Web = IDE oficial
Codex = agente de implementação
ChatGPT = copiloto estratégico/auditor
Minerva = IA assistente do produto
IA local/Colab = camada de economia de contexto e análise
```

Toda correção deve ser feita primeiro no código real e só depois refletida no Space/demo.

---

## 3. Modelo BIM central

Aurion opera sobre um modelo central único.

Todos os módulos devem ler e escrever no mesmo `ProjectStore` / `BimModel`.

Views, documentação, quantitativos, render, orçamento, Minerva e HF demo são derivados do modelo central.

Regra:

```txt
nenhum módulo pode manter estado autoral paralelo
```

---

## 4. Regra 2D / 3D

```txt
2D = edição
3D = visualização
Documentação = derivada do modelo
```

Regras obrigatórias:

- edição principal em planta 2D;
- 3D nunca deve disputar com 2D;
- não renderizar 2D e 3D simultaneamente no mesmo modo;
- planta ABNT é vista principal técnica;
- planta humanizada é saída derivada;
- render IA é saída derivada;
- documentação deve ser gerada a partir do modelo.

---

## 5. Módulos canônicos

### Core de projeto

- **Vesta** — arquitetura, paredes, portas, janelas, pisos, escadas, cobertura, planta ABNT e documentação arquitetônica.
- **Lares** — interiores, mobiliário, cozinhas planejadas, marcenaria, sancas, paginação, luminotécnico, texturas e design de interiores.
- **Naiade** — piscinas, bio piscinas, lagos artificiais, piscinas naturais, formatos orgânicos, praia artificial, spas, decks e áreas molhadas.
- **Topos** — terreno, topografia, curvas, cotas, declividade, implantação, platôs, muros e arrimos em conjunto com Vulcano/Saturno.

### Engenharia

- **Jupiter** — elétrica, circuitos, pontos, quadros, iluminação e compatibilização.
- **Netuno** — hidráulica, redes, conexões, pontos, drenagem e áreas molhadas.
- **Vulcano** — estrutura, pilares, vigas, fundações, muros de arrimo e contenções.

### Inteligência e interoperabilidade

- **Saturno** — orçamento, quantitativos, composição, custos, SINAPI/mock e estimativas.
- **Mercurio** — IFC, DWG, DXF, Revit, Twinmotion, Unity, Unreal, SketchUp, 3D Warehouse e exportações.
- **Minerva** — IA assistente, RAG, normas, documentos municipais, esboços, auditoria BIM, prompts e suporte ao projetista.

### Expansão

- **Flora** — paisagismo, vegetação, espécies brasileiras, biomas, arborização e mapas temáticos.
- **Stadium** — parques, clubes, praças, quadras, arenas, playgrounds e equipamentos urbanos.
- **Apolo** — energia solar, insolação, orientação, placas, radiação e estudos solares.
- **Render AI** — Stable Diffusion, upscaling, imagens de projeto, fachadas, interiores, paisagismo, thumbnails e 4K.

---

## 6. Minerva — IA canônica do Aurion

Minerva é a IA assistente do Aurion.

Funções oficiais:

- ler contexto do projeto;
- consultar documentação do Aurion;
- operar com RAG;
- ler normas ABNT e documentos municipais;
- interpretar croquis, esboços manuais e imagens;
- transformar rascunhos em propostas de projeto;
- auditar modelo BIM;
- apontar inconsistências;
- explicar erros;
- preparar prompts para Codex;
- auxiliar testes e QA;
- ajudar projetistas em aprovação, documentação e orçamento.

Regra:

```txt
Minerva assiste. Minerva não substitui o core BIM.
```

---

## 7. Minerva Habitação

Vertical de Minerva para habitação popular e financiamento.

Escopo:

- Minha Casa Minha Vida;
- Caixa Econômica Federal;
- checklists de documentação;
- simulações informativas;
- exigências de aprovação;
- orientação de projeto habitacional;
- prefeitura e regularização;
- geração de listas de pendências.

Regra:

> Minerva Habitação deve ser assistente informativo e documental. Não substitui análise técnica, jurídica, bancária ou financeira oficial.

---

## 8. Render AI

Render AI é a camada de geração visual derivada do modelo.

Stack planejada:

- Stable Diffusion;
- ComfyUI;
- Fooocus;
- Automatic1111;
- ControlNet;
- IPAdapter;
- Real-ESRGAN;
- Upscayl;
- ferramentas gratuitas de upscale para 4K.

Saídas:

- fachada;
- interiores;
- paisagismo;
- piscinas;
- plantas humanizadas;
- thumbnails de catálogo;
- imagens de apresentação comercial.

Regra:

```txt
Render AI é derivado do BIM, não substituto do BIM.
```

---

## 9. Mapas temáticos

Aurion deve evoluir para mapas temáticos gratuitos por módulo.

### Topos
- topografia;
- declividade;
- curvas de nível;
- solo;
- drenagem.

### Flora
- vegetação;
- biomas;
- espécies brasileiras;
- arborização;
- sombreamento.

### Apolo
- insolação;
- radiação;
- orientação;
- potencial solar.

### Naiade
- insolação;
- drenagem;
- áreas molhadas;
- implantação de piscinas e lagos.

### Stadium
- fluxo público;
- uso urbano;
- sombreamento;
- clima;
- acessibilidade.

---

## 10. Naiade expandido

Naiade deve suportar:

- piscinas retangulares;
- piscinas orgânicas;
- piscinas naturais;
- bio piscinas;
- lagos artificiais;
- praia artificial;
- spas;
- decks;
- cascatas;
- bordas infinitas;
- espelhos d’água;
- áreas gourmet/lazer;
- equipamentos de piscina.

---

## 11. Lares expandido

Lares deixa de ser apenas catálogo de móveis e passa a ser suíte de design de interiores.

Escopo:

- móveis soltos;
- cozinhas planejadas;
- marcenaria sob medida;
- armários;
- bancadas;
- sancas de gesso;
- drywall;
- paginação de piso;
- revestimentos;
- estudo luminotécnico;
- fachadas/interiores comerciais quando aplicável;
- texturas e materiais;
- render IA;
- integração com Saturno.

---

## 12. Muros, vedação e arrimo

Ferramentas oficiais planejadas:

- muros de vedação;
- muros de arrimo;
- contenções simples;
- platôs;
- taludes;
- cortes;
- níveis;
- integração Topos + Vulcano + Saturno;
- quantitativos de muro;
- representação em planta/corte.

---

## 13. Catálogo de texturas e materiais

Catálogo oficial deve incluir:

- pisos;
- revestimentos;
- madeira;
- pedras;
- concreto;
- água;
- vegetação;
- metais;
- vidros;
- iluminação;
- gesso;
- materiais por módulo.

Cada textura deve possuir metadata:

- nome;
- categoria;
- escala;
- aplicação;
- módulo recomendado;
- custo estimável quando aplicável;
- thumbnail;
- compatibilidade render.

---

## 14. Mercurio — exportação e interoperabilidade

Mercurio deve evoluir para export layer robusta.

Alvos:

- IFC;
- DWG;
- DXF;
- Revit;
- Twinmotion;
- Unity;
- Unreal Engine;
- SketchUp;
- 3D Warehouse;
- formatos de render;
- pranchas PDF;
- assets com metadata.

Regra:

```txt
exportação não pode quebrar o modelo central
```

---

## 15. Stadium expandido

Stadium deve permitir criar:

- parques;
- clubes;
- praças;
- quadras;
- arenas;
- playgrounds;
- pistas;
- equipamentos urbanos;
- fluxos de circulação;
- acessibilidade;
- iluminação;
- paisagismo integrado.

---

## 16. Normas ABNT por módulo

Aurion deve evoluir para checklists normativos por módulo.

Escopo:

- representação gráfica;
- parâmetros mínimos;
- cotas;
- simbologia;
- saídas de prancha;
- alertas de inconsistência;
- notas técnicas;
- documentação para aprovação.

---

## 17. Estilos de plantas e documentação

Saídas oficiais planejadas:

- planta ABNT técnica;
- planta humanizada;
- planta comercial;
- planta de prefeitura;
- prancha executiva;
- apresentação para cliente;
- render/planta colorida;
- croqui assistido por IA;
- cortes;
- fachadas;
- quantitativos;
- memoriais.

---

## 18. Minerva + normas municipais

Minerva deve trabalhar com documentos de prefeituras.

Funções:

- ler código de obras;
- ler lei de uso e ocupação;
- interpretar zoneamento;
- verificar recuos;
- taxa de ocupação;
- coeficiente de aproveitamento;
- altura máxima;
- permeabilidade;
- documentação exigida;
- checklist de aprovação.

---

## 19. Flora Brasil

Flora deve usar catálogos confiáveis de plantas brasileiras.

Escopo:

- espécies nativas;
- espécies ornamentais;
- arborização urbana;
- biomas;
- exigência de sol;
- exigência de água;
- tipo de solo;
- porte adulto;
- raiz;
- uso recomendado;
- integração com clima e mapas temáticos.

---

## 20. Hugging Face Spaces

### Space demo do produto

Atualizado a cada sprint relevante.

Deve conter:

- build derivado do produto real;
- fluxo guiado;
- user test;
- feedback;
- métricas;
- smoke test;
- relatório de versão.

### Space Freelancer AI

Space separado, mobile-first, para geração de projetos para freelancers.

Funções:

- receber briefing;
- receber croqui/imagem;
- gerar proposta inicial;
- sugerir ambientes;
- gerar lista de entregáveis;
- exportar resumo;
- acionar Minerva.

Regra:

```txt
Space separado pode ser aplicação auxiliar, mas não pode duplicar core BIM proprietário.
```

---

## 21. IA local / Colab Assist Layer

Todo prompt para Codex no VSCode Web deve incluir esta seção:

```txt
IA LOCAL / COLAB ASSIST LAYER
Antes de gastar contexto no Codex:
- usar IA local leve para resumir logs, reduzir contexto, apontar arquivos prováveis e preparar plano curto;
- usar IA local pesada/Colab GPU quando a tarefa exigir análise profunda, RAG, comparação extensa, geração BIM ou revisão arquitetural;
- enviar ao Codex apenas contexto filtrado, arquivos alvo, critérios de aceite e testes;
- objetivo: economizar tokens e evitar prompts gigantes.
```

---

## 22. Pesquisa contínua de concorrentes

Pipeline obrigatório de benchmark:

- Revit;
- AltoQi;
- Promob;
- Realtime Landscaping Architect;
- SketchUp;
- Twinmotion;
- softwares de piscinas;
- softwares de interiores;
- softwares de paisagismo;
- softwares de orçamento;
- softwares de topografia;
- renderizadores;
- ferramentas de energia solar;
- ferramentas de aprovação/documentação.

Resultado esperado:

- relatório por módulo;
- gaps;
- features inspiradas;
- roadmap de implementação;
- validação do que é relevante para o Aurion.

---

## 23. Roadmap Sprint 123–130

### Sprint 123 — Canonical Scope Bible Update

Materializar a bíblia, roadmap, pipeline e regras.

### Sprint 124 — HF Spaces + User Test System

Atualização da demo a cada sprint, user test, métricas e Space Freelancer AI.

### Sprint 125 — Minerva Research + Architecture

Arquitetura Minerva, RAG, normas, prefeitura, esboços e integração com Codex.

### Sprint 126 — Render AI + Textures + Plant Styles

Stable Diffusion, upscale 4K, texturas, plantas humanizadas e render por módulo.

### Sprint 127 — Module Benchmark Deep Research

Pesquisa profunda de concorrentes por módulo.

### Sprint 128 — Lares / Naiade / Stadium Expansion Planning

Interiores, piscinas naturais, lagos, spas, clubes, praças e parques.

### Sprint 129 — Maps + Flora + Solar + Topos

Mapas temáticos gratuitos, Flora Brasil, Topos e Apolo.

### Sprint 130 — Interoperability Export Layer

DWG, IFC, Revit, Twinmotion, Unity, Unreal, SketchUp, 3D Warehouse.

---

## 24. Critérios de aceite canônico

- Nenhum módulo trabalha fora do modelo central.
- HF demo é sempre derivada do produto real.
- Todo prompt Codex usa camada IA local/Colab.
- Minerva entra no roadmap oficial.
- Render IA é saída derivada.
- Normas e prefeituras são tratadas por Minerva/RAG.
- Exportação fica sob Mercurio.
- Mapas temáticos viram camada transversal.
- Lares, Naiade e Stadium recebem escopo expandido.
- Cada sprint relevante atualiza documentação e Space demo.
