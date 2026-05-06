import React from 'react'
import { Layers3, PackageOpen } from 'lucide-react'
import { switchWorkspaceModule } from '@/app/workspaceModuleSwitch'
import { useAppStore } from '@/state/appStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import type { ModuleType } from '@/types'
import {
  getModulePresentation,
  LAYOUT_PRESETS,
  resolveModulePresentationId,
  type LayoutPresetId,
} from '@/app/modulePresentation'
import { ProjectBrowser, type ProjectBrowserItem, type ProjectBrowserSection } from './ProjectBrowser'

function canonicalModuleId(moduleId: string): ModuleType {
  return resolveModulePresentationId(moduleId as ModuleType)
}

interface SidebarProps {
  layoutPreset: LayoutPresetId
  onLayoutPresetChange: (preset: LayoutPresetId) => void
}

const legacyDisciplineContractMarkers = [
  { id: 'structural', name: 'Structural' },
  { id: 'hydraulic', name: 'Hydraulic' },
  { id: 'electrical', name: 'Electrical' },
  { id: 'interior', name: 'Interior' },
  { id: 'apolo', name: 'Apolo' },
  { id: 'stadium', name: 'Stadium' },
  { id: 'mercurio', name: 'Mercurio' },
  { id: 'saturno', name: 'Saturno' },
] as const

function moduleTreeItems(
  moduleId: ModuleType,
  options: {
    revisionId: string
    selectionLabel: string | null
    catalogFamily: string | null
    activeScaleLabel: string
  }
): ProjectBrowserItem[] {
  const pushSelection = (items: ProjectBrowserItem[], label: string, meta: string, detail: string) => {
    items.push({
      id: `${moduleId}:selection`,
      label,
      meta,
      detail,
      indent: 1,
      badge: 'ativo',
      active: Boolean(options.selectionLabel || options.catalogFamily),
    })
  }

  switch (moduleId) {
    case 'vesta': {
      const items: ProjectBrowserItem[] = [
        { id: 'vesta-levels', label: 'Levels', meta: 'L1 | L2 | rooms | grids', badge: 'tree' },
        { id: 'vesta-families', label: 'Families', meta: 'walls | doors | windows | slabs', badge: 'catalog' },
        { id: 'vesta-envelope', label: 'Envelope', meta: 'roofs | stairs | ramps | massa', badge: 'model' },
        { id: 'vesta-revisions', label: 'Revisions', meta: options.revisionId || 'draft', detail: 'Publish manual antes do handoff.', badge: 'manual' },
      ]
      if (options.catalogFamily || options.selectionLabel) {
        pushSelection(
          items,
          options.catalogFamily || options.selectionLabel || 'Parede canonica',
          options.catalogFamily ? 'family/type armado' : 'selecao ativa',
          'Catalog-first authoring e edicao parametricamente rastreavel.'
        )
      }
      return items
    }
    case 'vulcano':
      return [
        { id: 'vulcano-grids', label: 'Grids', meta: 'eixos | niveis | lancamento', badge: 'tree' },
        { id: 'vulcano-columns', label: 'Columns', meta: 'pilares | secoes | apoios', badge: 'real' },
        { id: 'vulcano-beams', label: 'Beams', meta: 'vigas | vaos | ligacoes', badge: 'real' },
        { id: 'vulcano-foundations', label: 'Foundations', meta: 'sapatas | blocos | arrancos', badge: 'real' },
        { id: 'vulcano-review', label: 'Review', meta: 'precheck | cargas | shared model', detail: `escala ${options.activeScaleLabel}`, badge: 'review' },
      ]
    case 'jupiter':
      return [
        { id: 'jupiter-circuits', label: 'Circuits', meta: 'circuitos | cargas | paines', badge: 'tree' },
        { id: 'jupiter-devices', label: 'Devices', meta: 'tomadas | luminarias | SPDA', badge: 'real' },
        { id: 'jupiter-panels', label: 'Panels', meta: 'quadros | breakers | feeders', badge: 'real' },
        { id: 'jupiter-conduits', label: 'Conduits', meta: 'condutos | trajetos | arquitetura', badge: 'route' },
        { id: 'jupiter-revision', label: 'Revision context', meta: options.revisionId || 'draft', detail: 'Publish manual para closeout e federation.', badge: 'manual' },
      ]
    case 'netuno':
      return [
        { id: 'netuno-networks', label: 'Networks', meta: 'agua fria | quente | esgoto | pluvial', badge: 'tree' },
        { id: 'netuno-pipes', label: 'Pipes', meta: 'trechos | diametros | slopes', badge: 'real' },
        { id: 'netuno-fixtures', label: 'Fixtures', meta: 'fixtures | reservatorios | bombas', badge: 'real' },
        { id: 'netuno-risers', label: 'Vertical logic', meta: 'prumadas | schemes | pressao', badge: 'review' },
        { id: 'netuno-revision', label: 'Revision context', meta: options.revisionId || 'draft', detail: 'Rede authoring -> publish manual -> Saturno / Mercurio.', badge: 'manual' },
      ]
    case 'lares':
      return [
        { id: 'lares-rooms', label: 'Rooms', meta: 'ambientes | layouts | zones', badge: 'tree' },
        { id: 'lares-furniture', label: 'Furniture', meta: 'moveis | familias | blocos', badge: 'catalog' },
        { id: 'lares-cabinetry', label: 'Cabinetry', meta: 'modulos | marcenaria | cozinhas', badge: 'real' },
        { id: 'lares-finishes', label: 'Finishes', meta: 'acabamentos | palettes | materiais', badge: 'spec' },
        { id: 'lares-revision', label: 'Revision context', meta: options.revisionId || 'draft', detail: 'Interiores com closeout e custo por ambiente.', badge: 'manual' },
      ]
    case 'flora':
      return [
        { id: 'flora-zones', label: 'Landscape', meta: 'zonas | canteiros | implantacao', badge: 'tree' },
        { id: 'flora-plants', label: 'Plants', meta: 'arvores | especies | familias', badge: 'catalog' },
        { id: 'flora-hardscape', label: 'Hardscape', meta: 'pisos | decks | mobiliario outdoor', badge: 'real' },
        { id: 'flora-irrigation', label: 'Irrigation', meta: 'gotejo | aspersao | coverage', badge: 'systems' },
        { id: 'flora-revision', label: 'Revision context', meta: options.revisionId || 'draft', detail: 'Paisagismo authoring -> publish -> custo / viewer.', badge: 'manual' },
      ]
    case 'topos':
      return [
        { id: 'topos-terrain', label: 'Terrain', meta: 'SRTM | MDT | patamares | taludes', badge: 'tree' },
        { id: 'topos-context', label: 'Context', meta: 'OSM | satelite | Bing | Google', badge: 'real' },
        { id: 'topos-survey', label: 'Survey', meta: 'north | facade axis | geosession', badge: 'survey' },
        { id: 'topos-cutfill', label: 'Cut-Fill', meta: 'corte | aterro | net volume', badge: 'review' },
        { id: 'topos-solar', label: 'Solar', meta: 'shadow preview | orientation | report', badge: 'study' },
      ]
    case 'naiade':
      return [
        { id: 'naiade-pools', label: 'Pools', meta: 'piscinas | borda infinita | deck', badge: 'tree' },
        { id: 'naiade-spas', label: 'Spas', meta: 'spas | hidros | aquecimento', badge: 'real' },
        { id: 'naiade-water', label: 'Water features', meta: 'lagos | espelhos | cascatas', badge: 'real' },
        { id: 'naiade-waterproofing', label: 'Waterproofing', meta: 'revestimento | impermeabilizacao', badge: 'spec' },
        { id: 'naiade-systems', label: 'Systems', meta: 'bombas | hidraulica | eletrica', badge: 'systems' },
      ]
    case 'stadium':
      return [
        { id: 'stadium-courts', label: 'Courts', meta: 'quadras | campos | marcacoes', badge: 'tree' },
        { id: 'stadium-equipment', label: 'Equipment', meta: 'traves | redes | aparelhos', badge: 'catalog' },
        { id: 'stadium-lighting', label: 'Lighting', meta: 'postes | refletores | night study', badge: 'real' },
        { id: 'stadium-support', label: 'Support zones', meta: 'apoios | sinalizacao | assets', badge: 'review' },
        { id: 'stadium-revision', label: 'Revision context', meta: options.revisionId || 'draft', detail: 'Esportivo com publish manual e closeout.', badge: 'manual' },
      ]
    case 'apolo':
      return [
        { id: 'apolo-roofs', label: 'Solar', meta: 'cobertura | tilt | azimute', badge: 'tree' },
        { id: 'apolo-panels', label: 'Panels', meta: 'paineis | arrays | fixacao', badge: 'catalog' },
        { id: 'apolo-strings', label: 'Strings', meta: 'strings | grouping | topology', badge: 'real' },
        { id: 'apolo-inverters', label: 'Inverters', meta: 'inversores | MPPT | feeders', badge: 'real' },
        { id: 'apolo-yield', label: 'Yield / Cost', meta: 'geracao | payback | Saturno', detail: 'Solar authoring com handoff de custo.', badge: 'closeout' },
      ]
    case 'saturno':
      return [
        { id: 'saturno-snapshots', label: 'Estimate snapshots', meta: 'orcamentos | revisoes | package', badge: 'tree' },
        { id: 'saturno-sinapi', label: 'SINAPI refs', meta: 'UF | mes | composicoes | coverage', badge: 'real' },
        { id: 'saturno-quantities', label: 'Quantities', meta: 'disciplinas | familias | binds', badge: 'cost' },
        { id: 'saturno-scenarios', label: 'Scenarios', meta: 'regional | fallback | alt 01', badge: 'review' },
        { id: 'saturno-closeout', label: 'Closeout', meta: 'report | package | custo hooks', detail: 'Fechamento tecnico-comercial do projeto.', badge: 'manual' },
      ]
    case 'mercurio':
      return [
        { id: 'mercurio-imports', label: 'Imports', meta: 'IFC | DWG | DXF | RVT | SKP', badge: 'tree' },
        { id: 'mercurio-mapping', label: 'Mappings', meta: 'IFC class | bindings | readiness', badge: 'real' },
        { id: 'mercurio-federation', label: 'Federation', meta: 'load | refresh | overlays', badge: 'manual' },
        { id: 'mercurio-manifests', label: 'Export manifests', meta: 'IFC | GLB | provenance', badge: 'handoff' },
        { id: 'mercurio-handoff', label: 'Revision handoff', meta: options.revisionId || 'draft', detail: 'Sem live-sync oculto; handoff sempre explicito.', badge: 'manual' },
      ]
    case 'minerva':
      return [
        { id: 'minerva-review', label: 'Review state', meta: 'issues | warnings | approvals', badge: 'tree' },
        { id: 'minerva-suggestions', label: 'Suggestions', meta: 'acoes | apply | trace', badge: 'real' },
        { id: 'minerva-issues', label: 'Issues', meta: 'alto | medio | baixo | assigned', badge: 'review' },
        { id: 'minerva-actions', label: 'Next actions', meta: 'import | publish | federation guidance', badge: 'ops' },
      ]
    default:
      return [
        { id: `${moduleId}:workspace`, label: 'Workspace', meta: 'surface honesta em SAFE MODE', badge: 'minimal' },
        { id: `${moduleId}:selection`, label: options.selectionLabel || 'Selecao', meta: options.selectionLabel ? 'ativo no viewer' : 'sem foco', badge: options.selectionLabel ? 'ready' : 'pending' },
      ]
  }
}

export const Sidebar: React.FC<SidebarProps> = ({ layoutPreset, onLayoutPresetChange }) => {
  const currentProject = useAppStore((state) => state.currentProject)
  const activeModule = useAppStore((state) => state.activeModule)
  const workspaceViews = useAppStore((state) => state.workspaceViews)
  const activeWorkspaceViewId = useAppStore((state) => state.activeWorkspaceViewId)
  const activeWorkspaceViewKind = useAppStore((state) => state.activeWorkspaceViewKind)
  const activeScaleLabel = useAppStore((state) => state.activeScaleLabel)
  const catalogAuthoringSelection = useAppStore((state) => state.catalogAuthoringSelection)
  const setActiveWorkspaceViewKind = useAppStore((state) => state.setActiveWorkspaceViewKind)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const selectionSummary = useWorkspaceShellStore((state) => state.selectionSummary)
  const activePreset = LAYOUT_PRESETS.find((preset) => preset.id === layoutPreset) || LAYOUT_PRESETS[0]
  const currentPresentation = getModulePresentation(activeModule)
  const activeCanonicalModule = canonicalModuleId(activeModule)
  const catalogArmedForModule =
    catalogAuthoringSelection?.moduleId && canonicalModuleId(catalogAuthoringSelection.moduleId) === activeCanonicalModule
      ? catalogAuthoringSelection
      : null

  const browserSections = React.useMemo<ProjectBrowserSection[]>(() => {
    const workspaceViewItems =
      workspaceViews.length > 0
        ? workspaceViews.map((view) => ({
            id: `view:${view.id}`,
            label: view.name,
            meta: `${view.kind} | ${view.scaleLabel || activeScaleLabel}`,
            iconSrc:
              view.kind === '3d'
                ? '/branding/modules/otimizacao-3d/otimizacao-3d_icon.svg'
                : '/branding/modules/vesta/vesta_icon.svg',
            active: activeWorkspaceViewId === view.id || activeWorkspaceViewKind === view.kind,
            onClick: () => {
              setActiveWorkspaceViewKind(view.kind)
              setViewMode(view.kind === '3d' ? '3d' : '2d')
            },
          }))
        : []

    const contextItems: ProjectBrowserItem[] = [
      {
        id: currentProject ? `project:${currentProject.id}` : 'project:none',
        label: currentProject?.name || 'Projeto local',
        meta: currentProject?.id || 'crie ou abra um projeto',
        detail: `${currentPresentation.publicName} | ${currentPresentation.publicSubtitle}`,
        iconSrc: currentPresentation.brandIconPath,
        onClick: () => switchWorkspaceModule(currentProject ? 'vesta' : 'hub'),
      },
      {
        id: 'context:revision',
        label: 'Revisao ativa',
        meta: currentProject?.revisionId || 'draft',
        detail: 'Publish manual preserva a federacao honesta.',
        badge: currentProject?.revisionId ? 'ready' : 'manual',
      },
      {
        id: 'context:view',
        label: 'Vista e escala',
        meta: `${activeWorkspaceViewKind} | ${activeScaleLabel}`,
        detail: 'Header, browser e palette compartilham o mesmo contexto.',
        badge: 'view',
      },
    ]

    if (selectionSummary?.title) {
      contextItems.push({
        id: 'context:selection',
        label: 'Selecao atual',
        meta: selectionSummary.title,
        detail: selectionSummary.subtitle || 'Properties prontas para editar a selecao.',
        badge: 'edit',
        active: true,
      })
    }

    if (catalogArmedForModule) {
      contextItems.push({
        id: 'context:catalog',
        label: 'Catalog-first armado',
        meta: `${catalogArmedForModule.familyLabel} | ${catalogArmedForModule.typeLabel}`,
        detail: catalogArmedForModule.placementHint || 'Selecione o tipo e continue no canvas.',
        badge: catalogArmedForModule.readyToDraw ? 'ready' : 'catalog',
        active: catalogArmedForModule.readyToDraw,
      })
    }

    return [
      {
        id: 'project-context',
        title: 'Contexto de projeto',
        items: contextItems,
      },
      {
        id: 'views',
        title: 'Views',
        items: workspaceViewItems,
      },
      {
        id: 'module-tree',
        title: `${currentPresentation.publicName} Browser`,
        items: moduleTreeItems(activeCanonicalModule, {
          revisionId: currentProject?.revisionId || '',
          selectionLabel: selectionSummary?.title || null,
          catalogFamily: catalogArmedForModule?.familyLabel || null,
          activeScaleLabel,
        }),
      },
      {
        id: 'publish-flow',
        title: 'Publish / Federation',
        items: [
          {
            id: 'publish:vesta',
            label: 'Publish manual',
            meta: currentProject?.revisionId || 'draft',
            detail: 'Authoring na disciplina -> publish manual -> revisao.',
            iconSrc: getModulePresentation('vesta').brandIconPath,
            active: activeCanonicalModule === 'vesta',
            onClick: () => switchWorkspaceModule('vesta'),
          },
          {
            id: 'publish:mercurio',
            label: 'Mercurio handoff',
            meta: 'import | mapping | export IFC',
            detail: 'Federacao por load/refresh explicitos.',
            iconSrc: getModulePresentation('mercurio').brandIconPath,
            active: activeCanonicalModule === 'mercurio',
            onClick: () => switchWorkspaceModule('mercurio'),
          },
          {
            id: 'publish:saturno',
            label: 'Saturno closeout',
            meta: 'SINAPI | quantities | reports',
            detail: 'Fechamento com custo e classificacao BIM.',
            iconSrc: getModulePresentation('saturno').brandIconPath,
            active: activeCanonicalModule === 'saturno',
            onClick: () => switchWorkspaceModule('saturno'),
          },
          {
            id: 'publish:minerva',
            label: 'Minerva guidance',
            meta: 'review | issues | next actions',
            detail: 'Copiloto operacional sem prometer live authority.',
            iconSrc: getModulePresentation('minerva').brandIconPath,
            active: activeCanonicalModule === 'minerva',
            onClick: () => switchWorkspaceModule('minerva'),
          },
        ],
      },
      {
        id: 'active-suite',
        title: 'Suite ativa',
        items: activePreset.modules.map((moduleId) => {
          const presentation = getModulePresentation(moduleId)
          return {
            id: `suite:${moduleId}`,
            label: presentation.publicName,
            meta: presentation.publicSubtitle,
            detail: presentation.description,
            iconSrc: presentation.brandIconPath,
            active: canonicalModuleId(activeModule) === canonicalModuleId(moduleId),
            onClick: () => switchWorkspaceModule(moduleId),
          }
        }),
      },
    ]
  }, [
    activeCanonicalModule,
    activeModule,
    activePreset.modules,
    activeScaleLabel,
    activeWorkspaceViewId,
    activeWorkspaceViewKind,
    catalogArmedForModule,
    currentPresentation,
    currentProject,
    selectionSummary,
    setActiveWorkspaceViewKind,
    setViewMode,
    workspaceViews,
  ])

  return (
    <aside className="flex w-[294px] flex-col border-r border-slate-200 bg-white shadow-sm xl:w-[308px]" data-testid="workspace-browser">
      <div className="border-b border-slate-200 px-4 py-4">
        <div className="flex items-center gap-2">
          <div className="rounded-xl bg-slate-900 p-2 text-white">
            <Layers3 className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-slate-950">Project Browser</h2>
            <p className="text-xs text-slate-500">
              Projeto, vistas, arvores disciplinares e handoff manual.
            </p>
          </div>
        </div>
      </div>

      <div className="border-b border-slate-200 px-4 py-4">
        <div className="mb-2 flex items-center justify-between">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Layout preset
            </div>
            <div className="text-sm font-semibold text-slate-900">{activePreset.label}</div>
          </div>
          <div className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
            {activePreset.modules.length} modulos
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {LAYOUT_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                preset.id === layoutPreset
                  ? 'border-slate-900 bg-slate-900 text-white'
                  : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300'
              }`}
              onClick={() => onLayoutPresetChange(preset.id)}
              title={preset.description}
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto p-3">
        <ProjectBrowser
          title={currentProject?.name || currentPresentation.publicName}
          subtitle={
            currentProject?.id
              ? `Projeto ${currentProject.id} | browser-first workstation`
              : 'Projeto > views > module tree > publish / federation'
          }
          sections={browserSections}
          className="border-none bg-transparent p-0 shadow-none"
        />
      </div>

      <div className="border-t border-slate-200 p-4">
        <div
          className="rounded-lg border border-slate-200 bg-slate-50 p-4"
          data-legacy-contract={legacyDisciplineContractMarkers.map((item) => `${item.id}:${item.name}`).join('|')}
        >
          <div className="mb-2 flex items-center gap-2">
            <PackageOpen className="h-4 w-4 text-slate-600" />
            <div className="text-sm font-semibold text-slate-900">Estado do workstation</div>
          </div>
          <div className="text-xs text-slate-600">
            Fluxo: <span className="font-medium text-slate-900">Projeto {'->'} disciplina {'->'} publish manual {'->'} Mercurio / Saturno</span>
          </div>
          <div className="mt-2 text-xs text-slate-600">
            Preset: <span className="font-medium text-slate-900">{activePreset.label}</span> | ativo:{' '}
            <span className="font-medium text-slate-900">{currentPresentation.publicName}</span>
          </div>
          <div className="mt-2 text-xs text-slate-600">
            Sessao: <span className="font-medium text-slate-900">{currentProject?.id || 'sem projeto ativo'}</span>
          </div>
          <div className="mt-2 text-xs text-slate-600">
            Escala: <span className="font-medium text-slate-900">{activeScaleLabel}</span> | vista:{' '}
            <span className="font-medium text-slate-900">{activeWorkspaceViewKind}</span>
          </div>
        </div>
      </div>
    </aside>
  )
}
