import React from 'react'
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
    'Crie um sistema solar para inserir paineis, strings, inversores e executar a simulacao.'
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
    [efficiency, inverters, panels, selectedSystem, simulation, systems, topology]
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
      setStatusMessage('Cobertura ativa carregada no formulario de sistema.')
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
      setStatusMessage('Painel selecionado carregado no formulario contextual.')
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
      setStatusMessage('Inversor selecionado carregado no formulario contextual.')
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
    setStatusMessage('Sistema solar criado com alinhamento de cobertura e link de custo canonicos.')
    await loadSystems(systemId)
  }

  const handleUpdateSystem = async () => {
    if (!selectedSystemId) {
      setErrorMessage('Selecione um sistema solar antes de atualizar o contrato principal.')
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

    setStatusMessage('Sistema solar atualizado com alinhamento, topologia basica e leitura de custo.')
    await loadSystems(selectedSystemId)
    await loadSystemDetails(selectedSystemId)
  }

  const handleAddPanel = async () => {
    if (!selectedSystemId) {
      setErrorMessage('Selecione um sistema solar antes de inserir paineis.')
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
    setStatusMessage('Painel solar inserido com string, alinhamento e suporte preservados.')
    await loadSystemDetails(selectedSystemId)
    await loadSystems(selectedSystemId)
  }

  const handleAddInverter = async () => {
    if (!selectedSystemId) {
      setErrorMessage('Selecione um sistema solar antes de inserir inversores.')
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
    setStatusMessage('Inversor inserido com grupo, strings de entrada e posicao explicitos.')
    await loadSystemDetails(selectedSystemId)
    await loadSystems(selectedSystemId)
  }

  const handleCalculateEfficiency = async () => {
    if (!selectedSystemId) {
      setErrorMessage('Selecione um sistema solar antes de calcular eficiencia.')
      return
    }
    if (panels.length === 0) {
      setErrorMessage('Adicione ao menos um painel antes de calcular eficiencia.')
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
    setStatusMessage('Eficiencia calculada com leitura de alinhamento e topologia basica do sistema.')
  }

  const handleSimulateGeneration = async () => {
    if (!selectedSystemId) {
      setErrorMessage('Selecione um sistema solar antes de simular geracao.')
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
    setStatusMessage('Simulacao de geracao executada no engine Apolo.')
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
            <p className="text-sm text-slate-600">
              Fluxo solar com sistema, alinhamento de cobertura, strings, inversores e leitura de custo usando os contratos reais de apps/apolo.
            </p>
          </div>
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Sistemas</div>
              <div className="text-sm font-semibold text-slate-900">{systems.length}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Paineis</div>
              <div className="text-sm font-semibold text-slate-900">{panels.length}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Strings</div>
              <div className="text-sm font-semibold text-slate-900">
                {topologyStrings.length || Number(topologySummary.string_count || 0)}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Capacidade</div>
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
              subtitle="Sistema, cobertura, strings, grupos, performance e custo sob o mesmo browser contextual."
            />

            <ElementInspectorPanel
              element={selectedViewerElement}
              saveLabel="Aplicar contexto"
              readOnlyMessage="O inspector do Apolo carrega o elemento selecionado nos formularios reais; a persistencia acontece pelos contratos disponiveis do modulo."
              emptyStateMessage="Selecione cobertura, painel ou inversor no viewer para abrir o inspector solar."
            />

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-sm font-semibold text-slate-900">Acoes contextuais</div>
                  <div className="mt-1 text-xs text-slate-500">
                    O viewer alimenta os formularios e o sistema principal pode ser atualizado no contrato real.
                  </div>
                </div>
                <div className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] uppercase tracking-wide text-slate-500">
                  {selectedViewerElement?.type || 'sem selecao'}
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void loadSystems(selectedSystemId || undefined)}
                  disabled={busyAction === 'systems'}
                >
                  {busyAction === 'systems' ? 'Atualizando...' : 'Sincronizar browser'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void handleUpdateSystem()}
                  disabled={!selectedSystemId || busyAction === 'update-system'}
                >
                  {busyAction === 'update-system' ? 'Atualizando sistema...' : 'Atualizar sistema'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void handleCalculateEfficiency()}
                  disabled={!selectedSystemId || panels.length === 0 || busyAction === 'efficiency'}
                >
                  {busyAction === 'efficiency' ? 'Calculando...' : 'Recalcular eficiencia'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void handleSimulateGeneration()}
                  disabled={!selectedSystemId || busyAction === 'simulation'}
                >
                  {busyAction === 'simulation' ? 'Simulando...' : 'Recalcular geracao'}
                </Button>
              </div>
              <div className="mt-3 grid gap-2 text-sm text-slate-600 md:grid-cols-3">
                <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                  Elemento focado: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || 'elemento')}` : 'nenhum'}
                </div>
                <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                  Alinhamento: {String(alignmentContext.reference_module || 'manual')} | face {String(alignmentContext.roof_face_id || 'roof_main')} | tilt {formatNumber(safeNumber(alignmentContext.roof_tilt_deg, 0), ' deg')}
                </div>
                <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                  Saturno: {String(costLink.scope || 'saturno')} | fase {String(costLink.phase || 'schematic')} | grupos {topologyGroups.length || Number(topologySummary.inverter_group_count || 0)}
                </div>
              </div>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Sistema solar</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid gap-3 md:grid-cols-3">
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">ID</span>
                    <Input
                      value={systemForm.id}
                      onChange={(event) => setSystemForm((current) => ({ ...current, id: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Nome</span>
                    <Input
                      value={systemForm.name}
                      onChange={(event) => setSystemForm((current) => ({ ...current, name: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Area de cobertura</span>
                    <Input
                      value={systemForm.roof_area_m2}
                      onChange={(event) => setSystemForm((current) => ({ ...current, roof_area_m2: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Referencia</span>
                    <Input
                      value={systemForm.reference_module}
                      onChange={(event) => setSystemForm((current) => ({ ...current, reference_module: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Face de cobertura</span>
                    <Input
                      value={systemForm.roof_face_id}
                      onChange={(event) => setSystemForm((current) => ({ ...current, roof_face_id: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Fase Saturno</span>
                    <Input
                      value={systemForm.budget_phase}
                      onChange={(event) => setSystemForm((current) => ({ ...current, budget_phase: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Tilt</span>
                    <Input
                      value={systemForm.roof_tilt_deg}
                      onChange={(event) => setSystemForm((current) => ({ ...current, roof_tilt_deg: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Azimute</span>
                    <Input
                      value={systemForm.roof_azimuth_deg}
                      onChange={(event) => setSystemForm((current) => ({ ...current, roof_azimuth_deg: event.target.value }))}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Sistema ativo</span>
                    <Input
                      value={selectedSystemId}
                      placeholder="system_id"
                      onChange={(event) => setSelectedSystemId(event.target.value)}
                    />
                  </label>
                </div>

                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void handleCreateSystem()} disabled={busyAction === 'create-system'}>
                    {busyAction === 'create-system' ? 'Criando...' : 'Criar sistema'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleUpdateSystem()} disabled={!selectedSystemId || busyAction === 'update-system'}>
                    {busyAction === 'update-system' ? 'Atualizando...' : 'Atualizar sistema ativo'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void loadSystems()} disabled={busyAction === 'systems'}>
                    {busyAction === 'systems' ? 'Atualizando...' : 'Atualizar sistemas'}
                  </Button>
                </div>

                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>Sistema atual: {selectedSystem?.name || selectedSystemId || 'nao selecionado'}</div>
                  <div>Area: {formatNumber(selectedSystem?.roof_area_m2, ' m2')}</div>
                  <div>Capacidade total: {formatNumber(selectedCapacity, ' kW')}</div>
                  <div>Strings: {topologyStrings.length || Number(topologySummary.string_count || 0)} | grupos: {topologyGroups.length || Number(topologySummary.inverter_group_count || 0)}</div>
                  <div>Geracao estimada armazenada: {formatNumber(selectedSystem?.estimated_generation_kwh_year, ' kWh/ano')}</div>
                </div>

                <p className="text-sm text-slate-600">{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Paineis e inversores</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-3 rounded-lg border border-slate-200 p-3">
                  <div className="text-sm font-medium text-slate-900">Adicionar painel</div>
                  <div className="grid gap-2 md:grid-cols-3">
                    <Input value={panelForm.id} placeholder="ID" onChange={(event) => setPanelForm((current) => ({ ...current, id: event.target.value }))} />
                    <Input value={panelForm.type} placeholder="Tipo" onChange={(event) => setPanelForm((current) => ({ ...current, type: event.target.value }))} />
                    <Input value={panelForm.power_watts} placeholder="Potencia W" onChange={(event) => setPanelForm((current) => ({ ...current, power_watts: event.target.value }))} />
                    <Input value={panelForm.efficiency} placeholder="Eficiencia" onChange={(event) => setPanelForm((current) => ({ ...current, efficiency: event.target.value }))} />
                    <Input value={panelForm.width} placeholder="Largura" onChange={(event) => setPanelForm((current) => ({ ...current, width: event.target.value }))} />
                    <Input value={panelForm.height} placeholder="Altura" onChange={(event) => setPanelForm((current) => ({ ...current, height: event.target.value }))} />
                    <Input value={panelForm.thickness} placeholder="Espessura" onChange={(event) => setPanelForm((current) => ({ ...current, thickness: event.target.value }))} />
                    <Input value={panelForm.tilt_angle} placeholder="Tilt" onChange={(event) => setPanelForm((current) => ({ ...current, tilt_angle: event.target.value }))} />
                    <Input value={panelForm.azimuth_angle} placeholder="Azimute" onChange={(event) => setPanelForm((current) => ({ ...current, azimuth_angle: event.target.value }))} />
                    <Input value={panelForm.position_x} placeholder="X" onChange={(event) => setPanelForm((current) => ({ ...current, position_x: event.target.value }))} />
                    <Input value={panelForm.position_y} placeholder="Y" onChange={(event) => setPanelForm((current) => ({ ...current, position_y: event.target.value }))} />
                    <Input value={panelForm.position_z} placeholder="Z" onChange={(event) => setPanelForm((current) => ({ ...current, position_z: event.target.value }))} />
                    <Input value={panelForm.string_id} placeholder="String" onChange={(event) => setPanelForm((current) => ({ ...current, string_id: event.target.value }))} />
                    <Input value={panelForm.row_index} placeholder="Linha" onChange={(event) => setPanelForm((current) => ({ ...current, row_index: event.target.value }))} />
                    <Input value={panelForm.column_index} placeholder="Coluna" onChange={(event) => setPanelForm((current) => ({ ...current, column_index: event.target.value }))} />
                    <Input value={panelForm.roof_face_id} placeholder="Face cobertura" onChange={(event) => setPanelForm((current) => ({ ...current, roof_face_id: event.target.value }))} />
                    <Input value={panelForm.support_profile} placeholder="Suporte" onChange={(event) => setPanelForm((current) => ({ ...current, support_profile: event.target.value }))} />
                  </div>
                  <Button type="button" variant="outline" onClick={() => void handleAddPanel()} disabled={!selectedSystemId || busyAction === 'panel'}>
                    {busyAction === 'panel' ? 'Inserindo painel...' : 'Inserir painel'}
                  </Button>
                </div>

                <div className="space-y-3 rounded-lg border border-slate-200 p-3">
                  <div className="text-sm font-medium text-slate-900">Adicionar inversor</div>
                  <div className="grid gap-2 md:grid-cols-3">
                    <Input value={inverterForm.id} placeholder="ID" onChange={(event) => setInverterForm((current) => ({ ...current, id: event.target.value }))} />
                    <Input value={inverterForm.type} placeholder="Tipo" onChange={(event) => setInverterForm((current) => ({ ...current, type: event.target.value }))} />
                    <Input value={inverterForm.power_rating_kw} placeholder="Potencia kW" onChange={(event) => setInverterForm((current) => ({ ...current, power_rating_kw: event.target.value }))} />
                    <Input value={inverterForm.efficiency} placeholder="Eficiencia" onChange={(event) => setInverterForm((current) => ({ ...current, efficiency: event.target.value }))} />
                    <Input value={inverterForm.mppt_channels} placeholder="MPPT" onChange={(event) => setInverterForm((current) => ({ ...current, mppt_channels: event.target.value }))} />
                    <Input value={inverterForm.group_id} placeholder="Grupo" onChange={(event) => setInverterForm((current) => ({ ...current, group_id: event.target.value }))} />
                    <Input value={inverterForm.input_string_ids} placeholder="Strings entrada" onChange={(event) => setInverterForm((current) => ({ ...current, input_string_ids: event.target.value }))} />
                    <Input value={inverterForm.position_x} placeholder="X" onChange={(event) => setInverterForm((current) => ({ ...current, position_x: event.target.value }))} />
                    <Input value={inverterForm.position_y} placeholder="Y" onChange={(event) => setInverterForm((current) => ({ ...current, position_y: event.target.value }))} />
                    <Input value={inverterForm.position_z} placeholder="Z" onChange={(event) => setInverterForm((current) => ({ ...current, position_z: event.target.value }))} />
                  </div>
                  <Button type="button" variant="outline" onClick={() => void handleAddInverter()} disabled={!selectedSystemId || busyAction === 'inverter'}>
                    {busyAction === 'inverter' ? 'Inserindo inversor...' : 'Inserir inversor'}
                  </Button>
                </div>

                <div className="space-y-2 text-sm">
                  {panels.slice(0, 4).map((panel) => (
                    <div key={panel.id} className="rounded-lg border border-slate-200 p-3">
                      <div className="font-mono text-xs text-slate-900">{panel.id}</div>
                      <div className="mt-1 text-slate-700">
                        {panel.type} | {panel.power_watts} W | string {panel.string_id || 'auto'}
                      </div>
                    </div>
                  ))}
                  {inverters.slice(0, 3).map((inverter) => (
                    <div key={inverter.id} className="rounded-lg border border-slate-200 p-3">
                      <div className="font-mono text-xs text-slate-900">{inverter.id}</div>
                      <div className="mt-1 text-slate-700">
                        {inverter.type} | {inverter.power_rating_kw} kW | grupo {inverter.group_id || 'auto'}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Simulacao solar</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Irradiancia</span>
                    <Input
                      value={efficiencyForm.solar_irradiance_factor}
                      onChange={(event) => setEfficiencyForm({ solar_irradiance_factor: event.target.value })}
                    />
                  </label>
                  <div className="flex items-end">
                    <Button type="button" variant="outline" onClick={() => void handleCalculateEfficiency()} disabled={!selectedSystemId || panels.length === 0 || busyAction === 'efficiency'}>
                      {busyAction === 'efficiency' ? 'Calculando...' : 'Calcular eficiencia'}
                    </Button>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-2">
                  <Input value={simulationForm.annual_sunlight_hours} placeholder="Horas de sol" onChange={(event) => setSimulationForm((current) => ({ ...current, annual_sunlight_hours: event.target.value }))} />
                  <Input value={simulationForm.system_efficiency} placeholder="Eficiencia sistema" onChange={(event) => setSimulationForm((current) => ({ ...current, system_efficiency: event.target.value }))} />
                  <Input value={simulationForm.annual_degradation} placeholder="Degradacao" onChange={(event) => setSimulationForm((current) => ({ ...current, annual_degradation: event.target.value }))} />
                </div>
                <Button type="button" variant="outline" onClick={() => void handleSimulateGeneration()} disabled={!selectedSystemId || busyAction === 'simulation'}>
                  {busyAction === 'simulation' ? 'Simulando...' : 'Simular geracao'}
                </Button>

                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Overall efficiency</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(efficiency?.overall_efficiency)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Base panel efficiency</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(efficiency?.base_panel_efficiency)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Annual generation</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(simulation?.annual_generation_kwh, ' kWh')}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Capacity factor</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(simulation?.capacity_factor)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Strings</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {String(efficiency?.string_count ?? simulation?.string_count ?? topologyStrings.length)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Inverter groups</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {String(efficiency?.inverter_group_count ?? simulation?.inverter_group_count ?? topologyGroups.length)}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Limites safe mode</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm text-slate-600">
                <div>
                  O modulo consome os contratos canonicos reais de apps/apolo: /solar-systems, .../panels, .../inverters, .../topology, .../calculate-efficiency e .../simulate-generation.
                </div>
                <div>
                  A topologia cobre string grouping, inverter grouping, alinhamento de cobertura e link de custo, sem simular um solver eletrico completo.
                </div>
                <div>
                  O angulo de tilt e o azimute ficam preservados no payload e no resumo; o proxy 3D continua priorizando leitura de layout, topologia e capacidade.
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
