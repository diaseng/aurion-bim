import type { ModuleType } from '@/types'
import type { BillingCycle, LicensingPlan } from '@/api/licensing'

export interface DisciplineDefinition {
  id: string
  name: string
  description: string
  status: 'active' | 'beta' | 'coming_soon'
  minPlan: LicensingPlan
  trialEligible: boolean
  moduleId: string
  targetModule?: ModuleType
}

export interface PromotionDefinition {
  id: string
  title: string
  description: string
  cta: string
  tone: 'trial' | 'monthly' | 'annual' | 'premium'
}

export interface HeroActionDefinition {
  id: string
  label: string
  description: string
  targetModule: ModuleType
}

export interface DemoDefinition {
  id: string
  title: string
  description: string
  sourcePath: string
  targetModule: ModuleType
  actionLabel?: string
}

export interface SubscriptionDefinition {
  id: string
  plan: LicensingPlan
  title: string
  priceLabel: string
  priceByCycle?: Partial<Record<BillingCycle, string>>
  subtitle: string
  subtitleByCycle?: Partial<Record<BillingCycle, string>>
  cta: string
  highlights: string[]
  featured?: boolean
}

export interface ControlledDemoStep {
  id: string
  label: string
  duration: string
  targetModule: ModuleType
}

export const DISCIPLINE_DEFINITIONS: DisciplineDefinition[] = [
  {
    id: 'vesta',
    name: 'Vesta',
    description: 'Arquitetura BIM com catalogo, viewer e edicao segura.',
    status: 'active',
    minPlan: 'starter',
    trialEligible: true,
    moduleId: 'arquitetura',
    targetModule: 'vesta',
  },
  {
    id: 'saturno',
    name: 'Saturno',
    description: 'Orcamento 5D, SINAPI e breakdown por projeto.',
    status: 'active',
    minPlan: 'starter',
    trialEligible: true,
    moduleId: 'orcamento',
    targetModule: 'saturno',
  },
  {
    id: 'mercurio',
    name: 'Mercurio',
    description: 'Importacao IFC, manifests e abertura revision-aware.',
    status: 'active',
    minPlan: 'starter',
    trialEligible: true,
    moduleId: 'ifc',
    targetModule: 'mercurio',
  },
  {
    id: 'vulcano',
    name: 'Vulcano',
    description: 'Elementos estruturais e analise revision-aware.',
    status: 'active',
    minPlan: 'pro',
    trialEligible: false,
    moduleId: 'mep',
    targetModule: 'vulcano',
  },
  {
    id: 'netuno',
    name: 'Netuno',
    description: 'Rede hidraulica com fixtures, bombas e reservatorios.',
    status: 'active',
    minPlan: 'pro',
    trialEligible: false,
    moduleId: 'mep',
    targetModule: 'netuno',
  },
  {
    id: 'jupiter',
    name: 'Jupiter',
    description: 'Circuitos, pontos, condutos e materiais revision-aware.',
    status: 'active',
    minPlan: 'pro',
    trialEligible: false,
    moduleId: 'mep',
    targetModule: 'jupiter',
  },
  {
    id: 'lares',
    name: 'Lares',
    description: 'Layout interno por ambiente com mobiliario, marcenaria, acabamentos e ergonomia.',
    status: 'active',
    minPlan: 'pro',
    trialEligible: false,
    moduleId: 'interiores',
    targetModule: 'lares',
  },
  {
    id: 'naiade',
    name: 'Naiade',
    description: 'Piscinas, spas, lagos e espelhos d agua.',
    status: 'beta',
    minPlan: 'pro',
    trialEligible: false,
    moduleId: 'mep',
    targetModule: 'naiade',
  },
  {
    id: 'topos',
    name: 'Topos',
    description: 'Terreno, topografia e escavacao.',
    status: 'active',
    minPlan: 'starter',
    trialEligible: true,
    moduleId: 'terreno',
    targetModule: 'topos',
  },
  {
    id: 'flora',
    name: 'Flora',
    description: 'Paisagismo, vegetacao e irrigacao.',
    status: 'beta',
    minPlan: 'pro',
    trialEligible: false,
    moduleId: 'paisagismo',
    targetModule: 'flora',
  },
  {
    id: 'stadium',
    name: 'Stadium',
    description: 'Quadras, equipamentos e iluminacao esportiva.',
    status: 'beta',
    minPlan: 'enterprise',
    trialEligible: false,
    moduleId: 'esportes',
    targetModule: 'stadium',
  },
  {
    id: 'apolo',
    name: 'Apolo',
    description: 'Sistemas solares com alinhamento de cobertura, strings, inversores e simulacao basica.',
    status: 'beta',
    minPlan: 'enterprise',
    trialEligible: false,
    moduleId: 'solar',
    targetModule: 'apolo',
  },
]

export const LEGACY_DISCIPLINE_TARGETS: ReadonlyArray<{
  id: string
  targetModule: ModuleType
}> = [
  { id: 'legacy-structural', targetModule: 'structural' },
  { id: 'legacy-hydraulic', targetModule: 'hydraulic' },
  { id: 'legacy-electrical', targetModule: 'electrical' },
  { id: 'legacy-interior', targetModule: 'interior' },
]

export const HERO_ACTION_DEFINITIONS: HeroActionDefinition[] = [
  {
    id: 'create-project',
    label: 'Novo Projeto',
    description: 'Criar projeto real, preparar cena inicial do Vesta e abrir o editor BIM.',
    targetModule: 'onboarding',
  },
  {
    id: 'open-project',
    label: 'Abrir Projeto',
    description: 'Retomar o projeto atual ou o ultimo projeto recente direto no Vesta.',
    targetModule: 'vesta',
  },
  {
    id: 'open-template',
    label: 'Template',
    description: 'Abrir um template real com seed e handoff seguros para o Vesta.',
    targetModule: 'vesta',
  },
  {
    id: 'watch-demo',
    label: 'Demo Guiada',
    description: 'Abrir uma demonstracao comercial direta no Vesta com canvas e cena pronta.',
    targetModule: 'vesta',
  },
]

export const DEMO_DEFINITIONS: DemoDefinition[] = [
  {
    id: 'demo-go-to-market',
    title: 'Demo Go-to-Market',
    description: 'Terreno real, OSM, massa, edificio inicial, custo basico e documentacao MVP.',
    sourcePath: 'examples/go_to_market_demo.json',
    targetModule: 'vesta',
    actionLabel: 'Ver demonstracao',
  },
  {
    id: 'demo-architecture',
    title: 'Demo Arquitetura',
    description: 'Casa compacta para arquitetura, catalogo e custo inicial.',
    sourcePath: 'examples/house_project',
    targetModule: 'vesta',
    actionLabel: 'Explorar projeto exemplo',
  },
  {
    id: 'demo-mep',
    title: 'Demo MEP',
    description: 'Edificio pequeno para eletrica e hidraulica revision-aware.',
    sourcePath: 'examples/small_building',
    targetModule: 'jupiter',
    actionLabel: 'Abrir demo',
  },
  {
    id: 'demo-structural',
    title: 'Demo Vulcano',
    description: 'Revisao estrutural basica com beams, columns e highlights.',
    sourcePath: 'examples/small_building',
    targetModule: 'vulcano',
    actionLabel: 'Abrir demo',
  },
  {
    id: 'demo-interior',
    title: 'Demo Lares',
    description: 'Layout interno e ergonomia com catalogo e review.',
    sourcePath: 'examples/house_project',
    targetModule: 'lares',
    actionLabel: 'Abrir demo',
  },
  {
    id: 'demo-landscape',
    title: 'Demo Paisagismo',
    description: 'Terreno, paisagismo e overlays externos.',
    sourcePath: 'examples/urban_block',
    targetModule: 'flora',
    actionLabel: 'Abrir demo',
  },
  {
    id: 'demo-solar',
    title: 'Demo Solar',
    description: 'Cobertura solar com paineis, inversores e simulacao.',
    sourcePath: 'examples/small_building',
    targetModule: 'apolo',
    actionLabel: 'Abrir demo',
  },
  {
    id: 'demo-naiade',
    title: 'Demo Naiade',
    description: 'Piscina e area molhada com fluxo de importacao e viewer.',
    sourcePath: 'frontend/public/samples/latest.ifc',
    targetModule: 'naiade',
    actionLabel: 'Abrir demo',
  },
]

export const PROMOTION_DEFINITIONS: PromotionDefinition[] = [
  {
    id: 'trial',
    title: 'Trial guiado de 14 dias',
    description: 'Ative seu workspace com arquitetura, IFC e orcamento sem checkout.',
    cta: 'Iniciar trial',
    tone: 'trial',
  },
  {
    id: 'monthly',
    title: 'Assinatura mensal flexivel',
    description: 'Escale para starter ou pro de acordo com o numero de disciplinas.',
    cta: 'Ver assinatura mensal',
    tone: 'monthly',
  },
  {
    id: 'annual',
    title: 'Plano anual com desconto',
    description: 'Consolidacao enterprise com previsibilidade e suporte expandido.',
    cta: 'Comparar anual',
    tone: 'annual',
  },
  {
    id: 'premium',
    title: 'Modulos premium',
    description: 'Simulacao, MEP e verticais especializadas liberadas por plano.',
    cta: 'Ativar modulos premium',
    tone: 'premium',
  },
]

export const SUBSCRIPTION_DEFINITIONS: SubscriptionDefinition[] = [
  {
    id: 'trial',
    plan: 'trial',
    title: 'Trial',
    priceLabel: 'R$ 0',
    subtitle: '14 dias',
    cta: 'Iniciar trial',
    highlights: ['Arquitetura', 'IFC', 'Orcamento'],
  },
  {
    id: 'starter',
    plan: 'starter',
    title: 'Starter',
    priceLabel: 'R$ 149',
    priceByCycle: {
      monthly: 'R$ 149',
      quarterly: 'R$ 420',
      yearly: 'R$ 1.590',
    },
    subtitle: 'por usuario / mes',
    subtitleByCycle: {
      monthly: 'por usuario / mes',
      quarterly: 'cobranca trimestral em BRL',
      yearly: 'cobranca anual em BRL',
    },
    cta: 'Assinar starter',
    highlights: ['Arquitetura', 'IFC', 'Terreno', 'Marketplace'],
  },
  {
    id: 'pro',
    plan: 'pro',
    title: 'Pro',
    priceLabel: 'R$ 299',
    priceByCycle: {
      monthly: 'R$ 299',
      quarterly: 'R$ 840',
      yearly: 'R$ 3.190',
    },
    subtitle: 'por usuario / mes',
    subtitleByCycle: {
      monthly: 'por usuario / mes',
      quarterly: 'cobranca trimestral em BRL',
      yearly: 'cobranca anual em BRL',
    },
    cta: 'Assinar pro',
    highlights: ['Starter + Simulacao', 'MEP', 'Interiores', 'Prioridade'],
    featured: true,
  },
  {
    id: 'enterprise',
    plan: 'enterprise',
    title: 'Enterprise',
    priceLabel: 'R$ 899',
    priceByCycle: {
      monthly: 'R$ 899',
      quarterly: 'R$ 2.550',
      yearly: 'R$ 9.690',
    },
    subtitle: 'operacao Brasil-first',
    subtitleByCycle: {
      monthly: 'cobranca mensal em BRL',
      quarterly: 'cobranca trimestral em BRL',
      yearly: 'cobranca anual em BRL',
    },
    cta: 'Assinar enterprise',
    highlights: ['Todos os modulos', 'SLA dedicado', 'Governanca expandida'],
  },
]

export const PLAN_COMPARISON_FEATURES = [
  {
    feature: 'Vesta + Mercurio + Saturno',
    trial: 'sim',
    starter: 'sim',
    pro: 'sim',
    enterprise: 'sim',
  },
  {
    feature: 'Vulcano + Netuno + Jupiter + Lares',
    trial: 'nao',
    starter: 'nao',
    pro: 'sim',
    enterprise: 'sim',
  },
  {
    feature: 'Topos + Flora + Naiade',
    trial: 'nao',
    starter: 'parcial',
    pro: 'sim',
    enterprise: 'sim',
  },
  {
    feature: 'Apolo + Stadium',
    trial: 'nao',
    starter: 'nao',
    pro: 'parcial',
    enterprise: 'sim',
  },
]

export const CONTROLLED_DEMO_SCRIPT: ControlledDemoStep[] = [
  { id: 'terrain', label: 'Importar terreno', duration: '10s', targetModule: 'topos' },
  { id: 'map', label: 'Ver mapa + satelite', duration: '10s', targetModule: 'topos' },
  { id: 'environment', label: 'Detectar ambiente', duration: '10s', targetModule: 'topos' },
  { id: 'massing', label: 'Gerar massa -> edificio', duration: '20s', targetModule: 'vesta' },
  { id: 'analysis', label: 'Rodar analise', duration: '10s', targetModule: 'vulcano' },
  { id: 'budget', label: 'Gerar custo', duration: '10s', targetModule: 'saturno' },
  { id: 'documentation', label: 'Gerar documentacao', duration: '10s', targetModule: 'vesta' },
]
