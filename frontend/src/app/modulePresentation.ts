import type { LucideIcon } from 'lucide-react'
import {
  Bot,
  Calculator,
  Droplets,
  Flower2,
  Hammer,
  Home,
  Import,
  Layers3,
  LayoutGrid,
  Map as MapIcon,
  MapPinned as MapPinnedIcon,
  ScanSearch,
  Shield,
  Sofa,
  SunMedium,
  Target,
  Waves,
  Zap,
} from 'lucide-react'
import type { ModuleType } from '@/types'

export type LayoutPresetId =
  | 'modeling'
  | 'technical'
  | 'costing'
  | 'documentation'
  | 'landscape'
  | 'interiors'

export interface RibbonSection {
  id: string
  label: string
  actions: string[]
}

export interface LayoutPreset {
  id: LayoutPresetId
  label: string
  description: string
  modules: ModuleType[]
}

export interface CommandPaletteEntry {
  id: string
  label: string
  description: string
  targetModule?: ModuleType
  layoutPreset?: LayoutPresetId
}

export interface ModulePresentation {
  moduleId: ModuleType
  publicName: string
  publicSubtitle: string
  implementationName: string
  domainKey: string
  domainLabel: string
  description: string
  icon: LucideIcon
  brandIconPath: string
  colorClass: string
  accentHex: string
  navigationVisible: boolean
  ribbonSections: RibbonSection[]
}

type ModulePresentationSeed = Omit<ModulePresentation, 'brandIconPath'>

const OFFICIAL_BRAND_ICON_PATHS: Partial<Record<ModuleType, string>> = {
  hub: '/branding/modules/saas/saas_icon.svg',
  core: '/branding/modules/normas/normas_icon.svg',
  kernel: '/branding/modules/muros/muros_icon.svg',
  editor: '/branding/modules/muros/muros_icon.svg',
  vesta: '/branding/modules/vesta/vesta_icon.svg',
  vulcano: '/branding/modules/vulcano/vulcano_icon.svg',
  netuno: '/branding/modules/netuno/netuno_icon.svg',
  jupiter: '/branding/modules/jupiter/jupiter_icon.svg',
  lares: '/branding/modules/lares/lares_icon.svg',
  mercurio: '/branding/modules/mercurio/mercurio_icon.svg',
  catalog: '/branding/modules/trainer/trainer_icon.svg',
  saturno: '/branding/modules/saturno/saturno_icon.svg',
  flora: '/branding/modules/flora/flora_icon.svg',
  topos: '/branding/modules/topos/topos_icon.svg',
  urban: '/branding/modules/otimizacao-3d/otimizacao-3d_icon.svg',
  atlas: '/branding/modules/saas/saas_icon.svg',
  chronos: '/branding/modules/trainer/trainer_icon.svg',
  hermes: '/branding/modules/render-ia/render-ia_icon.svg',
  gaia: '/branding/modules/flora/flora_icon.svg',
  naiade: '/branding/modules/naiade/naiade_icon.svg',
  stadium: '/branding/modules/stadium/stadium_icon.svg',
  apolo: '/branding/modules/apolo/apolo_icon.svg',
  hephaestus: '/branding/modules/otimizacao-3d/otimizacao-3d_icon.svg',
  ai: '/branding/modules/render-ia/render-ia_icon.svg',
  minerva: '/branding/modules/minerva/minerva_icon.svg',
  athena: '/branding/modules/render-ia/render-ia_icon.svg',
  plugins: '/branding/modules/saas/saas_icon.svg',
  onboarding: '/branding/modules/saas/saas_icon.svg',
  marketplace: '/branding/modules/trainer/trainer_icon.svg',
  admin: '/branding/modules/normas/normas_icon.svg',
  electrical: '/branding/modules/jupiter/jupiter_icon.svg',
  hydraulic: '/branding/modules/netuno/netuno_icon.svg',
  structural: '/branding/modules/vulcano/vulcano_icon.svg',
  interior: '/branding/modules/lares/lares_icon.svg',
  apollo: '/branding/modules/apolo/apolo_icon.svg',
}

function resolveBrandIconPath(moduleId: ModuleType): string {
  return OFFICIAL_BRAND_ICON_PATHS[moduleId] ?? '/branding/aurion_bim_icon.png'
}

function withBrandIcon(presentation: ModulePresentationSeed): ModulePresentation {
  return {
    ...presentation,
    brandIconPath: resolveBrandIconPath(presentation.moduleId),
  }
}

function buildFallbackPresentation(moduleId: ModuleType): ModulePresentation {
  const label = String(moduleId)
    .replace(/(^\w|-\w)/g, (segment) => segment.replace('-', '').toUpperCase())
  return withBrandIcon({
    moduleId,
    publicName: label,
    publicSubtitle: 'Modulo de apoio',
    implementationName: label.toLowerCase(),
    domainKey: 'workspace',
    domainLabel: 'Workspace',
    description: 'Surface interna preservada em SAFE MODE.',
    icon: Layers3,
    colorClass: 'bg-slate-700',
    accentHex: '#334155',
    navigationVisible: false,
    ribbonSections: [
      { id: 'create', label: 'Create', actions: ['Abrir'] },
      { id: 'view', label: 'View', actions: ['Viewer'] },
    ],
  })
}

const MODULE_PRESENTATIONS: Partial<Record<ModuleType, ModulePresentationSeed>> = {
  hub: {
    moduleId: 'hub',
    publicName: 'Projetos',
    publicSubtitle: 'Product Hub',
    implementationName: 'hub',
    domainKey: 'workspace',
    domainLabel: 'Workspace Comercial',
    description: 'Onboarding comercial, demos, planos e navegacao principal do SaaS.',
    icon: LayoutGrid,
    colorClass: 'bg-slate-800',
    accentHex: '#0f172a',
    navigationVisible: true,
    ribbonSections: [
      { id: 'create', label: 'Create', actions: ['Projeto', 'Template', 'Demo guiada'] },
      { id: 'analyze', label: 'Analyze', actions: ['Planos', 'Entitlements', 'Readiness'] },
      { id: 'catalog', label: 'Catalog', actions: ['Demos', 'Packs', 'Verticals'] },
      { id: 'view', label: 'View', actions: ['Shell', 'Workspace', 'Roadmap'] },
    ],
  },
  core: {
    moduleId: 'core',
    publicName: 'Core',
    publicSubtitle: 'Sistema e Governanca',
    implementationName: 'core/orchestrator',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Saude, readiness, integridade, registry e mapa canonico do sistema.',
    icon: Shield,
    colorClass: 'bg-slate-800',
    accentHex: '#1e293b',
    navigationVisible: true,
    ribbonSections: [
      { id: 'view', label: 'View', actions: ['Health', 'Ready', 'Registry', 'Modules'] },
      { id: 'analyze', label: 'Analyze', actions: ['Integrity', 'Metrics', 'Parity'] },
    ],
  },
  kernel: {
    moduleId: 'kernel',
    publicName: 'Kernel BIM',
    publicSubtitle: 'Parametros e Constraints',
    implementationName: 'kernel',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Families, solver, propagacao parametrica e integridade geometrica.',
    icon: Layers3,
    colorClass: 'bg-slate-700',
    accentHex: '#334155',
    navigationVisible: true,
    ribbonSections: [
      { id: 'create', label: 'Create', actions: ['Family', 'Instance', 'Parameter'] },
      { id: 'modify', label: 'Modify', actions: ['Constraint', 'Solve', 'Propagate'] },
      { id: 'view', label: 'View', actions: ['Families', 'Elements', 'Integrity'] },
    ],
  },
  editor: {
    moduleId: 'editor',
    publicName: 'Editor',
    publicSubtitle: 'Interacao e Historico',
    implementationName: 'editor',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Handles, comandos, undo/redo e previsibilidade de authoring.',
    icon: Layers3,
    colorClass: 'bg-slate-600',
    accentHex: '#475569',
    navigationVisible: true,
    ribbonSections: [
      { id: 'create', label: 'Create', actions: ['Element', 'Handle', 'Placement'] },
      { id: 'modify', label: 'Modify', actions: ['Undo', 'Redo', 'Move handle'] },
      { id: 'view', label: 'View', actions: ['History', 'Handles', 'Selection'] },
    ],
  },
  vesta: {
    moduleId: 'vesta',
    publicName: 'Vesta',
    publicSubtitle: 'arquitetura',
    implementationName: 'vesta',
    domainKey: 'design',
    domainLabel: 'Modelagem BIM',
    description: 'Authoring arquitetonico, massa, referencia, pisos, coberturas e documentacao.',
    icon: Home,
    colorClass: 'bg-orange-500',
    accentHex: '#f97316',
    navigationVisible: true,
    ribbonSections: [
      { id: 'architecture', label: 'Arquitetura', actions: ['Parede', 'Porta', 'Janela', 'Piso', 'Escada', 'Telhado', 'Forro'] },
      { id: 'structure', label: 'Estrutura', actions: ['Fundacao', 'Pilar', 'Viga', 'Laje'] },
      { id: 'insert', label: 'Inserir', actions: ['Componente', 'Catalogo', 'Familia'] },
      { id: 'create', label: 'Criar', actions: ['Nível', 'Grid', 'Ambiente', 'Escada', 'Rampa'] },
      { id: 'modify', label: 'Modificar', actions: ['Mover', 'Rotacionar', 'Copiar', 'Trim', 'Align'] },
      { id: 'annotate', label: 'Anotar', actions: ['Cotas', 'Guides', 'Níveis', 'Grids'] },
      { id: 'view', label: 'Vista', actions: ['Planta baixa', '3D', 'Corte', 'Elevação'] },
      { id: 'manage', label: 'Gerenciar', actions: ['Famílias', 'Materiais', 'Massa', 'Quantitativos'] },
      { id: 'export', label: 'Exportar', actions: ['Publicar', 'PDF', 'Revisão', 'Mercurio'] },
    ],
  },
  vulcano: {
    moduleId: 'vulcano',
    publicName: 'Vulcano',
    publicSubtitle: 'estrutural',
    implementationName: 'vulcano/structural',
    domainKey: 'technical',
    domainLabel: 'Disciplinas Tecnicas',
    description: 'Estrutural guiado por referencia com precheck, pre-dimensionamento e resumo tecnico.',
    icon: Hammer,
    colorClass: 'bg-stone-600',
    accentHex: '#78716c',
    navigationVisible: true,
    ribbonSections: [
      { id: 'structure', label: 'Structure', actions: ['Modelo base', 'Analise previa', 'Shared model'] },
      { id: 'grids', label: 'Grids', actions: ['Grid X', 'Grid Y', 'Nivel estrutural'] },
      { id: 'columns', label: 'Columns', actions: ['Pilar', 'Secao', 'Apoio'] },
      { id: 'beams', label: 'Beams', actions: ['Viga', 'Vao', 'Ligacao'] },
      { id: 'foundations', label: 'Foundations', actions: ['Sapata', 'Bloco', 'Arranque'] },
      { id: 'analyze', label: 'Analyze', actions: ['Precheck', 'Load path', 'Warnings'] },
      { id: 'review', label: 'Review', actions: ['Resumo', 'Apoios', 'Shared model'] },
      { id: 'export', label: 'Export', actions: ['Summary', 'Memorial', 'Sheet'] },
    ],
  },
  netuno: {
    moduleId: 'netuno',
    publicName: 'Netuno',
    publicSubtitle: 'hidráulica / MEP',
    implementationName: 'netuno/hydraulic',
    domainKey: 'technical',
    domainLabel: 'Disciplinas Tecnicas',
    description: 'Redes de agua, esgoto, pluvial e pressao com resumo tecnico visual.',
    icon: Droplets,
    colorClass: 'bg-sky-500',
    accentHex: '#0ea5e9',
    navigationVisible: true,
    ribbonSections: [
      { id: 'hydraulic', label: 'Hydraulic', actions: ['Rede', 'Tubo', 'Coluna', 'Reservatorio'] },
      { id: 'pipes', label: 'Pipes', actions: ['Ramal', 'Prumada', 'Diametro', 'Slope'] },
      { id: 'fixtures', label: 'Fixtures', actions: ['Fixture', 'Louca', 'Metal', 'Bomba'] },
      { id: 'systems', label: 'Systems', actions: ['Agua fria', 'Agua quente', 'Esgoto', 'Pluvial'] },
      { id: 'analyze', label: 'Analyze', actions: ['Pressao', 'Declividade', 'Material list'] },
      { id: 'view', label: 'View', actions: ['Plan', 'Vertical', 'Isometrico', 'Section'] },
      { id: 'export', label: 'Export', actions: ['Resumo', 'Checklist', 'Sheet'] },
    ],
  },
  jupiter: {
    moduleId: 'jupiter',
    publicName: 'Jupiter',
    publicSubtitle: 'elétrica',
    implementationName: 'jupiter/electrical',
    domainKey: 'technical',
    domainLabel: 'Disciplinas Tecnicas',
    description: 'Pontos, circuitos, quadros e dimensionamento com linguagem de quadro tecnico.',
    icon: Zap,
    colorClass: 'bg-amber-500',
    accentHex: '#f59e0b',
    navigationVisible: true,
    ribbonSections: [
      { id: 'electrical', label: 'Electrical', actions: ['Ponto', 'Interruptor', 'Tomada', 'Luminaria'] },
      { id: 'circuits', label: 'Circuits', actions: ['Circuito', 'Carga', 'Bitola', 'Queda de tensao'] },
      { id: 'devices', label: 'Devices', actions: ['Tomada', 'Luminaria', 'SPDA', 'Infra'] },
      { id: 'panels', label: 'Panels', actions: ['Quadro', 'Panel schedule', 'Disjuntor', 'Feeders'] },
      { id: 'analyze', label: 'Analyze', actions: ['Dimensionar', 'Warnings', 'Load balance'] },
      { id: 'view', label: 'View', actions: ['Plan', 'Por circuito', '3D', 'Warnings'] },
      { id: 'export', label: 'Export', actions: ['Schedule', 'Lista', 'Sheet'] },
    ],
  },
  lares: {
    moduleId: 'lares',
    publicName: 'Lares',
    publicSubtitle: 'interiores',
    implementationName: 'lares/interior',
    domainKey: 'design',
    domainLabel: 'Modelagem BIM',
    description: 'Interiores com edicao por ambiente, marcenaria, materiais e acabamentos com leitura comercial.',
    icon: Sofa,
    colorClass: 'bg-rose-500',
    accentHex: '#f43f5e',
    navigationVisible: true,
    ribbonSections: [
      { id: 'interiors', label: 'Interiors', actions: ['Layout', 'Ambiente', 'Modulo', 'Armario'] },
      { id: 'furniture', label: 'Furniture', actions: ['Movel', 'Sofa', 'Mesa', 'Cadeira'] },
      { id: 'cabinetry', label: 'Cabinetry', actions: ['Cozinha', 'Banheiro', 'Marcenaria', 'Duplicate'] },
      { id: 'finishes', label: 'Finishes', actions: ['Acabamento', 'Palette', 'Material', 'Favoritos'] },
      { id: 'view', label: 'View', actions: ['Plan', '3D', 'Ambiente', 'Commercial'] },
      { id: 'export', label: 'Export', actions: ['Lista', 'Sheet', 'Render-ready'] },
    ],
  },
  mercurio: {
    moduleId: 'mercurio',
    publicName: 'Mercurio',
    publicSubtitle: 'IFC / interoperabilidade',
    implementationName: 'mercurio',
    domainKey: 'workspace',
    domainLabel: 'Workspace Comercial',
    description: 'Importadores reference-first para IFC, DWG, DXF, SKP e RVT.',
    icon: Import,
    colorClass: 'bg-blue-600',
    accentHex: '#2563eb',
    navigationVisible: true,
    ribbonSections: [
      { id: 'import', label: 'Import', actions: ['Import IFC', 'Import DXF', 'Import DWG', 'Import RVT'] },
      { id: 'mapping', label: 'Mapping', actions: ['Catalog candidates', 'IFC class', 'Bindings'] },
      { id: 'federation', label: 'Federation', actions: ['Preview', 'Overlay', 'Publish state'] },
      { id: 'export', label: 'Export', actions: ['Export IFC', 'GLB', 'Revision', 'Summary'] },
    ],
  },
  catalog: {
    moduleId: 'catalog',
    publicName: 'Catalog',
    publicSubtitle: 'Assets e Proveniencia',
    implementationName: 'catalog',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Assets, families, source_type, fabricante, linha e confianca comercial.',
    icon: Layers3,
    colorClass: 'bg-slate-700',
    accentHex: '#334155',
    navigationVisible: true,
    ribbonSections: [
      { id: 'catalog', label: 'Catalog', actions: ['Families', 'Provenance', 'Marketplace'] },
      { id: 'analyze', label: 'Analyze', actions: ['Trust', 'ABNT', 'SINAPI', 'Readiness'] },
      { id: 'view', label: 'View', actions: ['Filters', 'Preview', 'Spec'] },
    ],
  },
  saturno: {
    moduleId: 'saturno',
    publicName: 'Saturno',
    publicSubtitle: 'orçamento 5D / SINAPI',
    implementationName: 'saturno',
    domainKey: 'commercial',
    domainLabel: 'Custos e Entrega',
    description: 'Custo visual, SINAPI, breakdown regional e fechamento Building -> Cost -> Sheet.',
    icon: Calculator,
    colorClass: 'bg-emerald-600',
    accentHex: '#059669',
    navigationVisible: true,
    ribbonSections: [
      { id: 'cost', label: 'Cost', actions: ['Estimate', 'Budget', 'Regional preview'] },
      { id: 'sinapi', label: 'SINAPI', actions: ['UF', 'Mes', 'Composicao', 'Coverage'] },
      { id: 'quantities', label: 'Quantities', actions: ['By discipline', 'By element', 'Coverage', 'Bind cost'] },
      { id: 'scenarios', label: 'Scenarios', actions: ['Fallback', 'Regional', 'Alt 01', 'Alt 02'] },
      { id: 'reports', label: 'Reports', actions: ['Resumo', 'Cards', 'DOM', 'Sheet handoff'] },
      { id: 'export', label: 'Export', actions: ['Report', 'Package', 'Closeout'] },
    ],
  },
  flora: {
    moduleId: 'flora',
    publicName: 'Flora',
    publicSubtitle: 'paisagismo',
    implementationName: 'flora',
    domainKey: 'outdoor',
    domainLabel: 'Terreno e Outdoor',
    description: 'Paisagismo pro para jardins, pracas, parques, irrigacao e urbanismo leve.',
    icon: Flower2,
    colorClass: 'bg-green-600',
    accentHex: '#16a34a',
    navigationVisible: true,
    ribbonSections: [
      { id: 'landscape', label: 'Landscape', actions: ['Plantio', 'Canteiro', 'Deck', 'Playground'] },
      { id: 'plants', label: 'Plants', actions: ['Arvore', 'Arbusto', 'Forracao', 'Tropical'] },
      { id: 'hardscape', label: 'Hardscape', actions: ['Caminho', 'Piso', 'Pergolado', 'Mobiliario'] },
      { id: 'irrigation', label: 'Irrigation', actions: ['Zonas', 'Pontos', 'Gotejo', 'Aspersao'] },
      { id: 'view', label: 'View', actions: ['Plan', '3D', 'Entorno', 'Contexto'] },
      { id: 'export', label: 'Export', actions: ['Scope', 'Cost handoff', 'Sheet'] },
    ],
  },
  topos: {
    moduleId: 'topos',
    publicName: 'Topos',
    publicSubtitle: 'terreno',
    implementationName: 'topos',
    domainKey: 'outdoor',
    domainLabel: 'Terreno e Outdoor',
    description: 'Terreno, topografia, corte e aterro, geosession e base para implantacao.',
    icon: MapPinnedIcon,
    colorClass: 'bg-amber-700',
    accentHex: '#b45309',
    navigationVisible: true,
    ribbonSections: [
      { id: 'terrain', label: 'Terrain', actions: ['Terreno', 'SRTM', 'Patamar', 'Talude'] },
      { id: 'context', label: 'Context', actions: ['Bing', 'Google', 'OSM', 'Satellite'] },
      { id: 'survey', label: 'Survey', actions: ['MDT', 'Survey', 'North', 'Facade axis'] },
      { id: 'cutfill', label: 'Cut-Fill', actions: ['Cut/Fill', 'Bench', 'Alignment', 'Slope'] },
      { id: 'solar', label: 'Solar', actions: ['Shadow', 'North', 'Facade axis', 'Report'] },
      { id: 'view', label: 'View', actions: ['Plan', 'Terrain', 'Section', 'Satellite'] },
      { id: 'export', label: 'Export', actions: ['Geo session', 'Base', 'Report'] },
    ],
  },
  urban: {
    moduleId: 'urban',
    publicName: 'Urban',
    publicSubtitle: 'Analise Urbana e Contexto',
    implementationName: 'urban',
    domainKey: 'outdoor',
    domainLabel: 'Terreno e Outdoor',
    description: 'City model, metricas urbanas, clima, sol e contexto territorial com apoio de Hermes e Gaia.',
    icon: MapIcon,
    colorClass: 'bg-cyan-700',
    accentHex: '#0f766e',
    navigationVisible: true,
    ribbonSections: [
      { id: 'create', label: 'Create', actions: ['City model', 'Mapa base', 'Clima'] },
      { id: 'modify', label: 'Modify', actions: ['Anchor', 'Radius', 'Context layers'] },
      { id: 'analyze', label: 'Analyze', actions: ['Sol', 'Metricas', 'Energia'] },
      { id: 'annotate', label: 'Annotate', actions: ['Orientacao', 'Zonas', 'Contexto'] },
      { id: 'view', label: 'View', actions: ['GIS', 'Sun path', 'Urban metrics'] },
      { id: 'export', label: 'Export', actions: ['Snapshot', 'Report'] },
    ],
  },
  atlas: {
    moduleId: 'atlas',
    publicName: 'Atlas',
    publicSubtitle: 'Jobs e Handoff',
    implementationName: 'atlas',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Fila operacional, estados de execucao e leitura clara do handoff de jobs da plataforma.',
    icon: ScanSearch,
    colorClass: 'bg-slate-700',
    accentHex: '#334155',
    navigationVisible: true,
    ribbonSections: [
      { id: 'view', label: 'View', actions: ['Queue', 'Health', 'Artifacts'] },
      { id: 'analyze', label: 'Analyze', actions: ['State', 'Origin', 'Throughput'] },
    ],
  },
  chronos: {
    moduleId: 'chronos',
    publicName: 'Chronos',
    publicSubtitle: 'Scheduler e Dependencias',
    implementationName: 'chronos',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Agendamento tecnico, janela temporal de execucao e dependencias de rotina com narrativa operacional.',
    icon: ScanSearch,
    colorClass: 'bg-slate-600',
    accentHex: '#475569',
    navigationVisible: true,
    ribbonSections: [
      { id: 'view', label: 'View', actions: ['Queue', 'Timeline', 'Status'] },
      { id: 'analyze', label: 'Analyze', actions: ['Dependencies', 'Latency', 'Readiness'] },
    ],
  },
  hermes: {
    moduleId: 'hermes',
    publicName: 'Hermes',
    publicSubtitle: 'Mensageria e Eventos',
    implementationName: 'hermes',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Fluxo de eventos e handoff intermodular com rastreabilidade operacional e status visivel.',
    icon: ScanSearch,
    colorClass: 'bg-cyan-700',
    accentHex: '#0f766e',
    navigationVisible: true,
    ribbonSections: [
      { id: 'view', label: 'View', actions: ['Flow', 'Events', 'Queue'] },
      { id: 'analyze', label: 'Analyze', actions: ['Traceability', 'Source', 'Reliability'] },
    ],
  },
  gaia: {
    moduleId: 'gaia',
    publicName: 'Gaia',
    publicSubtitle: 'Geo Contexto e Territorio',
    implementationName: 'gaia',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Contexto territorial, datasets e pipeline geoespacial de base para Topos, Urban e simulacoes tecnicas.',
    icon: MapIcon,
    colorClass: 'bg-emerald-700',
    accentHex: '#047857',
    navigationVisible: true,
    ribbonSections: [
      { id: 'view', label: 'View', actions: ['Sources', 'Pipeline', 'Datasets'] },
      { id: 'analyze', label: 'Analyze', actions: ['Provenance', 'Coverage', 'Geo context'] },
    ],
  },
  naiade: {
    moduleId: 'naiade',
    publicName: 'Naiade',
    publicSubtitle: 'piscinas e spas',
    implementationName: 'naiade',
    domainKey: 'outdoor',
    domainLabel: 'Terreno e Outdoor',
    description: 'Piscinas, spas, lagos e fontes com integracao de agua e implantacao.',
    icon: Waves,
    colorClass: 'bg-cyan-600',
    accentHex: '#0891b2',
    navigationVisible: true,
    ribbonSections: [
      { id: 'pools', label: 'Pools', actions: ['Piscina', 'Lago', 'Borda infinita', 'Prainha'] },
      { id: 'spas', label: 'Spas', actions: ['Spa', 'Hidro', 'Aquecimento', 'Jets'] },
      { id: 'waterproofing', label: 'Waterproofing', actions: ['Impermeabilizacao', 'Revestimento', 'Deck molhado'] },
      { id: 'systems', label: 'Systems', actions: ['Bombas', 'Casa de maquinas', 'Eletrica', 'Hidraulica'] },
      { id: 'view', label: 'View', actions: ['Plan', '3D', 'Implantacao', 'Topos link'] },
      { id: 'export', label: 'Export', actions: ['Resumo', 'Sheet'] },
    ],
  },
  stadium: {
    moduleId: 'stadium',
    publicName: 'Stadium',
    publicSubtitle: 'esportivo',
    implementationName: 'stadium',
    domainKey: 'outdoor',
    domainLabel: 'Terreno e Outdoor',
    description: 'Quadras, equipamentos, iluminacao e entorno esportivo.',
    icon: Target,
    colorClass: 'bg-lime-600',
    accentHex: '#65a30d',
    navigationVisible: true,
    ribbonSections: [
      { id: 'sports', label: 'Sports', actions: ['Quadra', 'Campo', 'Arquibancada', 'Marcacao'] },
      { id: 'courts', label: 'Courts', actions: ['Futebol', 'Tenis', 'Basquete', 'Multiuso'] },
      { id: 'equipment', label: 'Equipment', actions: ['Trave', 'Rede', 'Aparelho', 'Suporte'] },
      { id: 'lighting', label: 'Lighting', actions: ['Poste', 'Refletor', 'Night study', 'Acessos'] },
      { id: 'view', label: 'View', actions: ['Plan', '3D', 'Entorno', 'Night study'] },
      { id: 'export', label: 'Export', actions: ['Scope', 'Sheet'] },
    ],
  },
  apolo: {
    moduleId: 'apolo',
    publicName: 'Apolo',
    publicSubtitle: 'solar fotovoltaico',
    implementationName: 'apolo',
    domainKey: 'technical',
    domainLabel: 'Disciplinas Tecnicas',
    description: 'Telhado solar com alinhamento Topos/Vesta, strings, inversores e link de custo com Saturno.',
    icon: SunMedium,
    colorClass: 'bg-yellow-500',
    accentHex: '#eab308',
    navigationVisible: true,
    ribbonSections: [
      { id: 'solar', label: 'Solar', actions: ['Sistema', 'Roof', 'Painel', 'Array'] },
      { id: 'panels', label: 'Panels', actions: ['Painel', 'Fixacao', 'Tilt', 'Azimute'] },
      { id: 'strings', label: 'Strings', actions: ['String', 'Ligacao', 'DC/AC', 'Grouping'] },
      { id: 'inverters', label: 'Inverters', actions: ['Inversor', 'MPPT', 'Feeders', 'Topology'] },
      { id: 'yield', label: 'Yield', actions: ['Eficiencia', 'Geracao', 'Capacity factor', 'ROI'] },
      { id: 'cost', label: 'Cost', actions: ['Saturno link', 'Budget group', 'Capex', 'Payback'] },
      { id: 'export', label: 'Export', actions: ['Resumo', 'Sheet', 'Closeout'] },
    ],
  },
  hephaestus: {
    moduleId: 'hephaestus',
    publicName: 'Hephaestus',
    publicSubtitle: 'Compute e Detailing',
    implementationName: 'hephaestus',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Processamento pesado, artifacts e detailing especializado com visibilidade operacional e leitura de entrega.',
    icon: Hammer,
    colorClass: 'bg-stone-700',
    accentHex: '#57534e',
    navigationVisible: true,
    ribbonSections: [
      { id: 'view', label: 'View', actions: ['Jobs', 'Artifacts', 'Health'] },
      { id: 'analyze', label: 'Analyze', actions: ['Runtime', 'Queue', 'Engine'] },
    ],
  },
  ai: {
    moduleId: 'ai',
    publicName: 'AI',
    publicSubtitle: 'Engine e Orquestracao',
    implementationName: 'ai',
    domainKey: 'intelligence',
    domainLabel: 'Inteligencia',
    description: 'Entrada canonica da camada AI, consolidando engine, contexto e roteamento para Minerva e Athena.',
    icon: Bot,
    colorClass: 'bg-violet-600',
    accentHex: '#7c3aed',
    navigationVisible: true,
    ribbonSections: [
      { id: 'create', label: 'Create', actions: ['Projeto AI', 'Contexto', 'Checklist'] },
      { id: 'analyze', label: 'Analyze', actions: ['Athena', 'ABNT', 'Cost', 'Catalog'] },
      { id: 'annotate', label: 'Annotate', actions: ['Minerva', 'Corrections', 'Summaries'] },
      { id: 'view', label: 'View', actions: ['Insights', 'Reasoning trail'] },
    ],
  },
  minerva: {
    moduleId: 'minerva',
    publicName: 'Minerva',
    publicSubtitle: 'copiloto operacional',
    implementationName: 'minerva',
    domainKey: 'intelligence',
    domainLabel: 'Inteligencia',
    description: 'Assistente UI-facing para review, issues, sugestoes e aplicacao segura no modelo.',
    icon: Bot,
    colorClass: 'bg-fuchsia-600',
    accentHex: '#c026d3',
    navigationVisible: true,
    ribbonSections: [
      { id: 'review', label: 'Review', actions: ['Review atual', 'Issue', 'Suggestion', 'Warnings'] },
      { id: 'suggestions', label: 'Suggestions', actions: ['Actions', 'Apply', 'Trace', 'Explain'] },
      { id: 'issues', label: 'Issues', actions: ['High', 'Medium', 'Low', 'Assigned'] },
      { id: 'actions', label: 'Actions', actions: ['Import guidance', 'Publish guidance', 'Federation hint'] },
      { id: 'export', label: 'Export', actions: ['Review package', 'Trace', 'Closeout note'] },
    ],
  },
  athena: {
    moduleId: 'athena',
    publicName: 'Athena',
    publicSubtitle: 'Analytics e Decisao',
    implementationName: 'athena',
    domainKey: 'intelligence',
    domainLabel: 'Inteligencia',
    description: 'Camada analitica complementar para jobs, recomendacoes e otimizacao rastreavel.',
    icon: Bot,
    colorClass: 'bg-indigo-600',
    accentHex: '#4f46e5',
    navigationVisible: false,
    ribbonSections: [
      { id: 'analyze', label: 'Analyze', actions: ['Optimization', 'Metrics', 'Jobs'] },
      { id: 'view', label: 'View', actions: ['Results', 'Reasoning'] },
    ],
  },
  plugins: {
    moduleId: 'plugins',
    publicName: 'Plugins',
    publicSubtitle: 'Extensoes e Sandbox',
    implementationName: 'plugins/marketplace',
    domainKey: 'platform',
    domainLabel: 'Plataforma',
    description: 'Marketplace, sandbox e extensoes operacionais com fallback seguro preservado.',
    icon: Layers3,
    colorClass: 'bg-slate-600',
    accentHex: '#475569',
    navigationVisible: true,
    ribbonSections: [
      { id: 'create', label: 'Create', actions: ['Instalar', 'Executar', 'Atualizar'] },
      { id: 'catalog', label: 'Catalog', actions: ['Plugins', 'Assets', 'Sandbox'] },
      { id: 'view', label: 'View', actions: ['Compatibilidade', 'Status', 'Fallback'] },
    ],
  },
  onboarding: {
    moduleId: 'onboarding',
    publicName: 'Usuarios',
    publicSubtitle: 'Onboarding',
    implementationName: 'onboarding',
    domainKey: 'workspace',
    domainLabel: 'Workspace Comercial',
    description: 'Entrada guiada, tenant e bootstrap.',
    icon: ScanSearch,
    colorClass: 'bg-slate-500',
    accentHex: '#64748b',
    navigationVisible: false,
    ribbonSections: [{ id: 'create', label: 'Create', actions: ['Workspace', 'Tenant', 'Projeto'] }],
  },
}

export const LAYOUT_PRESETS: LayoutPreset[] = [
  {
    id: 'modeling',
    label: 'Modelagem',
    description: 'Arquitetura, kernel, editor e interoperabilidade.',
    modules: ['hub', 'vesta', 'kernel', 'editor', 'mercurio'],
  },
  {
    id: 'technical',
    label: 'Disciplinas',
    description: 'Estrutural, eletrica, hidrossanitaria e solar.',
    modules: ['vulcano', 'jupiter', 'netuno', 'apolo'],
  },
  {
    id: 'costing',
    label: 'Orcamento',
    description: 'Saturno, catalogo e fechamento comercial.',
    modules: ['saturno', 'catalog', 'mercurio', 'vesta'],
  },
  {
    id: 'documentation',
    label: 'Documentacao',
    description: 'Pranchas, sheets e entregaveis.',
    modules: ['vesta', 'saturno', 'vulcano'],
  },
  {
    id: 'landscape',
    label: 'Paisagismo',
    description: 'Flora, Topos, Urban e Naiade.',
    modules: ['flora', 'topos', 'urban', 'naiade', 'stadium'],
  },
  {
    id: 'interiors',
    label: 'Interiores',
    description: 'Lares, Catalog e Saturno.',
    modules: ['lares', 'catalog', 'saturno'],
  },
]

const MODULE_PRESENTATION_ALIASES: Partial<Record<ModuleType, ModuleType>> = {
  structural: 'vulcano',
  hydraulic: 'netuno',
  electrical: 'jupiter',
  interior: 'lares',
  marketplace: 'plugins',
  admin: 'core',
  apollo: 'apolo',
}

export function resolveModulePresentationId(moduleId: ModuleType): ModuleType {
  return MODULE_PRESENTATION_ALIASES[moduleId] ?? moduleId
}

export function getModulePresentation(moduleId: ModuleType): ModulePresentation {
  const resolved = resolveModulePresentationId(moduleId)
  const entry = MODULE_PRESENTATIONS[resolved]
  if (!entry) {
    return buildFallbackPresentation(resolved)
  }
  return withBrandIcon(entry)
}

export function getNavigationGroups(): Array<{
  key: string
  label: string
  modules: ModulePresentation[]
}> {
  const groups = new Map<string, { key: string; label: string; modules: ModulePresentation[] }>()
  Object.values(MODULE_PRESENTATIONS).forEach((entry) => {
    if (!entry?.navigationVisible) {
      return
    }
    const brandedEntry = withBrandIcon(entry)
    if (!groups.has(entry.domainKey)) {
      groups.set(entry.domainKey, {
        key: entry.domainKey,
        label: entry.domainLabel,
        modules: [],
      })
    }
    groups.get(entry.domainKey)?.modules.push(brandedEntry)
  })
  return Array.from(groups.values()).map((group) => ({
    ...group,
    modules: group.modules.sort((left, right) => left.publicName.localeCompare(right.publicName)),
  }))
}

export function buildCommandPaletteEntries(): CommandPaletteEntry[] {
  const moduleEntries = getNavigationGroups().flatMap((group) =>
    group.modules.map((module) => ({
      id: `module:${module.moduleId}`,
      label: `${module.publicName} - ${module.publicSubtitle}`,
      description: `${group.label} | fluxo canonico do produto`,
      targetModule: module.moduleId,
    }))
  )

  const presetEntries = LAYOUT_PRESETS.map((preset) => ({
    id: `layout:${preset.id}`,
    label: `Layout ${preset.label}`,
    description: preset.description,
    layoutPreset: preset.id,
  }))

  return [...moduleEntries, ...presetEntries]
}
