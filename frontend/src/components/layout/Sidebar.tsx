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
import { t, useI18nTick } from '@/i18n/LanguageSelector'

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
      badge: t('aurion.badge_active'),
      active: Boolean(options.selectionLabel || options.catalogFamily),
    })
  }

  switch (moduleId) {
    case 'vesta': {
      const items: ProjectBrowserItem[] = [
        { id: 'vesta-levels', label: t('aurion.tree_levels'), meta: t('aurion.tree_meta_levels'), badge: t('aurion.badge_tree') },
        { id: 'vesta-families', label: t('aurion.tree_families'), meta: t('aurion.tree_meta_families'), badge: t('aurion.badge_catalog') },
        { id: 'vesta-envelope', label: t('aurion.tree_envelope'), meta: t('aurion.tree_meta_envelope'), badge: t('aurion.badge_model') },
        { id: 'vesta-revisions', label: t('aurion.tree_revisions'), meta: options.revisionId || t('aurion.badge_draft'), detail: t('aurion.publish_before_handoff'), badge: t('aurion.badge_manual') },
      ]
      if (options.catalogFamily || options.selectionLabel) {
        pushSelection(
          items,
          options.catalogFamily || options.selectionLabel || t('aurion.sidebar_canonical_wall'),
          options.catalogFamily ? t('aurion.sidebar_family_type_armed') : 'selecao ativa',
          'Catalog-first authoring e edicao parametricamente rastreavel.'
        )
      }
      return items
    }
    case 'vulcano':
      return [
        { id: 'vulcano-grids', label: t('aurion.tree_grids'), meta: t('aurion.tree_meta_grids'), badge: t('aurion.badge_tree') },
        { id: 'vulcano-columns', label: t('aurion.tree_columns'), meta: t('aurion.tree_meta_columns'), badge: t('aurion.badge_real') },
        { id: 'vulcano-beams', label: t('aurion.tree_beams'), meta: t('aurion.tree_meta_beams'), badge: t('aurion.badge_real') },
        { id: 'vulcano-foundations', label: t('aurion.tree_foundations'), meta: t('aurion.tree_meta_foundations'), badge: t('aurion.badge_real') },
        { id: 'vulcano-review', label: t('aurion.tree_review'), meta: t('aurion.tree_meta_review'), detail: t('aurion.tree_scale_template', undefined, { scale: options.activeScaleLabel }), badge: t('aurion.badge_review') },
      ]
    case 'jupiter':
      return [
        { id: 'jupiter-circuits', label: t('aurion.tree_circuits'), meta: t('aurion.tree_meta_circuits'), badge: t('aurion.badge_tree') },
        { id: 'jupiter-devices', label: t('aurion.tree_devices'), meta: t('aurion.tree_meta_devices'), badge: t('aurion.badge_real') },
        { id: 'jupiter-panels', label: t('aurion.tree_panels'), meta: t('aurion.tree_meta_panels'), badge: t('aurion.badge_real') },
        { id: 'jupiter-conduits', label: t('aurion.tree_conduits'), meta: t('aurion.tree_meta_conduits'), badge: t('aurion.badge_route') },
        { id: 'jupiter-revision', label: t('aurion.tree_revision_context'), meta: options.revisionId || t('aurion.badge_draft'), detail: t('aurion.tree_detail_jupiter_rev'), badge: t('aurion.badge_manual') },
      ]
    case 'netuno':
      return [
        { id: 'netuno-networks', label: t('aurion.tree_networks'), meta: t('aurion.tree_meta_networks'), badge: t('aurion.badge_tree') },
        { id: 'netuno-pipes', label: t('aurion.tree_pipes'), meta: t('aurion.tree_meta_pipes'), badge: t('aurion.badge_real') },
        { id: 'netuno-fixtures', label: t('aurion.tree_fixtures'), meta: t('aurion.tree_meta_fixtures'), badge: t('aurion.badge_real') },
        { id: 'netuno-risers', label: t('aurion.tree_vertical_logic'), meta: t('aurion.tree_meta_risers'), badge: t('aurion.badge_review') },
        { id: 'netuno-revision', label: t('aurion.tree_revision_context'), meta: options.revisionId || t('aurion.badge_draft'), detail: t('aurion.tree_detail_netuno_rev'), badge: t('aurion.badge_manual') },
      ]
    case 'lares':
      return [
        { id: 'lares-rooms', label: t('aurion.tree_rooms'), meta: t('aurion.tree_meta_rooms'), badge: t('aurion.badge_tree') },
        { id: 'lares-furniture', label: t('aurion.tree_furniture'), meta: t('aurion.tree_meta_furniture'), badge: t('aurion.badge_catalog') },
        { id: 'lares-cabinetry', label: t('aurion.tree_cabinetry'), meta: t('aurion.tree_meta_cabinetry'), badge: t('aurion.badge_real') },
        { id: 'lares-finishes', label: t('aurion.tree_finishes'), meta: t('aurion.tree_meta_finishes'), badge: t('aurion.badge_spec') },
        { id: 'lares-revision', label: t('aurion.tree_revision_context'), meta: options.revisionId || t('aurion.badge_draft'), detail: t('aurion.tree_detail_lares_rev'), badge: t('aurion.badge_manual') },
      ]
    case 'flora':
      return [
        { id: 'flora-zones', label: t('aurion.tree_landscape'), meta: t('aurion.tree_meta_landscape'), badge: t('aurion.badge_tree') },
        { id: 'flora-plants', label: t('aurion.tree_plants'), meta: t('aurion.tree_meta_plants'), badge: t('aurion.badge_catalog') },
        { id: 'flora-hardscape', label: t('aurion.tree_hardscape'), meta: t('aurion.tree_meta_hardscape'), badge: t('aurion.badge_real') },
        { id: 'flora-irrigation', label: t('aurion.tree_irrigation'), meta: t('aurion.tree_meta_irrigation'), badge: t('aurion.badge_systems') },
        { id: 'flora-revision', label: t('aurion.tree_revision_context'), meta: options.revisionId || t('aurion.badge_draft'), detail: t('aurion.tree_detail_flora_rev'), badge: t('aurion.badge_manual') },
      ]
    case 'topos':
      return [
        { id: 'topos-terrain', label: t('aurion.tree_terrain'), meta: t('aurion.tree_meta_terrain'), badge: t('aurion.badge_tree') },
        { id: 'topos-context', label: t('aurion.tree_context'), meta: t('aurion.tree_meta_context'), badge: t('aurion.badge_real') },
        { id: 'topos-survey', label: t('aurion.tree_survey'), meta: t('aurion.tree_meta_survey'), badge: t('aurion.badge_survey') },
        { id: 'topos-cutfill', label: t('aurion.tree_cut_fill'), meta: t('aurion.tree_meta_cutfill'), badge: t('aurion.badge_review') },
        { id: 'topos-solar', label: t('aurion.tree_solar'), meta: t('aurion.tree_meta_solar_topos'), badge: t('aurion.badge_study') },
      ]
    case 'naiade':
      return [
        { id: 'naiade-pools', label: t('aurion.tree_pools'), meta: t('aurion.tree_meta_pools'), badge: t('aurion.badge_tree') },
        { id: 'naiade-spas', label: t('aurion.tree_spas'), meta: t('aurion.tree_meta_spas'), badge: t('aurion.badge_real') },
        { id: 'naiade-water', label: t('aurion.tree_water_features'), meta: t('aurion.tree_meta_water'), badge: t('aurion.badge_real') },
        { id: 'naiade-waterproofing', label: t('aurion.tree_waterproofing'), meta: t('aurion.tree_meta_waterproofing'), badge: t('aurion.badge_spec') },
        { id: 'naiade-systems', label: t('aurion.tree_systems'), meta: t('aurion.tree_meta_pool_systems'), badge: t('aurion.badge_systems') },
      ]
    case 'stadium':
      return [
        { id: 'stadium-courts', label: t('aurion.tree_courts'), meta: t('aurion.tree_meta_courts'), badge: t('aurion.badge_tree') },
        { id: 'stadium-equipment', label: t('aurion.tree_equipment'), meta: t('aurion.tree_meta_equipment'), badge: t('aurion.badge_catalog') },
        { id: 'stadium-lighting', label: t('aurion.tree_lighting'), meta: t('aurion.tree_meta_lighting'), badge: t('aurion.badge_real') },
        { id: 'stadium-support', label: t('aurion.tree_support_zones'), meta: t('aurion.tree_meta_support'), badge: t('aurion.badge_review') },
        { id: 'stadium-revision', label: t('aurion.tree_revision_context'), meta: options.revisionId || t('aurion.badge_draft'), detail: t('aurion.tree_detail_stadium_rev'), badge: t('aurion.badge_manual') },
      ]
    case 'apolo':
      return [
        { id: 'apolo-roofs', label: t('aurion.tree_solar'), meta: t('aurion.tree_meta_apolo_roofs'), badge: t('aurion.badge_tree') },
        { id: 'apolo-panels', label: t('aurion.tree_panels'), meta: t('aurion.tree_meta_apolo_panels'), badge: t('aurion.badge_catalog') },
        { id: 'apolo-strings', label: t('aurion.tree_strings'), meta: t('aurion.tree_meta_apolo_strings'), badge: t('aurion.badge_real') },
        { id: 'apolo-inverters', label: t('aurion.tree_inverters'), meta: t('aurion.tree_meta_inverters'), badge: t('aurion.badge_real') },
        { id: 'apolo-yield', label: t('aurion.tree_yield_cost'), meta: t('aurion.tree_meta_yield'), detail: t('aurion.tree_detail_apolo_yield'), badge: t('aurion.badge_closeout') },
      ]
    case 'saturno':
      return [
        { id: 'saturno-snapshots', label: t('aurion.tree_estimate_snapshots'), meta: t('aurion.tree_meta_snapshots'), badge: t('aurion.badge_tree') },
        { id: 'saturno-sinapi', label: t('aurion.tree_sinapi_refs'), meta: t('aurion.tree_meta_sinapi'), badge: t('aurion.badge_real') },
        { id: 'saturno-quantities', label: t('aurion.tree_quantities'), meta: t('aurion.tree_meta_quantities'), badge: t('aurion.badge_cost') },
        { id: 'saturno-scenarios', label: t('aurion.tree_scenarios'), meta: t('aurion.tree_meta_scenarios'), badge: t('aurion.badge_review') },
        { id: 'saturno-closeout', label: t('aurion.tree_closeout'), meta: t('aurion.tree_meta_closeout'), detail: t('aurion.tree_detail_saturno_closeout'), badge: t('aurion.badge_manual') },
      ]
    case 'mercurio':
      return [
        { id: 'mercurio-imports', label: t('aurion.tree_imports'), meta: t('aurion.tree_meta_imports'), badge: t('aurion.badge_tree') },
        { id: 'mercurio-mapping', label: t('aurion.tree_mappings'), meta: t('aurion.tree_meta_mappings'), badge: t('aurion.badge_real') },
        { id: 'mercurio-federation', label: t('aurion.tree_federation'), meta: t('aurion.tree_meta_federation'), badge: t('aurion.badge_manual') },
        { id: 'mercurio-manifests', label: t('aurion.tree_export_manifests'), meta: t('aurion.tree_meta_manifests'), badge: t('aurion.badge_handoff') },
        { id: 'mercurio-handoff', label: t('aurion.tree_revision_handoff'), meta: options.revisionId || t('aurion.badge_draft'), detail: t('aurion.tree_detail_mercurio_handoff'), badge: t('aurion.badge_manual') },
      ]
    case 'minerva':
      return [
        { id: 'minerva-review', label: t('aurion.tree_review_state'), meta: t('aurion.tree_meta_review_state'), badge: t('aurion.badge_tree') },
        { id: 'minerva-suggestions', label: t('aurion.tree_suggestions'), meta: t('aurion.tree_meta_suggestions'), badge: t('aurion.badge_real') },
        { id: 'minerva-issues', label: t('aurion.tree_issues'), meta: t('aurion.tree_meta_issues'), badge: t('aurion.badge_review') },
        { id: 'minerva-actions', label: t('aurion.tree_next_actions'), meta: t('aurion.tree_meta_next_actions'), badge: t('aurion.badge_ops') },
      ]
    default:
      return [
        { id: `${moduleId}:workspace`, label: t('aurion.workspace'), meta: t('aurion.sidebar_safe_mode_surface'), badge: t('aurion.badge_minimal') },
        { id: `${moduleId}:selection`, label: options.selectionLabel || t('aurion.sidebar_selection'), meta: options.selectionLabel ? t('aurion.active_in_viewer') : t('aurion.no_focus'), badge: options.selectionLabel ? t('aurion.badge_ready') : t('aurion.badge_pending') },
      ]
  }
}

export const Sidebar: React.FC<SidebarProps> = ({ layoutPreset, onLayoutPresetChange }) => {
  const i18nTick = useI18nTick() // re-render/rebuild ao trocar idioma/país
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
        label: currentProject?.name || t('aurion.local_project'),
        meta: currentProject?.id || t('aurion.create_or_open_project'),
        detail: `${currentPresentation.publicName} | ${currentPresentation.publicSubtitle}`,
        iconSrc: currentPresentation.brandIconPath,
        onClick: () => switchWorkspaceModule(currentProject ? 'vesta' : 'hub'),
      },
      {
        id: 'context:revision',
        label: t('aurion.sidebar_active_revision'),
        meta: currentProject?.revisionId || t('aurion.badge_draft'),
        detail: t('aurion.sidebar_detail_revision'),
        badge: currentProject?.revisionId ? t('aurion.badge_ready') : t('aurion.badge_manual'),
      },
      {
        id: 'context:view',
        label: t('aurion.view_scale'),
        meta: `${activeWorkspaceViewKind} | ${activeScaleLabel}`,
        detail: t('aurion.sidebar_detail_view'),
        badge: t('aurion.badge_view'),
      },
    ]

    if (selectionSummary?.title) {
      contextItems.push({
        id: 'context:selection',
        label: t('aurion.sidebar_current_selection'),
        meta: selectionSummary.title,
        detail: selectionSummary.subtitle || t('aurion.sidebar_detail_selection'),
        badge: t('aurion.badge_edit'),
        active: true,
      })
    }

    if (catalogArmedForModule) {
      contextItems.push({
        id: 'context:catalog',
        label: t('aurion.sidebar_catalog_first_armed'),
        meta: `${catalogArmedForModule.familyLabel} | ${catalogArmedForModule.typeLabel}`,
        detail: catalogArmedForModule.placementHint || t('aurion.select_type_hint'),
        badge: catalogArmedForModule.readyToDraw ? t('aurion.badge_ready') : t('aurion.badge_catalog'),
        active: catalogArmedForModule.readyToDraw,
      })
    }

    return [
      {
        id: 'project-context',
        title: t('aurion.project_context'),
        items: contextItems,
      },
      {
        id: 'views',
        title: t('aurion.sidebar_views'),
        items: workspaceViewItems,
      },
      {
        id: 'module-tree',
        title: t('aurion.sidebar_module_browser_template', undefined, { name: currentPresentation.publicName }),
        items: moduleTreeItems(activeCanonicalModule, {
          revisionId: currentProject?.revisionId || '',
          selectionLabel: selectionSummary?.title || null,
          catalogFamily: catalogArmedForModule?.familyLabel || null,
          activeScaleLabel,
        }),
      },
      {
        id: 'publish-flow',
        title: t('aurion.sidebar_publish_federation'),
        items: [
          {
            id: 'publish:vesta',
            label: t('aurion.manual_publish'),
            meta: currentProject?.revisionId || t('aurion.badge_draft'),
            detail: t('aurion.sidebar_detail_publish_vesta'),
            iconSrc: getModulePresentation('vesta').brandIconPath,
            active: activeCanonicalModule === 'vesta',
            onClick: () => switchWorkspaceModule('vesta'),
          },
          {
            id: 'publish:mercurio',
            label: t('aurion.sidebar_mercurio_handoff'),
            meta: t('aurion.sidebar_meta_mercurio'),
            detail: t('aurion.sidebar_detail_publish_mercurio'),
            iconSrc: getModulePresentation('mercurio').brandIconPath,
            active: activeCanonicalModule === 'mercurio',
            onClick: () => switchWorkspaceModule('mercurio'),
          },
          {
            id: 'publish:saturno',
            label: t('aurion.sidebar_saturno_closeout'),
            meta: t('aurion.sidebar_meta_saturno'),
            detail: t('aurion.sidebar_detail_publish_saturno'),
            iconSrc: getModulePresentation('saturno').brandIconPath,
            active: activeCanonicalModule === 'saturno',
            onClick: () => switchWorkspaceModule('saturno'),
          },
          {
            id: 'publish:minerva',
            label: t('aurion.sidebar_minerva_guidance'),
            meta: t('aurion.sidebar_meta_minerva'),
            detail: t('aurion.copilot_no_live_authority'),
            iconSrc: getModulePresentation('minerva').brandIconPath,
            active: activeCanonicalModule === 'minerva',
            onClick: () => switchWorkspaceModule('minerva'),
          },
        ],
      },
      {
        id: 'active-suite',
        title: t('aurion.active_suite'),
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
    i18nTick,
  ])

  return (
    <aside className="flex w-[294px] flex-col border-r border-slate-200 bg-white shadow-sm xl:w-[308px]" data-testid="workspace-browser">
      <div className="border-b border-slate-200 px-4 py-4">
        <div className="flex items-center gap-2">
          <div className="rounded-xl bg-slate-900 p-2 text-white">
            <Layers3 className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-slate-950">{t('aurion.sidebar_project_browser')}</h2>
            <p className="text-xs text-slate-500">
              {t('aurion.sidebar_project_browser_desc')}
            </p>
          </div>
        </div>
      </div>

      <div className="border-b border-slate-200 px-4 py-4">
        <div className="mb-2 flex items-center justify-between">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              {t('aurion.sidebar_layout_preset')}
            </div>
            <div className="text-sm font-semibold text-slate-900">{activePreset.label}</div>
          </div>
          <div className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
            {t('aurion.sidebar_modules_count_template', undefined, { count: activePreset.modules.length })}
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
              ? t('aurion.sidebar_project_workstation_template', undefined, { id: currentProject.id })
              : t('aurion.sidebar_browser_subtitle_empty')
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
            <div className="text-sm font-semibold text-slate-900">{t('aurion.sidebar_workstation_state')}</div>
          </div>
          <div className="text-xs text-slate-600">
            {t('aurion.sidebar_flow_label')} <span className="font-medium text-slate-900">{t('aurion.sidebar_flow_template', undefined, { arrow: '->' })}</span>
          </div>
          <div className="mt-2 text-xs text-slate-600">
            {t('aurion.sidebar_preset_active_template', undefined, { preset: activePreset.label, name: currentPresentation.publicName })}
          </div>
          <div className="mt-2 text-xs text-slate-600">
            Sessao: <span className="font-medium text-slate-900">{currentProject?.id || t('aurion.no_active_project')}</span>
          </div>
          <div className="mt-2 text-xs text-slate-600">
            {t('aurion.sidebar_scale_view_template', undefined, { scale: activeScaleLabel, view: activeWorkspaceViewKind })}
          </div>
        </div>
      </div>
    </aside>
  )
}
