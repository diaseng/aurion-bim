import type { DisciplineBrowserItem, DisciplineBrowserSection } from './DisciplineBrowserPanel'

function asArray(value: unknown): any[] {
  return Array.isArray(value) ? value : []
}

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function formatNumber(value: unknown, digits = 0, suffix = ''): string {
  return `${safeNumber(value, 0).toFixed(digits)}${suffix}`
}

function toneFromStatus(status: unknown): DisciplineBrowserItem['tone'] {
  const normalized = String(status || '').toLowerCase()
  if (normalized === 'pass' || normalized === 'ready' || normalized === 'linked' || normalized === 'stable') {
    return 'ready'
  }
  if (normalized === 'warning' || normalized === 'pending' || normalized === 'blocked') {
    return 'attention'
  }
  if (normalized) {
    return 'info'
  }
  return 'neutral'
}

function browseItem(item: any, resourceKey: string, label: string, meta: string, detail = ''): DisciplineBrowserItem {
  return {
    id: `${resourceKey}:${String(item?.id || label)}`,
    label,
    meta,
    detail,
    resourceKey,
    elementId: String(item?.id || ''),
    tone: 'neutral',
  }
}

function readItem(id: string, label: string, meta: string, detail: string, status?: unknown): DisciplineBrowserItem {
  return {
    id,
    label,
    meta,
    detail,
    badge: status ? String(status) : undefined,
    tone: toneFromStatus(status),
  }
}

function firstItems(items: any[], count = 3): any[] {
  return asArray(items).slice(0, count)
}

export function buildJupiterBrowserSections(summaryPayload: any, itemsByResource: Record<string, any[]>): DisciplineBrowserSection[] {
  const summary = summaryPayload?.summary ?? summaryPayload ?? {}
  const panels = asArray(itemsByResource.panels)
  const circuits = asArray(itemsByResource.circuits)
  const points = asArray(itemsByResource.points)
  const outlets = asArray(itemsByResource.outlets)
  const lights = asArray(itemsByResource.lights)
  const conduits = asArray(itemsByResource.conduits)
  const spda = asArray(itemsByResource.spda)
  const pointItems = points.length ? points : [...outlets, ...lights]

  return [
    {
      id: 'jupiter-browser',
      label: 'Quadros e circuitos',
      description: 'Fluxo principal de painel, circuito e percurso eletrico.',
      items: [
        ...firstItems(panels, 2).map((item) =>
          browseItem(
            item,
            'panels',
            String(item?.id || 'PANEL_MAIN'),
            `${safeNumber(item?.voltage_v, 127)}V | ${safeNumber(item?.breakers, 0)} disjuntores`,
            'Quadro pronto para schedule, consistencia e custo.'
          )
        ),
        ...firstItems(circuits, 3).map((item) =>
          browseItem(
            item,
            'circuits',
            String(item?.id || 'CIRCUIT'),
            `${String(item?.panel_id || 'PANEL_MAIN')} | ${safeNumber(item?.voltage_v, 127)}V`,
            'Selecione para revisar trajeto, carga e vinculacao de painel.'
          )
        ),
        ...(!panels.length && !circuits.length
          ? [readItem('jupiter-empty-browser', 'Sem quadro ou circuito focado', '0 itens', 'Crie a base eletrica para abrir o browser tecnico.', 'pending')]
          : []),
      ],
    },
    {
      id: 'jupiter-context',
      label: 'Pontos e protecao',
      description: 'Tomadas, luminarias, SPDA e confianca por elemento.',
      items: [
        ...firstItems(pointItems, 3).map((item) =>
          browseItem(
            item,
            points.length ? 'points' : String(item?.light_type ? 'lights' : 'outlets'),
            String(item?.id || item?.point_type || 'POINT'),
            `${safeNumber(item?.power_w, 0)}W | ${safeNumber(item?.voltage_v, 127)}V`,
            'Fluxo create -> select -> edit -> review -> cost.'
          )
        ),
        ...firstItems(spda, 1).map((item) =>
          browseItem(
            item,
            'spda',
            String(item?.id || 'SPDA'),
            `raio ${formatNumber(item?.protection_radius_m, 1, ' m')}`,
            'Protecao de cobertura e readiness de confianca.'
          )
        ),
      ],
    },
    {
      id: 'jupiter-readiness',
      label: 'Readiness',
      description: 'Estado de consistencia e integracao com arquitetura.',
      items: [
        readItem(
          'jupiter-consistency',
          'Consistencia de circuitos',
          String(summary?.circuit_consistency_message || 'Dimensione os circuitos.'),
          `Panel schedule: ${safeNumber(summary?.panel_schedule_count, 0)}`,
          summary?.circuit_consistency_status || 'pending'
        ),
        readItem(
          'jupiter-references',
          'Referencias arquitetonicas',
          `${safeNumber(summary?.architecture_reference_count, 0)} vinculadas`,
          `${safeNumber(summary?.architecture_available_count, 0)} disponiveis para contexto de percurso e painel.`,
          summary?.shared_model_status || 'pending'
        ),
      ],
    },
  ]
}

export function buildNetunoBrowserSections(summaryPayload: any, itemsByResource: Record<string, any[]>): DisciplineBrowserSection[] {
  const summary = summaryPayload?.summary ?? summaryPayload ?? {}
  const networks = asArray(itemsByResource.networks)
  const pipes = asArray(itemsByResource.pipes)
  const reservoirs = asArray(itemsByResource.reservoirs)
  const pumps = asArray(itemsByResource.pumps)
  const columns = asArray(summaryPayload?.columns)

  return [
    {
      id: 'netuno-browser',
      label: 'Redes e schemes',
      description: 'Leitura por rede, coluna e visao vertical do sistema.',
      items: [
        ...firstItems(networks, 3).map((item) =>
          browseItem(
            item,
            'networks',
            String(item?.id || item?.network_type || 'NETWORK'),
            `${String(item?.network_type || 'cold_water')} | ${formatNumber(item?.analysis?.demand_lpm, 1, ' lpm')}`,
            'Selecione para revisar trechos, fixtures e scheme vertical.'
          )
        ),
        ...firstItems(pipes, 2).map((item) =>
          browseItem(
            item,
            'pipes',
            String(item?.id || 'PIPE'),
            `${formatNumber(item?.diameter_mm, 0, ' mm')} | ${String(item?.system || 'cold_water')}`,
            'Trecho linear pronto para create -> select -> edit.'
          )
        ),
        ...(!networks.length && !pipes.length
          ? [readItem('netuno-empty-browser', 'Sem rede focada', '0 itens', 'Crie ou carregue uma rede hidraulica para abrir o browser.', 'pending')]
          : []),
      ],
    },
    {
      id: 'netuno-support',
      label: 'Reservatorios e fixtures',
      description: 'Contexto de bomba, reservatorio e consumo.',
      items: [
        ...firstItems(reservoirs, 2).map((item) =>
          browseItem(
            item,
            'reservoirs',
            String(item?.id || 'RES'),
            `${formatNumber(item?.capacity_l, 0, ' L')} | ${String(item?.kind || 'tank')}`,
            'Reserve volume e continuidade da rede.'
          )
        ),
        ...firstItems(pumps, 2).map((item) =>
          browseItem(
            item,
            'pumps',
            String(item?.id || 'PUMP'),
            `${formatNumber(item?.power_kw, 2, ' kW')} | ${formatNumber(item?.head_m, 1, ' mca')}`,
            'Bomba pronta para ajuste contextual de pressao.'
          )
        ),
        ...firstItems(columns, 1).map((item) =>
          browseItem(
            item,
            'networks',
            String(item?.id || 'COLUMN'),
            `${formatNumber(item?.diameter_mm, 0, ' mm')} | ${String(item?.floor || 'L1')}`,
            'Coluna vertical usada na leitura de schemes.'
          )
        ),
      ],
    },
    {
      id: 'netuno-readiness',
      label: 'Readiness',
      description: 'Pressao, dimensionamento e visibilidade de scheme.',
      items: [
        readItem(
          'netuno-dimensioning',
          'Dimensionamento',
          String(summary?.dimensioning_message || 'Recalcule a rede para consolidar o esquema.'),
          `Schemes: ${safeNumber(summary?.scheme_count, 0)} | colunas: ${safeNumber(summary?.column_count, 0)}`,
          summary?.dimensioning_status || 'pending'
        ),
        readItem(
          'netuno-pressure',
          'Pressao',
          `${formatNumber(summary?.available_pressure_m, 1, ' m')} disponivel`,
          `${formatNumber(summary?.required_pressure_m, 1, ' m')} requerida para o fluxo atual.`,
          summary?.dimensioning_status || 'pending'
        ),
      ],
    },
  ]
}

export function buildVulcanoBrowserSections(summaryPayload: any, itemsByResource: Record<string, any[]>): DisciplineBrowserSection[] {
  const summary = summaryPayload?.summary ?? summaryPayload ?? {}
  const analyses = asArray(itemsByResource.analyses)
  const columns = asArray(itemsByResource.columns)
  const beams = asArray(itemsByResource.beams)
  const foundations = asArray(itemsByResource.foundations)
  const grids = asArray(summaryPayload?.grids)

  return [
    {
      id: 'vulcano-browser',
      label: 'Eixos e pilares',
      description: 'Grid, pilares e referencias para o lancamento estrutural.',
      items: [
        ...firstItems(grids, 2).map((item) =>
          browseItem(
            item,
            'analyses',
            String(item?.id || item?.label || 'GRID'),
            `${String(item?.axis || 'X')} | ${String(item?.level_id || 'L1')}`,
            'Eixo base para browser estrutural e leitura Revit-like.'
          )
        ),
        ...firstItems(columns, 2).map((item) =>
          browseItem(
            item,
            'columns',
            String(item?.id || 'COLUMN'),
            `${formatNumber(item?.width_m, 2, ' m')} x ${formatNumber(item?.depth_m, 2, ' m')}`,
            'Pilar com secao e altura prontos para revisar apoio.'
          )
        ),
        ...firstItems(analyses, 1).map((item) =>
          browseItem(
            item,
            'analyses',
            String(item?.id || 'ANALYSIS'),
            `${formatNumber(item?.analysis?.total_load_kn, 1, ' kN')} | ${formatNumber(item?.analysis?.total_structural_volume_m3, 2, ' m3')}`,
            'Snapshot de analise para create -> select -> check -> review -> cost.'
          )
        ),
      ],
    },
    {
      id: 'vulcano-members',
      label: 'Vigas e fundacoes',
      description: 'Elementos principais e precondicoes de apoio.',
      items: [
        ...firstItems(beams, 2).map((item) =>
          browseItem(
            item,
            'beams',
            String(item?.id || 'BEAM'),
            `${formatNumber(item?.width_m, 2, ' m')} x ${formatNumber(item?.height_m, 2, ' m')}`,
            'Viga pronta para ajuste de vao e leitura de carga.'
          )
        ),
        ...firstItems(foundations, 2).map((item) =>
          browseItem(
            item,
            'foundations',
            String(item?.id || 'FOUNDATION'),
            `${formatNumber(item?.width_m, 2, ' m')} x ${formatNumber(item?.depth_m, 2, ' m')}`,
            'Fundacao ligada ao apoio e ao custo estrutural.'
          )
        ),
      ],
    },
    {
      id: 'vulcano-readiness',
      label: 'Readiness',
      description: 'Precheck estrutural, carga e propagacao disciplinar.',
      items: [
        readItem(
          'vulcano-precheck',
          'Precheck',
          String(summary?.precheck_message || 'Execute o precheck estrutural.'),
          `Grids: ${safeNumber(summary?.grid_count, 0)} | pilares: ${safeNumber(summary?.column_count, 0)} | vigas: ${safeNumber(summary?.beam_count, 0)}`,
          summary?.precheck_status || 'pending'
        ),
        readItem(
          'vulcano-impact',
          'Impacto disciplinar',
          `${formatNumber(summary?.total_load_kn, 1, ' kN')} de carga total`,
          `${safeNumber(summary?.linked_shared_elements, 0)} elementos compartilhados com a base do projeto.`,
          summary?.shared_model_status || 'pending'
        ),
      ],
    },
  ]
}

export function buildLaresBrowserSections(summaryPayload: any, itemsByResource: Record<string, any[]>): DisciplineBrowserSection[] {
  const summary = summaryPayload?.summary ?? summaryPayload ?? {}
  const layouts = asArray(itemsByResource.layouts)
  const furniture = asArray(itemsByResource.furniture)
  const roomContexts = asArray(summaryPayload?.room_contexts ?? summary?.room_contexts)
  const derivedFurniture = layouts.flatMap((layout) => asArray(layout?.furniture))
  const roomItems = layouts.flatMap((layout) => asArray(layout?.zones).map((zone: any) => ({
    id: String(zone?.id || `${String(layout?.id || 'LAYOUT')}_zone`),
    name: String(zone?.name || layout?.space_id || 'Ambiente'),
    width_m: zone?.width_m,
    depth_m: zone?.depth_m,
  })))
  const browserFurniture = furniture.length ? furniture : derivedFurniture

  return [
    {
      id: 'lares-rooms',
      label: 'Ambientes',
      description: 'Browser por room para continuidade com Vesta.',
      items: [
        ...firstItems(roomItems, 3).map((item) => ({
          id: `room:${String(item.id)}`,
          label: String(item.name || 'Ambiente'),
          meta: `${formatNumber(item.width_m, 1, ' m')} x ${formatNumber(item.depth_m, 1, ' m')}`,
          detail: 'Selecione para revisar zona, mobiliario e leitura comercial.',
          elementId: String(item.id),
          resourceKey: 'layouts',
          tone: 'info' as const,
        })),
        ...(!roomItems.length
          ? [readItem('lares-empty-room', 'Sem ambiente carregado', '0 itens', 'Puxe rooms do Vesta ou registre um layout para abrir o browser.', 'pending')]
          : []),
      ],
    },
    {
      id: 'lares-furniture',
      label: 'Moveis e marcenaria',
      description: 'Selecao por item para editar layout, modulo e material.',
      items: [
        ...firstItems(browserFurniture, 3).map((item) =>
          browseItem(
            item,
            furniture.length ? 'furniture' : 'layouts',
            String(item?.id || item?.type || 'FURNITURE'),
            `${String(item?.type || item?.category || 'movel')} | ${String(item?.material_label || item?.material || 'material')}`,
            `${String(item?.room_context_name || item?.space_id || 'sem ambiente')} | ${String(item?.finish_label || 'acabamento padrao')}`
          )
        ),
        readItem(
          'lares-cabinetry',
          'Marcenaria',
          `${safeNumber(summary?.cabinetry_count, 0)} modulos | ${formatNumber(summary?.cabinetry_linear_m, 1, ' m')}`,
          'Cabinetry segue no mesmo fluxo de browser, inspector e validacao por ambiente.',
          safeNumber(summary?.cabinetry_count, 0) > 0 ? 'ready' : 'pending'
        ),
      ],
    },
    {
      id: 'lares-readiness',
      label: 'Readiness',
      description: 'Leitura comercial, circulacao e colisao.',
      items: [
        readItem(
          'lares-circulation',
          'Circulacao',
          `${formatNumber(summary?.circulation_clearance_m, 2, ' m')} livre`,
          `${formatNumber(summary?.occupied_area_m2, 1, ' m2')} ocupados | ${formatNumber(summary?.available_area_m2, 1, ' m2')} disponiveis.`,
          safeNumber(summary?.circulation_clearance_m, 0) >= 0.9 ? 'ready' : 'warning'
        ),
        readItem(
          'lares-collisions',
          'Colisoes',
          `${safeNumber(summary?.collision_risk_count ?? summary?.collision_count, 0)} conflitos`,
          'Use o room browser para localizar os modulos antes da revisao final.',
          safeNumber(summary?.collision_risk_count ?? summary?.collision_count, 0) === 0 ? 'ready' : 'warning'
        ),
        readItem(
          'lares-rooms',
          'Contexto por ambiente',
          `${safeNumber(summary?.room_count, roomContexts.length)} rooms`,
          `${safeNumber(summary?.material_palette?.length, 0)} materiais | ${safeNumber(summary?.finish_palette?.length, 0)} acabamentos.`,
          safeNumber(summary?.room_count, roomContexts.length) > 0 ? 'ready' : 'pending'
        ),
      ],
    },
  ]
}

export function buildApoloBrowserSections(options: {
  systems: any[]
  selectedSystem: any | null
  panels: any[]
  inverters: any[]
  efficiency: any | null
  simulation: any | null
  topology: any | null
}): DisciplineBrowserSection[] {
  const system = options.selectedSystem
  const roofElementId = system?.id ? `${String(system.id)}_roof` : ''
  const alignment = options.topology?.alignment && typeof options.topology.alignment === 'object'
    ? options.topology.alignment
    : {}
  const costLink = options.topology?.cost_link && typeof options.topology.cost_link === 'object'
    ? options.topology.cost_link
    : {}
  const strings = Array.isArray(options.topology?.strings) ? options.topology.strings : []
  const inverterGroups = Array.isArray(options.topology?.inverter_groups) ? options.topology.inverter_groups : []

  return [
    {
      id: 'apolo-system',
      label: 'Sistema e cobertura',
      description: 'Entrada principal de sistema, telhado e readiness solar.',
      items: [
        system
          ? {
              id: `system:${String(system.id)}`,
              label: String(system.name || system.id),
              meta: `${formatNumber(system.roof_area_m2, 1, ' m2')} | ${formatNumber(system.total_capacity_kw, 3, ' kW')}`,
              detail: `Cobertura ativa | ${String(alignment.reference_module || 'manual')} -> Apolo -> ${String(costLink.scope || 'saturno')}.`,
              badge: 'ativo',
              tone: 'ready',
              elementId: roofElementId,
            }
          : readItem('apolo-empty-system', 'Sem sistema selecionado', '0 sistemas ativos', 'Crie um sistema solar para abrir a navegacao contextual.', 'pending'),
        readItem(
          'apolo-alignment',
          'Alinhamento',
          `${formatNumber(alignment.roof_tilt_deg, 0, ' deg')} tilt | ${formatNumber(alignment.roof_azimuth_deg, 0, ' deg')} azimute`,
          `Referencia ${String(alignment.reference_module || 'manual')} | face ${String(alignment.roof_face_id || 'roof_main')}`,
          options.systems.length > 0 ? 'ready' : 'pending'
        ),
      ],
    },
    {
      id: 'apolo-arrangement',
      label: 'Strings e grupos',
      description: 'Topologia basica real de strings, grupos de inversor e arranjo.',
      items: [
        ...firstItems(options.panels, 3).map((item) => ({
          id: `panel:${String(item?.id || 'PANEL')}`,
          label: String(item?.id || 'PANEL'),
          meta: `${formatNumber(item?.power_watts, 0, ' W')} | ${String(item?.string_id || 'sem string')}`,
          detail: `Tilt ${formatNumber(item?.tilt_angle, 0, ' deg')} | azimute ${formatNumber(item?.azimuth_angle, 0, ' deg')} | apoio ${String(item?.support_profile || 'rail')}`,
          elementId: String(item?.id || ''),
          tone: 'neutral' as const,
        })),
        ...firstItems(strings, 2).map((item) =>
          readItem(
            `string:${String(item?.string_id || 'STR')}`,
            String(item?.string_id || 'STR'),
            `${formatNumber(item?.dc_capacity_kw, 2, ' kWdc')} | ${formatNumber(item?.panel_count, 0, ' paineis')}`,
            `Face ${String(item?.roof_face_id || 'roof_main')} | tilt medio ${formatNumber(item?.avg_tilt_deg, 0, ' deg')}`,
            item?.panel_count ? 'ready' : 'pending'
          )
        ),
        ...firstItems(inverterGroups, 2).map((item) =>
          readItem(
            `group:${String(item?.group_id || 'INV_GROUP')}`,
            String(item?.group_id || 'INV_GROUP'),
            `${formatNumber(item?.ac_capacity_kw, 2, ' kWac')} | MPPT ${formatNumber(item?.mppt_channels, 0)}`,
            `${Array.isArray(item?.string_ids) ? item.string_ids.join(', ') : 'sem strings'} | DC/AC ${formatNumber(item?.dc_ac_ratio, 2)}`,
            item?.inverter_ids?.length ? 'ready' : 'pending'
          )
        ),
      ],
    },
    {
      id: 'apolo-readiness',
      label: 'Performance e custo',
      description: 'Feedback de eficiencia, geracao e leitura comercial.',
      items: [
        readItem(
          'apolo-efficiency',
          'Eficiencia',
          options.efficiency
            ? `${formatNumber(options.efficiency.overall_efficiency, 3)} overall`
            : 'Calculo pendente',
          options.efficiency
            ? `Painel base ${formatNumber(options.efficiency.base_panel_efficiency, 3)} | fator local ${formatNumber(options.efficiency.location_factor, 3)}`
            : 'Execute o calculo para consolidar o inspector tecnico do sistema.',
          options.efficiency ? 'ready' : 'pending'
        ),
        readItem(
          'apolo-generation',
          'Geracao',
          options.simulation
            ? `${formatNumber(options.simulation.annual_generation_kwh, 0, ' kWh/ano')}`
            : 'Simulacao pendente',
          options.simulation
            ? `Capacity factor ${formatNumber(options.simulation.capacity_factor, 3)} | pronto para leitura de custo em Saturno.`
            : 'Simule a geracao para fechar capacidade, performance e custo.',
          options.simulation ? 'ready' : 'pending'
        ),
        readItem(
          'apolo-cost',
          'Link Saturno',
          `${String(costLink.budget_group || 'solar_pv')} | ${formatNumber(costLink.capacity_kw, 2, ' kW')}`,
          `${formatNumber(costLink.panel_count, 0, ' paineis')} | ${formatNumber(costLink.inverter_count, 0, ' inversores')} | escopo ${String(costLink.scope || 'saturno')}`,
          costLink.panel_count ? 'ready' : 'pending'
        ),
      ],
    },
  ]
}
