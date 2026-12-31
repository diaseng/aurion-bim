import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import {
  apoloAPI,
  type SolarEfficiencyResponse,
  type SolarGenerationResponse,
  type SolarInverter,
  type SolarPanel,
  type SolarSystem,
  type SolarTopologyResponse,
} from '@/api/apolo'
import { BIMViewer } from '@/components/viewer'
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '@/components/ui'
import { ElementInspectorPanel } from '@/modules/viewer/ElementInspectorPanel'
import { DisciplineBrowserPanel } from './shared/DisciplineBrowserPanel'
import { buildApoloBrowserSections } from './shared/disciplineBrowserBuilders'
import { buildApoloViewerScene } from './shared/environmentScene'

type BusyAction =
  | ''
  | 'systems'
  | 'create-system'
  | 'update-system'
  | 'panel'
  | 'inverter'
  | 'efficiency'
  | 'simulation'

const DEFAULT_SYSTEM_FORM = {
  id: '',
  name: '',
  roof_area_m2: '120',
  reference_module: 'vesta',
  roof_face_id: 'roof_main',
  roof_tilt_deg: '18',
  roof_azimuth_deg: '180',
  budget_phase: 'schematic',
}

const DEFAULT_PANEL_FORM = {
  id: '',
  type: 'monocrystalline',
  power_watts: '550',
  efficiency: '0.22',
  width: '1.13',
  height: '2.28',
  thickness: '0.04',
  tilt_angle: '18',
  azimuth_angle: '180',
  position_x: '0',
  position_y: '0',
  position_z: '0.12',
  string_id: '',
  row_index: '',
  column_index: '',
  roof_face_id: 'roof_main',
  support_profile: 'aluminum_rail',
}

const DEFAULT_INVERTER_FORM = {
  id: '',
  type: 'string',
  power_rating_kw: '8',
  efficiency: '0.97',
  mppt_channels: '2',
  group_id: '',
  input_string_ids: '',
  position_x: '-1.8',
  position_y: '0',
  position_z: '1.1',
}

const DEFAULT_EFFICIENCY_FORM = {
  solar_irradiance_factor: '1.0',
}

const DEFAULT_SIMULATION_FORM = {
  annual_sunlight_hours: '1600',
  system_efficiency: '0.85',
  annual_degradation: '0.005',
}

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function formatNumber(value: number | null | undefined, suffix = ''): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return 'n/a'
  }
  return `${value.toFixed(3)}${suffix}`
}

function makeAutoId(prefix: string): string {
  return `${prefix}_${Date.now().toString(36).toUpperCase()}`
}

function asRecord(value: unknown): Record<string, any> {
  return value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, any>) : {}
}

function parseCsvList(value: string): string[] {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

export const ApoloModule: React.FC = () => {
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const [systems, setSystems] = React.useState<SolarSystem[]>([])
  const [selectedSystemId, setSelectedSystemId] = React.useState('')
  const [selectedSystem, setSelectedSystem] = React.useState<SolarSystem | null>(null)
  const [panels, setPanels] = React.useState<SolarPanel[]>([])
  const [inverters, setInverters] = React.useState<SolarInverter[]>([])
  const [topology, setTopology] = React.useState<SolarTopologyResponse | null>(null)
  const [efficiency, setEfficiency] = React.useState<SolarEfficiencyResponse | null>(null)
  const [simulation, setSimulation] = React.useState<SolarGenerationResponse | null>(null)
  const [systemForm, setSystemForm] = React.useState(DEFAULT_SYSTEM_FORM)
  const [panelForm, setPanelForm] = React.useState(DEFAULT_PANEL_FORM)
  const [inverterForm, setInverterForm] = React.useState(DEFAULT_INVERTER_FORM)
  const [efficiencyForm, setEfficiencyForm] = React.useState(DEFAULT_EFFICIENCY_FORM)
  const [simulationForm, setSimulationForm] = React.useState(DEFAULT_SIMULATION_FORM)
  const [busyAction, setBusyAction] = React.useState<BusyAction>('')
  const [statusMessage, setStatusMessage] = React.useState(
    t('aurion.apolo_create_a_solar_system_to_insert_panels_strings')
  )
  const [errorMessage, setErrorMessage] = React.useState('')
  const [selectedViewerElement, setSelectedViewerElement] = React.useState<any | null>(null)
  const [, startTransition] = React.useTransition()

  const viewerScene = React.useMemo(
    () => buildApoloViewerScene(selectedSystem, panels, inverters),
    [selectedSystem, panels, inverters]
  )
  const deferredViewerScene = React.useDeferredValue(viewerScene)
  const viewerElements = React.useMemo(
    () => (Array.isArray(viewerScene.elements) ? viewerScene.elements : []),
    [viewerScene]
  )
  const browserSections = React.useMemo(
    () =>
      buildApoloBrowserSections({
        systems,
        selectedSystem,
        panels,
        inverters,
        efficiency,
        simulation,
        topology,
      }),
    [efficiency, inverters, panels, selectedSystem, simulation, systems, topology, i18nTick]
  )

  const loadSystemDetails = React.useCallback(async (systemId: string) => {
    if (!systemId) {
      setSelectedSystem(null)
      setPanels([])
      setInverters([])
      setTopology(null)
      return
    }

    const [systemResponse, panelsResponse, invertersResponse, topologyResponse] = await Promise.all([
      apoloAPI.getSystem(systemId),
      apoloAPI.listPanels(systemId),
      apoloAPI.listInverters(systemId),
      apoloAPI.getTopology(systemId),
    ])

    if (systemResponse.error) {
      setErrorMessage(systemResponse.error)
      return
    }

    const detailError = panelsResponse.error || invertersResponse.error || topologyResponse.error
    if (detailError) {
      setErrorMessage(detailError)
    }

    startTransition(() => {
      setSelectedSystem(systemResponse.data ?? null)
      setPanels(panelsResponse.data?.panels ?? [])
      setInverters(invertersResponse.data?.inverters ?? [])
      setTopology(topologyResponse.data ?? null)
    })

    if (!detailError) {
      setErrorMessage('')
    }
  }, [])

  const loadSystems = React.useCallback(
    async (preferredSystemId?: string) => {
      setBusyAction('systems')
      setErrorMessage('')

      const response = await apoloAPI.listSystems()
      setBusyAction('')

      if (response.error) {
        setErrorMessage(response.error)
        return
      }

      const nextSystems = response.data?.solar_systems ?? []
      setSystems(nextSystems)

      const nextSystemId =
        preferredSystemId ||
        (nextSystems.some((system) => system.id === selectedSystemId) ? selectedSystemId : nextSystems[0]?.id || '')
      setSelectedSystemId(nextSystemId)

      if (!nextSystemId) {
        setSelectedSystem(null)
        setPanels([])
        setInverters([])
        setTopology(null)
      }
    },
    [selectedSystemId]
  )

  React.useEffect(() => {
    void loadSystems()
  }, [loadSystems])

  React.useEffect(() => {
    void loadSystemDetails(selectedSystemId)
  }, [loadSystemDetails, selectedSystemId])

  React.useEffect(() => {
    if (!selectedViewerElement?.id) {
      return
    }
    const matched = viewerElements.find((element) => String(element?.id || '') === String(selectedViewerElement.id))
    if (!matched) {
      setSelectedViewerElement(null)
      return
    }
    if (matched !== selectedViewerElement) {
      setSelectedViewerElement(matched)
    }
  }, [selectedViewerElement, viewerElements])

  const handleViewerSelect = React.useCallback((element: any | null) => {
    setSelectedViewerElement(element)
    if (!element) {
      return
    }

    const properties = asRecord(element?.properties)
    const alignmentContext = asRecord(properties.alignment_context)
    const costLink = asRecord(properties.cost_link)
    const dimensions = asRecord(properties.dimensions)
    const position = asRecord(properties.position)
    const elementType = String(element?.type || '')

    if (elementType === 'solar-roof') {
      setSystemForm((current) => ({
        ...current,
        id: String(properties.system_id || properties.id || current.id || selectedSystemId),
        name: String(properties.name || current.name || ''),
        roof_area_m2: String(properties.roof_area_m2 ?? current.roof_area_m2),
        reference_module: String(alignmentContext.reference_module || current.reference_module || 'vesta'),
        roof_face_id: String(alignmentContext.roof_face_id || current.roof_face_id || 'roof_main'),
        roof_tilt_deg: String(alignmentContext.roof_tilt_deg ?? current.roof_tilt_deg),
        roof_azimuth_deg: String(alignmentContext.roof_azimuth_deg ?? current.roof_azimuth_deg),
        budget_phase: String(costLink.phase || current.budget_phase || 'schematic'),
      }))
      setStatusMessage(t('aurion.apolo_active_roof_loaded_into_the_system_form'))
      return
    }

    if (elementType === 'solar-panel') {
      setPanelForm((current) => ({
        ...current,
        id: String(properties.id || current.id || ''),
        type: String(properties.type || current.type || 'monocrystalline'),
        power_watts: String(properties.power_watts ?? current.power_watts),
        efficiency: String(properties.efficiency ?? current.efficiency),
        width: String(dimensions.width ?? current.width),
        height: String(dimensions.height ?? current.height),
        thickness: String(dimensions.thickness ?? current.thickness),
        tilt_angle: String(properties.tilt_angle ?? current.tilt_angle),
        azimuth_angle: String(properties.azimuth_angle ?? current.azimuth_angle),
        position_x: String(position.x ?? current.position_x),
        position_y: String(position.y ?? current.position_y),
        position_z: String(position.z ?? current.position_z),
        string_id: String(properties.string_id || current.string_id || ''),
        row_index: String(properties.row_index ?? current.row_index),
        column_index: String(properties.column_index ?? current.column_index),
        roof_face_id: String(properties.roof_face_id || current.roof_face_id || 'roof_main'),
        support_profile: String(properties.support_profile || current.support_profile || 'aluminum_rail'),
      }))
      setStatusMessage(t('aurion.apolo_selected_panel_loaded_into_the_contextual_form'))
      return
    }

    if (elementType === 'solar-inverter') {
      setInverterForm((current) => ({
        ...current,
        id: String(properties.id || current.id || ''),
        type: String(properties.type || current.type || 'string'),
        power_rating_kw: String(properties.power_rating_kw ?? current.power_rating_kw),
        efficiency: String(properties.efficiency ?? current.efficiency),
        mppt_channels: String(properties.mppt_channels ?? current.mppt_channels),
        group_id: String(properties.group_id || current.group_id || ''),
        input_string_ids: Array.isArray(properties.input_string_ids)
          ? properties.input_string_ids.join(', ')
          : current.input_string_ids,
        position_x: String(position.x ?? current.position_x),
        position_y: String(position.y ?? current.position_y),
        position_z: String(position.z ?? current.position_z),
      }))
      setStatusMessage(t('aurion.apolo_selected_inverter_loaded_into_the_contextual_form'))
    }
  }, [selectedSystemId])

  const handleBrowserSelect = React.useCallback((item: { elementId?: string }) => {
    if (!item.elementId) {
      return
    }
    const matched = viewerElements.find((element) => String(element?.id || '') === String(item.elementId))
    if (matched) {
      handleViewerSelect(matched)
    }
  }, [handleViewerSelect, viewerElements])

  const handleCreateSystem = async () => {
    setBusyAction('create-system')
    setErrorMessage('')

    const systemId = systemForm.id.trim() || makeAutoId('SOLAR')
    const referenceModule = systemForm.reference_module.trim() || 'vesta'
    const payload: SolarSystem = {
      id: systemId,
      name: systemForm.name.trim() || `Sistema ${systemId}`,
      panels: [],
      inverters: [],
      total_capacity_kw: 0,
      roof_area_m2: safeNumber(systemForm.roof_area_m2, 120),
      estimated_generation_kwh_year: 0,
      created_at: new Date().toISOString(),
      alignment_context: {
        reference_module: referenceModule,
        roof_face_id: systemForm.roof_face_id.trim() || 'roof_main',
        roof_tilt_deg: safeNumber(systemForm.roof_tilt_deg, 18),
        roof_azimuth_deg: safeNumber(systemForm.roof_azimuth_deg, 180),
      },
      cost_link: {
        scope: 'saturno',
        budget_group: 'solar_pv',
        phase: systemForm.budget_phase.trim() || 'schematic',
        source_modules: ['topos', referenceModule, 'apolo', 'saturno'],
      },
      topology_notes: ['basic_string_topology', 'saturno_ready'],
    }

    const response = await apoloAPI.createSystem(payload)
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setSystemForm(DEFAULT_SYSTEM_FORM)
    setEfficiency(null)
    setSimulation(null)
    setTopology(null)
    setStatusMessage(t('aurion.apolo_solar_system_created_with_canonical_roof_alignment_and'))
    await loadSystems(systemId)
  }

  const handleUpdateSystem = async () => {
    if (!selectedSystemId) {
      setErrorMessage(t('aurion.apolo_select_a_solar_system_before_updating_the_main'))
      return
    }

    setBusyAction('update-system')
    setErrorMessage('')

    const referenceModule = systemForm.reference_module.trim() || 'vesta'
    const response = await apoloAPI.updateSystem(selectedSystemId, {
      name: systemForm.name.trim() || `Sistema ${selectedSystemId}`,
      roof_area_m2: safeNumber(systemForm.roof_area_m2, 120),
      alignment_context: {
        reference_module: referenceModule,
        roof_face_id: systemForm.roof_face_id.trim() || 'roof_main',
        roof_tilt_deg: safeNumber(systemForm.roof_tilt_deg, 18),
        roof_azimuth_deg: safeNumber(systemForm.roof_azimuth_deg, 180),
      },
      cost_link: {
        scope: 'saturno',
        budget_group: 'solar_pv',
        phase: systemForm.budget_phase.trim() || 'schematic',
        source_modules: ['topos', referenceModule, 'apolo', 'saturno'],
      },
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setStatusMessage(t('aurion.apolo_solar_system_updated_with_alignment_basic_topology_and'))
    await loadSystems(selectedSystemId)
    await loadSystemDetails(selectedSystemId)
  }

  const handleAddPanel = async () => {
    if (!selectedSystemId) {
      setErrorMessage(t('aurion.apolo_select_a_solar_system_before_inserting_panels'))
      return
    }

    setBusyAction('panel')
    setErrorMessage('')

    const payload: SolarPanel = {
      id: panelForm.id.trim() || makeAutoId('PANEL'),
      type: panelForm.type.trim() || 'monocrystalline',
      power_watts: safeNumber(panelForm.power_watts, 550),
      efficiency: safeNumber(panelForm.efficiency, 0.22),
      dimensions: {
        width: safeNumber(panelForm.width, 1.13),
        height: safeNumber(panelForm.height, 2.28),
        thickness: safeNumber(panelForm.thickness, 0.04),
      },
      tilt_angle: safeNumber(panelForm.tilt_angle, 18),
      azimuth_angle: safeNumber(panelForm.azimuth_angle, 180),
      position: {
        x: safeNumber(panelForm.position_x, 0),
        y: safeNumber(panelForm.position_y, 0),
        z: safeNumber(panelForm.position_z, 0.12),
      },
      string_id: panelForm.string_id.trim() || undefined,
      row_index: panelForm.row_index.trim() ? Math.max(1, Math.round(safeNumber(panelForm.row_index, 1))) : undefined,
      column_index: panelForm.column_index.trim() ? Math.max(1, Math.round(safeNumber(panelForm.column_index, 1))) : undefined,
      roof_face_id: panelForm.roof_face_id.trim() || undefined,
      support_profile: panelForm.support_profile.trim() || undefined,
      alignment_source: String(asRecord(selectedSystem?.alignment_context).reference_module || systemForm.reference_module || 'vesta'),
    }

    const response = await apoloAPI.addPanel(selectedSystemId, payload)
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setPanelForm(DEFAULT_PANEL_FORM)
    setStatusMessage(t('aurion.apolo_solar_panel_inserted_with_string_alignment_and_support'))
    await loadSystemDetails(selectedSystemId)
    await loadSystems(selectedSystemId)
  }

  const handleAddInverter = async () => {
    if (!selectedSystemId) {
      setErrorMessage(t('aurion.apolo_select_a_solar_system_before_inserting_inverters'))
      return
    }

    setBusyAction('inverter')
    setErrorMessage('')

    const payload: SolarInverter = {
      id: inverterForm.id.trim() || makeAutoId('INV'),
      type: inverterForm.type.trim() || 'string',
      power_rating_kw: safeNumber(inverterForm.power_rating_kw, 8),
      efficiency: safeNumber(inverterForm.efficiency, 0.97),
      mppt_channels: Math.max(1, Math.round(safeNumber(inverterForm.mppt_channels, 2))),
      group_id: inverterForm.group_id.trim() || undefined,
      input_string_ids: parseCsvList(inverterForm.input_string_ids),
      position: {
        x: safeNumber(inverterForm.position_x, -1.8),
        y: safeNumber(inverterForm.position_y, 0),
        z: safeNumber(inverterForm.position_z, 1.1),
      },
    }

    const response = await apoloAPI.addInverter(selectedSystemId, payload)
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setInverterForm(DEFAULT_INVERTER_FORM)
    setStatusMessage(t('aurion.apolo_inverter_inserted_with_explicit_group_input_strings_and'))
    await loadSystemDetails(selectedSystemId)
    await loadSystems(selectedSystemId)
  }

  const handleCalculateEfficiency = async () => {
    if (!selectedSystemId) {
      setErrorMessage(t('aurion.apolo_select_a_solar_system_before_calculating_efficiency'))
      return
    }
    if (panels.length === 0) {
      setErrorMessage(t('aurion.apolo_add_at_least_one_panel_before_calculating_efficiency'))
      return
    }

    setBusyAction('efficiency')
    setErrorMessage('')
    const response = await apoloAPI.calculateEfficiency(selectedSystemId, {
      solar_irradiance_factor: safeNumber(efficiencyForm.solar_irradiance_factor, 1),
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setEfficiency(response.data ?? null)
    setStatusMessage(t('aurion.apolo_efficiency_calculated_with_alignment_and_basic_system_topology'))
  }

  const handleSimulateGeneration = async () => {
    if (!selectedSystemId) {
      setErrorMessage(t('aurion.apolo_select_a_solar_system_before_simulating_generation'))
      return
    }

    setBusyAction('simulation')
    setErrorMessage('')
    const response = await apoloAPI.simulateGeneration(selectedSystemId, {
      annual_sunlight_hours: safeNumber(simulationForm.annual_sunlight_hours, 1600),
      system_efficiency: safeNumber(simulationForm.system_efficiency, 0.85),
      annual_degradation: safeNumber(simulationForm.annual_degradation, 0.005),
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setSimulation(response.data ?? null)
    setStatusMessage(t('aurion.apolo_generation_simulation_run_in_the_apolo_engine'))
  }

  const panelCapacity = panels.reduce((sum, panel) => sum + safeNumber(panel.power_watts, 0), 0) / 1000
  const selectedCapacity = safeNumber(selectedSystem?.total_capacity_kw, panelCapacity)
  const alignmentContext = asRecord(selectedSystem?.alignment_context)
  const costLink = asRecord(selectedSystem?.cost_link)
  const topologySummary = asRecord(selectedSystem?.topology_summary)
  const topologyStrings = Array.isArray(topology?.strings) ? topology.strings : []
  const topologyGroups = Array.isArray(topology?.inverter_groups) ? topology.inverter_groups : []

  return (
    <div className="h-full bg-slate-50">
      <div className="border-b border-slate-200 bg-white px-5 py-4">
        <div className="flex flex-col gap-2 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Apolo</h2>
            <p className="text-sm text-slate-600">{t('aurion.apolo_solar_flow_with_system_roof_alignment_strings_inverters')}</p>
          </div>
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.apolo_systems')}</div>
              <div className="text-sm font-semibold text-slate-900">{systems.length}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.apolo_panels')}</div>
              <div className="text-sm font-semibold text-slate-900">{panels.length}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.tree_strings')}</div>
              <div className="text-sm font-semibold text-slate-900">
                {topologyStrings.length || Number(topologySummary.string_count || 0)}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.netuno_capacity')}</div>
              <div className="text-sm font-semibold text-slate-900">{formatNumber(selectedCapacity, ' kW')}</div>
            </div>
          </div>
        </div>
      </div>

      <div className="grid h-[calc(100%-81px)] gap-0 lg:grid-cols-[minmax(0,1.55fr)_460px]">
        <div className="min-h-[420px] border-r border-slate-200 bg-white">
          <BIMViewer
            sceneData={deferredViewerScene}
            className="h-full w-full"
            onElementSelect={handleViewerSelect}
          />
        </div>

        <div className="overflow-auto bg-white p-4">
          <div className="space-y-4">
            <DisciplineBrowserPanel
              sections={browserSections}
              selectedItemId={selectedViewerElement?.id ? String(selectedViewerElement.id) : null}
              onSelectItem={handleBrowserSelect}
              subtitle={t('aurion.apolo_system_roof_strings_groups_performance_and_cost_under')}
            />

            <ElementInspectorPanel
              element={selectedViewerElement}
              saveLabel={t('aurion.apolo_apply_context')}
              readOnlyMessage={t('aurion.apolo_the_apolo_inspector_loads_the_selected_element_into')}
              emptyStateMessage={t('aurion.apolo_select_roof_panel_or_inverter_in_the_viewer')}
            />

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-sm font-semibold text-slate-900">{t('aurion.apolo_contextual_actions')}</div>
                  <div className="mt-1 text-xs text-slate-500">{t('aurion.apolo_the_viewer_feeds_the_forms_and_the_main')}</div>
                </div>
                <div className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] uppercase tracking-wide text-slate-500">
                  {selectedViewerElement?.type || t('aurion.apolo_no_selection')}
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void loadSystems(selectedSystemId || undefined)}
                  disabled={busyAction === 'systems'}
                >
                  {busyAction === 'systems' ? t('aurion.cat_updating') : t('aurion.apolo_sync_browser')}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void handleUpdateSystem()}
                  disabled={!selectedSystemId || busyAction === 'update-system'}
                >
                  {busyAction === 'update-system' ? t('aurion.apolo_updating_system') : t('aurion.core_refresh_system')}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void handleCalculateEfficiency()}
                  disabled={!selectedSystemId || panels.length === 0 || busyAction === 'efficiency'}
                >
                  {busyAction === 'efficiency' ? t('aurion.urb_calculating') : t('aurion.apolo_recalculate_efficiency')}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void handleSimulateGeneration()}
                  disabled={!selectedSystemId || busyAction === 'simulation'}
                >
                  {busyAction === 'simulation' ? t('aurion.apolo_simulating') : t('aurion.apolo_recalculate_generation')}
                </Button>
              </div>
              <div className="mt-3 grid gap-2 text-sm text-slate-600 md:grid-cols-3">
                <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                  {t('aurion.apolo_focused_element_element_template', undefined, { element: selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || t('aurion.disc_element_lower'))}` : t('aurion.lares_none') })}
                </div>
                <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                  {t('aurion.apolo_alignment_module_face_face_tilt_tilt_deg_template', undefined, { module: String(alignmentContext.reference_module || t('aurion.badge_manual')), face: String(alignmentContext.roof_face_id || 'roof_main'), tilt: formatNumber(safeNumber(alignmentContext.roof_tilt_deg, 0), ' deg') })}
                </div>
                <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                  {t('aurion.apolo_saturno_scope_phase_phase_groups_count_template', undefined, { scope: String(costLink.scope || 'saturno'), phase: String(costLink.phase || 'schematic'), count: topologyGroups.length || Number(topologySummary.inverter_group_count || 0) })}
                </div>
              </div>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.apolo_solar_system')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid gap-3 md:grid-cols-3">
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.lares_id')}</span>
                    <Input
                      value={systemForm.id}
                      onChange={(event) => setSystemForm((current) => ({ ...current, id: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.stad_name')}</span>
                    <Input
                      value={systemForm.name}
                      onChange={(event) => setSystemForm((current) => ({ ...current, name: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.apolo_roof_area')}</span>
                    <Input
                      value={systemForm.roof_area_m2}
                      onChange={(event) => setSystemForm((current) => ({ ...current, roof_area_m2: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.apolo_reference')}</span>
                    <Input
                      value={systemForm.reference_module}
                      onChange={(event) => setSystemForm((current) => ({ ...current, reference_module: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.apolo_roof_face')}</span>
                    <Input
                      value={systemForm.roof_face_id}
                      onChange={(event) => setSystemForm((current) => ({ ...current, roof_face_id: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.apolo_saturno_phase')}</span>
                    <Input
                      value={systemForm.budget_phase}
                      onChange={(event) => setSystemForm((current) => ({ ...current, budget_phase: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.apolo_tilt')}</span>
                    <Input
                      value={systemForm.roof_tilt_deg}
                      onChange={(event) => setSystemForm((current) => ({ ...current, roof_tilt_deg: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.azimuth')}</span>
                    <Input
                      value={systemForm.roof_azimuth_deg}
                      onChange={(event) => setSystemForm((current) => ({ ...current, roof_azimuth_deg: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.apolo_active_system')}</span>
                    <Input
                      value={selectedSystemId}
                      placeholder="system_id"
                      onChange={(event) => setSelectedSystemId(event.target.value)}
                    />
                  </label>
                </div>

                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void handleCreateSystem()} disabled={busyAction === 'create-system'}>
                    {busyAction === 'create-system' ? t('aurion.minerva_creating') : t('aurion.apolo_create_system')}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleUpdateSystem()} disabled={!selectedSystemId || busyAction === 'update-system'}>
                    {busyAction === 'update-system' ? t('aurion.cat_updating') : t('aurion.apolo_update_active_system')}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void loadSystems()} disabled={busyAction === 'systems'}>
                    {busyAction === 'systems' ? t('aurion.cat_updating') : t('aurion.apolo_update_systems')}
                  </Button>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>{t('aurion.apolo_current_system_name_template', undefined, { name: selectedSystem?.name || selectedSystemId || t('aurion.apolo_not_selected') })}</div>
                  <div>{t('aurion.apolo_area_area_template', undefined, { area: formatNumber(selectedSystem?.roof_area_m2, ' m2') })}</div>
                  <div>{t('aurion.apolo_total_capacity_capacity_template', undefined, { capacity: formatNumber(selectedCapacity, ' kW') })}</div>
                  <div>{t('aurion.apolo_strings_strings_groups_groups_template', undefined, { strings: topologyStrings.length || Number(topologySummary.string_count || 0), groups: topologyGroups.length || Number(topologySummary.inverter_group_count || 0) })}</div>
                  <div>{t('aurion.apolo_stored_estimated_generation_generation_template', undefined, { generation: formatNumber(selectedSystem?.estimated_generation_kwh_year, t('aurion.urb_kwh_year_suffix')) })}</div>
                </div>

                <p className="text-sm text-slate-600">{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.apolo_panels_and_inverters')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-3 rounded-lg border border-slate-200 p-3">
                  <div className="text-sm font-medium text-slate-900">{t('aurion.apolo_add_panel')}</div>
                  <div className="grid gap-2 md:grid-cols-3">
                    <Input value={panelForm.id} placeholder={t('aurion.lares_id')} onChange={(event) => setPanelForm((current) => ({ ...current, id: event.target.value }))} />
                    <Input value={panelForm.type} placeholder={t('aurion.type')} onChange={(event) => setPanelForm((current) => ({ ...current, type: event.target.value }))} />
                    <Input value={panelForm.power_watts} placeholder={t('aurion.jupiter_field_power_w')} onChange={(event) => setPanelForm((current) => ({ ...current, power_watts: event.target.value }))} />
                    <Input value={panelForm.efficiency} placeholder={t('aurion.apolo_efficiency')} onChange={(event) => setPanelForm((current) => ({ ...current, efficiency: event.target.value }))} />
                    <Input value={panelForm.width} placeholder={t('aurion.field_width')} onChange={(event) => setPanelForm((current) => ({ ...current, width: event.target.value }))} />
                    <Input value={panelForm.height} placeholder={t('aurion.field_height')} onChange={(event) => setPanelForm((current) => ({ ...current, height: event.target.value }))} />
                    <Input value={panelForm.thickness} placeholder={t('aurion.insp_thickness')} onChange={(event) => setPanelForm((current) => ({ ...current, thickness: event.target.value }))} />
                    <Input value={panelForm.tilt_angle} placeholder={t('aurion.apolo_tilt')} onChange={(event) => setPanelForm((current) => ({ ...current, tilt_angle: event.target.value }))} />
                    <Input value={panelForm.azimuth_angle} placeholder={t('aurion.azimuth')} onChange={(event) => setPanelForm((current) => ({ ...current, azimuth_angle: event.target.value }))} />
                    <Input value={panelForm.position_x} placeholder="X" onChange={(event) => setPanelForm((current) => ({ ...current, position_x: event.target.value }))} />
                    <Input value={panelForm.position_y} placeholder="Y" onChange={(event) => setPanelForm((current) => ({ ...current, position_y: event.target.value }))} />
                    <Input value={panelForm.position_z} placeholder="Z" onChange={(event) => setPanelForm((current) => ({ ...current, position_z: event.target.value }))} />
                    <Input value={panelForm.string_id} placeholder={t('aurion.apolo_string')} onChange={(event) => setPanelForm((current) => ({ ...current, string_id: event.target.value }))} />
                    <Input value={panelForm.row_index} placeholder={t('aurion.insp_line')} onChange={(event) => setPanelForm((current) => ({ ...current, row_index: event.target.value }))} />
                    <Input value={panelForm.column_index} placeholder={t('aurion.column')} onChange={(event) => setPanelForm((current) => ({ ...current, column_index: event.target.value }))} />
                    <Input value={panelForm.roof_face_id} placeholder={t('aurion.apolo_roof_face_2')} onChange={(event) => setPanelForm((current) => ({ ...current, roof_face_id: event.target.value }))} />
                    <Input value={panelForm.support_profile} placeholder={t('aurion.apolo_support')} onChange={(event) => setPanelForm((current) => ({ ...current, support_profile: event.target.value }))} />
                  </div>
                  <Button type="button" variant="outline" onClick={() => void handleAddPanel()} disabled={!selectedSystemId || busyAction === 'panel'}>
                    {busyAction === 'panel' ? t('aurion.apolo_inserting_panel') : t('aurion.apolo_insert_panel')}
                  </Button>
                </div>

                <div className="space-y-3 rounded-lg border border-slate-200 p-3">
                  <div className="text-sm font-medium text-slate-900">{t('aurion.apolo_add_inverter')}</div>
                  <div className="grid gap-2 md:grid-cols-3">
                    <Input value={inverterForm.id} placeholder={t('aurion.lares_id')} onChange={(event) => setInverterForm((current) => ({ ...current, id: event.target.value }))} />
                    <Input value={inverterForm.type} placeholder={t('aurion.type')} onChange={(event) => setInverterForm((current) => ({ ...current, type: event.target.value }))} />
                    <Input value={inverterForm.power_rating_kw} placeholder={t('aurion.netuno_field_power_kw')} onChange={(event) => setInverterForm((current) => ({ ...current, power_rating_kw: event.target.value }))} />
                    <Input value={inverterForm.efficiency} placeholder={t('aurion.apolo_efficiency')} onChange={(event) => setInverterForm((current) => ({ ...current, efficiency: event.target.value }))} />
                    <Input value={inverterForm.mppt_channels} placeholder={t('aurion.apolo_mppt')} onChange={(event) => setInverterForm((current) => ({ ...current, mppt_channels: event.target.value }))} />
                    <Input value={inverterForm.group_id} placeholder={t('aurion.stad_group')} onChange={(event) => setInverterForm((current) => ({ ...current, group_id: event.target.value }))} />
                    <Input value={inverterForm.input_string_ids} placeholder={t('aurion.apolo_input_strings')} onChange={(event) => setInverterForm((current) => ({ ...current, input_string_ids: event.target.value }))} />
                    <Input value={inverterForm.position_x} placeholder="X" onChange={(event) => setInverterForm((current) => ({ ...current, position_x: event.target.value }))} />
                    <Input value={inverterForm.position_y} placeholder="Y" onChange={(event) => setInverterForm((current) => ({ ...current, position_y: event.target.value }))} />
                    <Input value={inverterForm.position_z} placeholder="Z" onChange={(event) => setInverterForm((current) => ({ ...current, position_z: event.target.value }))} />
                  </div>
                  <Button type="button" variant="outline" onClick={() => void handleAddInverter()} disabled={!selectedSystemId || busyAction === 'inverter'}>
                    {busyAction === 'inverter' ? t('aurion.apolo_inserting_inverter') : t('aurion.apolo_insert_inverter')}
                  </Button>
                </div>

                <div className="space-y-2 text-sm">
                  {panels.slice(0, 4).map((panel) => (
                    <div key={panel.id} className="rounded-lg border border-slate-200 p-3">
                      <div className="font-mono text-xs text-slate-900">{panel.id}</div>
                      <div className="mt-1 text-slate-700">
                        {t('aurion.apolo_type_power_w_string_string_template', undefined, { type: panel.type, power: panel.power_watts, string: panel.string_id || t('aurion.apolo_auto') })}
                      </div>
                    </div>
                  ))}
                  {inverters.slice(0, 3).map((inverter) => (
                    <div key={inverter.id} className="rounded-lg border border-slate-200 p-3">
                      <div className="font-mono text-xs text-slate-900">{inverter.id}</div>
                      <div className="mt-1 text-slate-700">
                        {t('aurion.apolo_type_power_kw_group_group_template', undefined, { type: inverter.type, power: inverter.power_rating_kw, group: inverter.group_id || t('aurion.apolo_auto') })}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.apolo_solar_simulation')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.apolo_irradiance')}</span>
                    <Input
                      value={efficiencyForm.solar_irradiance_factor}
                      onChange={(event) => setEfficiencyForm({ solar_irradiance_factor: event.target.value })}
                    />
                  </label>
                  <div className="flex items-end">
                    <Button type="button" variant="outline" onClick={() => void handleCalculateEfficiency()} disabled={!selectedSystemId || panels.length === 0 || busyAction === 'efficiency'}>
                      {busyAction === 'efficiency' ? t('aurion.urb_calculating') : t('aurion.apolo_calculate_efficiency')}
                    </Button>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-2">
                  <Input value={simulationForm.annual_sunlight_hours} placeholder={t('aurion.apolo_sun_hours')} onChange={(event) => setSimulationForm((current) => ({ ...current, annual_sunlight_hours: event.target.value }))} />
                  <Input value={simulationForm.system_efficiency} placeholder={t('aurion.apolo_system_efficiency')} onChange={(event) => setSimulationForm((current) => ({ ...current, system_efficiency: event.target.value }))} />
                  <Input value={simulationForm.annual_degradation} placeholder={t('aurion.apolo_degradation')} onChange={(event) => setSimulationForm((current) => ({ ...current, annual_degradation: event.target.value }))} />
                </div>
                <Button type="button" variant="outline" onClick={() => void handleSimulateGeneration()} disabled={!selectedSystemId || busyAction === 'simulation'}>
                  {busyAction === 'simulation' ? t('aurion.apolo_simulating') : t('aurion.apolo_simulate_generation')}
                </Button>

                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.apolo_overall_efficiency')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(efficiency?.overall_efficiency)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.apolo_base_panel_efficiency')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(efficiency?.base_panel_efficiency)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.apolo_annual_generation')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(simulation?.annual_generation_kwh, ' kWh')}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.apolo_capacity_factor')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(simulation?.capacity_factor)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.tree_strings')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {String(efficiency?.string_count ?? simulation?.string_count ?? topologyStrings.length)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.apolo_inverter_groups')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {String(efficiency?.inverter_group_count ?? simulation?.inverter_group_count ?? topologyGroups.length)}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.urb_safe_mode_title')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm text-slate-600">
                <div>{t('aurion.apolo_the_module_consumes_the_real_canonical_apps_apolo')}</div>
                <div>{t('aurion.apolo_the_topology_covers_string_grouping_inverter_grouping_roof')}</div>
                <div>{t('aurion.apolo_the_tilt_angle_and_azimuth_remain_preserved_in')}</div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
