# Aurion BIM — Cloud Credits Application Kit

## Purpose

This kit prepares Aurion BIM to apply for official cloud/startup compute programs and replace fragile free-only development limits with legitimate startup credits.

Canonical issue: https://github.com/engcleber10-del/aurion-bim/issues/6

## Official Positioning

Aurion BIM is an AI-native, cloud-first BIM SaaS platform for civil construction, focused on parametric design, automatic documentation, quantity intelligence and accessible construction workflows.

Portuguese positioning:

Aurion BIM é uma plataforma BIM SaaS, cloud-first e AI-native para construção civil, focada em projeto paramétrico, documentação automática, quantitativos inteligentes e fluxos acessíveis para profissionais da construção.

Stronger English version:

Aurion BIM is building a next-generation BIM platform for civil construction: simpler than traditional BIM, cloud-first, AI-assisted, and optimized for fast design validation, documentation, quantity extraction and construction workflows.

## Target Programs

### AWS Activate

Official site: https://aws.amazon.com/startups/credits

Fit:

- SaaS
- AI-native
- cloud-first
- possible GPU workloads
- B2B vertical market
- construction technology
- BIM/documentation/quantity intelligence

Potential use:

- EC2 development workstation
- GPU instances
- S3 storage
- CloudFront
- RDS/Postgres
- SageMaker experiments
- CI/build infrastructure

### Google Cloud for Startups

Official site: https://cloud.google.com/startup

Fit:

- Vertex AI
- Compute Engine
- Cloud Run
- GPU nodes
- storage
- AI/ML tooling
- strong relation to Colab ecosystem

### Microsoft for Startups Founders Hub

Official site: https://www.microsoft.com/startups

Fit:

- Azure credits
- GitHub/dev tooling
- OpenAI ecosystem when available
- SaaS infrastructure
- cloud workstation and deployment

### NVIDIA Inception

Official site: https://www.nvidia.com/en-us/startups/

Fit:

- AI
- geometry
- BIM
- rendering
- digital twins
- Blender/render automation
- GPU-assisted development

### Oracle Cloud Free Tier / Startup Path

Official site: https://www.oracle.com/cloud/free/

Fit:

- fallback persistent VM
- code-server
- staging services
- lightweight backend/API
- storage and database experiments

## Compute Ask

Aurion BIM is requesting cloud credits to support development and validation of a cloud-first AI-native BIM SaaS platform.

The credits will be used for:

1. development workstation
2. automated builds and tests
3. Playwright end-to-end QA
4. public demo hosting
5. GPU-assisted LLM experiments
6. BIM documentation generation
7. quantity extraction and cost intelligence
8. Blender/render automation
9. RAG/Minerva knowledge assistant

## Technical Compute Request

Required infrastructure:

- 1 persistent Linux development VM
  - 4–8 vCPU
  - 16–32 GB RAM
  - 200–500 GB SSD

- 1 GPU experimentation node
  - NVIDIA T4, L4, A10 or equivalent
  - 16–24 GB VRAM preferred

- Object storage
  - BIM assets
  - test artifacts
  - generated sheets
  - screenshots
  - demo assets

- Container hosting
  - public validation demo
  - staging API
  - FastAPI services

- CI/build resources
  - TypeScript build
  - Playwright tests
  - demo packaging

## Moto G5 / Smartphone Operated Cloud Stack

```text
Moto G5 Android
↓
Brave / ChatGPT / GitHub / Colab
↓
Cloudflare Tunnel
↓
Cloud workstation
↓
code-server / VSCode Web
↓
Codex
↓
GitHub source of truth
↓
CI / tests / HF package
↓
HF public demo
```

## Ideal Cloud Stack With Credits

```text
AWS/GCP/Azure
├─ VM dev persistente
│  ├─ Ubuntu
│  ├─ Docker
│  ├─ Node 20
│  ├─ code-server
│  ├─ GitHub CLI
│  └─ Playwright
│
├─ GPU node
│  ├─ Qwen/DeepSeek Coder
│  ├─ Minerva RAG
│  ├─ Blender headless
│  └─ IFC/geometry processing
│
├─ storage
│  ├─ screenshots
│  ├─ artifacts
│  ├─ datasets
│  └─ model assets
│
└─ deployment
   ├─ HF demo
   ├─ staging backend
   └─ public validation
```

## Application Answers

### What does your startup do?

Aurion BIM is building an AI-native, cloud-first BIM SaaS platform for civil construction. The platform focuses on parametric design, automatic documentation, sheet systems, quantity extraction, cost intelligence and AI-assisted construction workflows.

### What problem are you solving?

Professional BIM tools are often expensive, complex and hardware-heavy. Many civil construction professionals, freelancers and small offices need a simpler, cloud-accessible BIM workflow that helps them create, document, validate and estimate projects faster.

### What is your product stage?

Aurion BIM is at a pre-seed technical MVP stage. We have a working technical foundation, including a React/Vite/TypeScript frontend, a parametric BIM core, documentation/sheet systems, a public validation demo pipeline and a cloud-first development workflow.

### Why do you need cloud credits?

We need cloud credits to operate a persistent development workstation, run automated builds and tests, host public validation demos, experiment with GPU-assisted AI workflows, generate BIM documentation, automate rendering tasks and build our future RAG-based BIM assistant.

### How will credits be used?

Credits will be used for Linux development VMs, container hosting, CI/build workloads, Playwright QA, GPU instances for AI and geometry processing, object storage for artifacts, and demo deployment infrastructure.

### What makes your startup different?

Aurion BIM combines BIM workflows, AI assistance, cloud-first development and accessible product design. The goal is not to replicate traditional BIM complexity, but to create a faster, simpler and more intelligent BIM workflow for civil construction professionals.

### Who are your customers?

Initial users include civil engineers, architects, BIM professionals, construction freelancers, small offices, technical students and professionals who need faster design validation, documentation and quantity workflows.

## Email Template — English

Subject: Cloud credits request for AI-native BIM SaaS startup

Hello,

My name is Cleber Antonio Dias, founder of Aurion BIM.

Aurion BIM is a pre-seed technical startup building an AI-native, cloud-first BIM SaaS platform for civil construction.

The product is focused on:

- parametric BIM modeling
- automatic construction documentation
- sheet and print systems
- quantity extraction
- cost intelligence
- AI-assisted BIM workflows
- future IFC interoperability
- RAG-based construction knowledge assistance

We already have a working technical foundation, including a React/Vite/TypeScript frontend, a parametric BIM core, documentation and sheet systems, a public validation demo pipeline and a GitHub-based source-of-truth workflow.

We are requesting cloud credits to support:

- remote development infrastructure
- automated build and test pipelines
- Playwright QA validation
- public demo hosting
- GPU-assisted AI experiments
- BIM documentation generation
- Blender/render automation
- RAG assistant development

Aurion BIM is currently preparing for public validation, pilot users and strategic partnerships in construction technology.

Thank you for considering our application.

Best regards,
Cleber Antonio Dias
Founder, Aurion BIM

## Email Template — Portuguese

Assunto: Solicitação de créditos cloud para startup AI-native BIM

Olá,

Meu nome é Cleber Antonio Dias, fundador do Aurion BIM.

O Aurion BIM é uma startup técnica em estágio pre-seed, desenvolvendo uma plataforma BIM SaaS, cloud-first e AI-native para construção civil.

O produto é focado em:

- modelagem BIM paramétrica
- documentação automática de projetos
- sistema de pranchas e impressão
- extração de quantitativos
- inteligência de custos
- fluxos BIM assistidos por IA
- futura interoperabilidade IFC
- assistente técnico com RAG para construção civil

Já temos uma base técnica funcional, incluindo frontend React/Vite/TypeScript, núcleo BIM paramétrico, sistema de documentação e pranchas, pipeline de demo pública e fluxo GitHub como fonte da verdade.

Estamos buscando créditos de computação em nuvem para apoiar:

- infraestrutura remota de desenvolvimento
- builds e testes automatizados
- validação com Playwright
- hospedagem de demo pública
- experimentos de IA com GPU
- geração de documentação BIM
- automação de render/Blender
- desenvolvimento de assistente RAG

O Aurion BIM está se preparando para validação pública, pilotos e parcerias estratégicas em tecnologia para construção civil.

Obrigado pela atenção.

Atenciosamente,
Cleber Antonio Dias
Founder, Aurion BIM

## Short Form Text

Aurion BIM is a pre-seed technical startup building an AI-native, cloud-first BIM SaaS platform for civil construction. We are developing parametric design, automatic documentation, sheet systems, quantity intelligence and AI-assisted BIM workflows. We are applying for cloud credits to support remote development, automated QA, GPU AI experiments, BIM documentation generation and public demo validation.

## Execution Checklist

### Required before applying

- [ ] LinkedIn updated
- [ ] Instagram bio updated
- [ ] Facebook updated
- [ ] HF demo functioning
- [ ] 5 strong screenshots selected
- [ ] 60–90 second demo video recorded
- [ ] One-pager ready
- [ ] Startup email ready
- [ ] Compute ask ready
- [ ] Public summary roadmap ready
- [ ] Professional contact active

### Ideal

- [ ] Simple landing page
- [ ] LinkedIn pinned post
- [ ] Public partial repo or public issue
- [ ] Early tester form
- [ ] 5 technical posts
- [ ] 1 build-in-public video

## Application Order

1. AWS Activate
2. Microsoft for Startups Founders Hub
3. Google Cloud for Startups
4. NVIDIA Inception
5. Oracle Cloud Free Tier / startup options

## Target Classification

```text
READY_TO_APPLY_FOR_CLOUD_CREDITS
```

or

```text
NEEDS_PUBLIC_DEMO_EVIDENCE
```
