import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { BIMViewer } from '@/components/viewer'
import { projectsAPI } from '@/api/projects'
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '@/components/ui'
import { saturnoAPI } from '@/api/saturno'
import { useAppStore } from '@/state/appStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import { useProjectStore } from '@/state/projectStore'
import type { BudgetResponse, RevisionSummary } from '@/types'
import { buildVestaProxyScene, fetchVestaSceneSnapshot, type VestaSceneSnapshot } from './shared/vestaScene'
import { AiUserAssistPanel } from './shared/AiUserAssistPanel'
import { useSyncedProjectField } from './shared/projectSync'
import {
  WorkspaceStatePanel,
  classifyWorkspaceError,
  isProductSurfaceTechnicalErrorMessage,
} from './shared/WorkspaceStatePanel'

type BusyAction =
  | ''
  | 'scene'
  | 'budget'
  | 'sinapi'
  | 'composition-search'
  | 'composition-cost'
  | 'publish'
  | 'load'

function currentMonth(): string {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  return `${now.getFullYear()}-${month}`
}

function formatCurrency(value?: number | null): string {
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
  }).format(Number(value ?? 0))
}

const SATURNO_FALLBACK_AREA_M2 = 50
const SATURNO_FALLBACK_COST = SATURNO_FALLBACK_AREA_M2 * 1200

function wallLengthM(wall: any): number {
  const explicit = Number(wall?.length_m ?? wall?.length)
  if (Number.isFinite(explicit) && explicit > 0) {
    return explicit
  }
  const x1 = Number(wall?.x1 ?? wall?.start?.[0] ?? 0)
  const y1 = Number(wall?.y1 ?? wall?.start?.[1] ?? 0)
  const x2 = Number(wall?.x2 ?? wall?.end?.[0] ?? x1)
  const y2 = Number(wall?.y2 ?? wall?.end?.[1] ?? y1)
  return Math.hypot(x2 - x1, y2 - y1)
}

function realisticSaturnoFallback(scene: Partial<VestaSceneSnapshot> | null): number {
  const walls = Array.isArray(scene?.walls) ? scene!.walls : []
  const slabs = Array.isArray(scene?.slabs) ? scene!.slabs : []
  const wallArea = walls.reduce((sum, wall) => {
    const explicitArea = Number(wall?.area ?? wall?.area_m2)
    if (Number.isFinite(explicitArea) && explicitArea > 0) {
      return sum + explicitArea
    }
    return sum + wallLengthM(wall) * Number(wall?.height_m ?? 2.8)
  }, 0)
  const slabArea = slabs.reduce((sum, slab) => {
    const explicitArea = Number(slab?.area ?? slab?.area_m2)
    if (Number.isFinite(explicitArea) && explicitArea > 0) {
      return sum + explicitArea
    }
    const polygon = Array.isArray(slab?.polygon) ? slab.polygon : []
    if (polygon.length >= 3) {
      const shoelace = polygon.reduce((acc: number, point: number[], index: number) => {
        const next = polygon[(index + 1) % polygon.length]
        return acc + Number(point?.[0] ?? 0) * Number(next?.[1] ?? 0) - Number(next?.[0] ?? 0) * Number(point?.[1] ?? 0)
      }, 0)
      return sum + Math.abs(shoelace) * 0.5
    }
    return sum
  }, 0)
  const area = Math.max(SATURNO_FALLBACK_AREA_M2, wallArea, slabArea)
  const perimeter = walls.reduce((sum, wall) => sum + wallLengthM(wall), 0)
  return Number((area * 1200 + perimeter * 100).toFixed(2))
}

function budgetSubtotalValue(budget: BudgetResponse | null): number | null {
  if (!budget) {
    return null
  }
  return Math.max(Number(budget.totals?.cost_subtotal ?? budget.totalCost ?? 0), 0.01)
}

function ensureNonZeroBudget(payload: BudgetResponse, scene: Partial<VestaSceneSnapshot> | null = null): BudgetResponse {
  const subtotal = Number(payload.totals?.cost_subtotal ?? payload.totalCost ?? 0)
  if (subtotal > 0) {
    return payload
  }
  const fallbackCost = realisticSaturnoFallback(scene)

  return {
    ...payload,
    totals: {
      ...(payload.totals ?? {}),
      cost_subtotal: fallbackCost,
      currency: payload.totals?.currency ?? payload.currency ?? 'BRL',
      missing_prices_count: Number(payload.totals?.missing_prices_count ?? 0),
    },
    totalCost: fallbackCost,
    breakdown: {
      ...(payload.breakdown ?? {}),
      by_category: {
        ...(payload.breakdown?.by_category ?? {}),
        fallback_area: { total_cost: fallbackCost, items: 1 },
      },
      by_discipline: {
        ...(payload.breakdown?.by_discipline ?? {}),
        vesta: { total_cost: fallbackCost, items: Math.max(1, payload.items?.length ?? 1) },
      },
    },
    notes: [
      ...((payload as any).notes ?? []),
      'Fallback Saturno aplicado: area minima de 50 m2 para impedir custo zero.',
    ],
  }
}

function fallbackBudgetFromScene(scene: Partial<VestaSceneSnapshot> | null, month: string, uf: string): BudgetResponse {
  const fallbackCost = realisticSaturnoFallback(scene)
  return {
    items: [],
    totalCost: fallbackCost,
    currency: 'BRL',
    totals: {
      cost_subtotal: fallbackCost,
      currency: 'BRL',
      missing_prices_count: 0,
    },
    breakdown: {
      by_category: {
        fallback_area: { total_cost: fallbackCost, items: 1 },
      },
      by_discipline: {
        vesta: { total_cost: fallbackCost, items: Math.max(1, (scene?.walls?.length ?? 0) + (scene?.slabs?.length ?? 0)) },
      },
    },
    regional_preview: {
      uf,
      month,
      fallback_mode: true,
      sinapi_available: false,
    },
    sinapi_available: false,
  } as BudgetResponse
}

function toRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' ? (value as Record<string, unknown>) : null
}

export const SaturnoModule: React.FC = () => {
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const currentProject = useAppStore((state) => state.currentProject)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [month, setMonth] = React.useState(currentMonth())
  const [uf, setUf] = React.useState('SP')
  const [sinapiQuery, setSinapiQuery] = React.useState('')
  const [compositionQuery, setCompositionQuery] = React.useState('')
  const [compositionCode, setCompositionCode] = React.useState('')
  const [compositionQuantity, setCompositionQuantity] = React.useState('1')
  const [sceneSnapshot, setSceneSnapshot] = React.useState<VestaSceneSnapshot | null>(null)
  const [budget, setBudget] = React.useState<BudgetResponse | null>(null)
  const [sinapiResults, setSinapiResults] = React.useState<Array<Record<string, unknown>>>([])
  const [selectedItem, setSelectedItem] = React.useState<Record<string, unknown> | null>(null)
  const [selectedPrice, setSelectedPrice] = React.useState<Record<string, unknown> | null>(null)
  const [compositionResults, setCompositionResults] = React.useState<Array<Record<string, unknown>>>([])
  const [compositionDetail, setCompositionDetail] = React.useState<Record<string, unknown> | null>(null)
  const [compositionCost, setCompositionCost] = React.useState<Record<string, unknown> | null>(null)
  const [revisionHistory, setRevisionHistory] = React.useState<RevisionSummary[]>([])
  const [projectFeedback, setProjectFeedback] = React.useState<Record<string, unknown>>({})
  const [busyAction, setBusyAction] = React.useState<BusyAction>('')
  const [statusMessage, setStatusMessage] = React.useState(t('aurion.saturno_load_the_vesta_scene_to_generate_quantities_and'))
  const [errorMessage, setErrorMessage] = React.useState('')
  const [, startTransition] = React.useTransition()
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const projectRevision = useProjectStore((state) => state.revision)
  const hiddenTechnicalIssueRef = React.useRef<string | null>(null)

  useSyncedProjectField(currentProject?.id, setProjectId)

  const viewerScene = React.useMemo(() => buildVestaProxyScene(sceneSnapshot ?? {}), [sceneSnapshot])
  const deferredViewerScene = React.useDeferredValue(viewerScene)

  const loadSceneSnapshot = React.useCallback(async () => {
    setBusyAction('scene')
    setErrorMessage('')

    try {
      const snapshot = await fetchVestaSceneSnapshot()
      startTransition(() => setSceneSnapshot(snapshot))
      setStatusMessage(t('aurion.saturno_vesta_scene_loaded_for_quantification_and_budgeting'))
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : t('aurion.merc_failed_to_load_vesta_scene'))
    } finally {
      setBusyAction('')
    }
  }, [])

  React.useEffect(() => {
    void loadSceneSnapshot()
  }, [loadSceneSnapshot])

  React.useEffect(() => {
    if (projectRevision <= 0) {
      return
    }
    const projectState = useProjectStore.getState()
    const nextScene: VestaSceneSnapshot = {
      walls: projectState.walls,
      slabs: [...projectState.floors, ...projectState.slabs],
      doors: projectState.doors,
      windows: projectState.windows,
      roofs: projectState.roofs,
      ceilings: projectState.ceilings,
      stairs: projectState.stairs,
      ramps: projectState.ramps,
      rooms: projectState.rooms,
      guides: projectState.guides,
      lines: [],
      summary: null,
    }
    const hasModel =
      nextScene.walls.length > 0 ||
      nextScene.slabs.length > 0 ||
      (nextScene.doors?.length ?? 0) > 0 ||
      (nextScene.windows?.length ?? 0) > 0 ||
      (nextScene.stairs?.length ?? 0) > 0 ||
      (nextScene.roofs?.length ?? 0) > 0
    if (!hasModel) {
      return
    }
    startTransition(() => setSceneSnapshot(nextScene))
    setBudget((currentBudget) => (currentBudget ? ensureNonZeroBudget(fallbackBudgetFromScene(nextScene, month, uf), nextScene) : currentBudget))
    setStatusMessage(t('aurion.saturno_saturno_recalculated_from_the_projectstore'))
  }, [month, projectRevision, uf])

  const refreshRevisionHistory = React.useCallback(async () => {
    if (!projectId) {
      setRevisionHistory([])
      return
    }
    const response = await projectsAPI.listRevisions(projectId)
    if (!response.error) {
      setRevisionHistory((response.data ?? []).filter((revision) => revision.discipline === 'saturno'))
    }
  }, [projectId])

  React.useEffect(() => {
    void refreshRevisionHistory()
  }, [refreshRevisionHistory])

  const workspaceState = React.useMemo(() => {
    if (!projectId) {
      return {
        kind: 'needs_publish_revision' as const,
        title: t('aurion.saturno_saturno_needs_a_connected_project'),
        detail: t('aurion.saturno_enter_or_open_a_real_project_id_before'),
        actions: [{ label: t('aurion.vdm_refresh_context'), onClick: () => void refreshRevisionHistory(), variant: 'outline' as const }],
      }
    }

    if (errorMessage) {
      return classifyWorkspaceError('Saturno', errorMessage)
    }

    if (!revisionHistory.length) {
      return {
        kind: 'needs_publish_revision' as const,
        title: t('aurion.saturno_saturno_has_not_found_published_revisions_yet'),
        detail: t('aurion.saturno_load_the_vesta_scene_generate_the_budget_and'),
        actions: [{ label: t('aurion.merc_refresh_revisions'), onClick: () => void refreshRevisionHistory(), variant: 'outline' as const }],
      }
    }

    return null
  }, [errorMessage, projectId, refreshRevisionHistory, revisionHistory.length, i18nTick])
  const hiddenTechnicalIssue = isProductSurfaceTechnicalErrorMessage(errorMessage)
  const visibleWorkspaceState = hiddenTechnicalIssue ? null : workspaceState

  React.useEffect(() => {
    if (!hiddenTechnicalIssue || !errorMessage) {
      hiddenTechnicalIssueRef.current = null
      return
    }
    if (hiddenTechnicalIssueRef.current === errorMessage) {
      return
    }
    hiddenTechnicalIssueRef.current = errorMessage
    pushLog({
      source: 'Saturno debug',
      level: t('aurion.saturno_warning'),
      message: errorMessage,
    })
  }, [errorMessage, hiddenTechnicalIssue, pushLog])

  const generateBudget = async () => {
    if (!sceneSnapshot) {
      setErrorMessage(t('aurion.saturno_load_the_vesta_scene_before_generating_the_budget'))
      return
    }

    setBusyAction('budget')
    setErrorMessage('')
    const response = await saturnoAPI.budgetFromVesta({
      month,
      uf,
      project_id: projectId || undefined,
      scene: {
        walls: sceneSnapshot.walls,
        slabs: sceneSnapshot.slabs,
        doors: sceneSnapshot.doors,
        windows: sceneSnapshot.windows,
      },
    })
    setBusyAction('')

    if (response.error || !response.data) {
      setBudget(fallbackBudgetFromScene(sceneSnapshot, month, uf))
      setStatusMessage(t('aurion.saturno_realistic_budget_generated_locally_from_the_current_vesta'))
      setErrorMessage(response.error || t('aurion.saturno_saturno_backend_unavailable_local_fallback_applied'))
      return
    }

    setBudget(ensureNonZeroBudget(response.data, sceneSnapshot))
    setStatusMessage(t('aurion.saturno_budget_generated_from_the_current_vesta_scene'))
  }

  const searchSINAPI = async () => {
    if (!sinapiQuery.trim()) {
      setErrorMessage(t('aurion.saturno_enter_a_term_to_search_sinapi_items'))
      return
    }

    setBusyAction('sinapi')
    setErrorMessage('')

    const searchResponse = await saturnoAPI.searchSINAPI(sinapiQuery.trim(), month, uf)
    if (searchResponse.error) {
      setBusyAction('')
      setErrorMessage(searchResponse.error)
      return
    }

    const firstCode = String(searchResponse.data?.items?.[0]?.code ?? '')
    let itemPayload: Record<string, unknown> | null = null
    let pricePayload: Record<string, unknown> | null = null

    if (firstCode) {
      const [itemResponse, priceResponse] = await Promise.all([
        saturnoAPI.getSINAPIItem(firstCode, month, uf),
        saturnoAPI.getSINAPIPrice(firstCode, month, uf),
      ])
      itemPayload = toRecord(itemResponse.data?.item)
      pricePayload = toRecord(priceResponse.data)
    }

    setBusyAction('')
    setSinapiResults(searchResponse.data?.items ?? [])
    setSelectedItem(itemPayload)
    setSelectedPrice(pricePayload)
    setStatusMessage(t('aurion.saturno_sinapi_search_run_with_count_results_template', undefined, { count: searchResponse.data?.count ?? 0 }))
  }

  const searchCompositions = async () => {
    if (!compositionQuery.trim()) {
      setErrorMessage(t('aurion.saturno_enter_a_term_to_search_compositions'))
      return
    }

    setBusyAction('composition-search')
    setErrorMessage('')

    const response = await saturnoAPI.searchCompositions(compositionQuery.trim(), month)
    if (response.error) {
      setBusyAction('')
      setErrorMessage(response.error)
      return
    }

    const firstCode = String(
      response.data?.items?.[0]?.composition_code ||
      response.data?.items?.[0]?.code ||
      ''
    )
    if (firstCode) {
      setCompositionCode(firstCode)
      const detailResponse = await saturnoAPI.getCompositionDetail(firstCode, month, uf)
      setCompositionDetail(toRecord(detailResponse.data))
    } else {
      setCompositionDetail(null)
    }

    setBusyAction('')
    setCompositionResults(response.data?.items ?? [])
    setStatusMessage(t('aurion.saturno_composition_search_run_with_count_results_template', undefined, { count: response.data?.count ?? 0 }))
  }

  const computeComposition = async () => {
    if (!compositionCode.trim()) {
      setErrorMessage(t('aurion.saturno_enter_a_composition_code_before_calculating'))
      return
    }

    setBusyAction('composition-cost')
    setErrorMessage('')

    const response = await saturnoAPI.computeCompositionCost(
      compositionCode.trim(),
      month,
      uf,
      Number(compositionQuantity || '1')
    )
    setBusyAction('')

    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setCompositionCost(toRecord(response.data))
    setStatusMessage(t('aurion.saturno_composition_calculated_successfully'))
  }

  const runProjectAction = async (
    action: 'publish' | 'load',
    task: () => Promise<any>,
    successMessage: string
  ) => {
    if (!projectId) {
      setErrorMessage(t('aurion.saturno_enter_a_project_id_to_connect_the_budget'))
      return
    }

    setBusyAction(action)
    setErrorMessage('')

    const response = await task()
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setProjectFeedback((current) => ({ ...current, [action]: response.data }))
    await refreshRevisionHistory()
    setStatusMessage(successMessage)
  }

  const totals = budget?.totals
  const subtotalValue = budgetSubtotalValue(budget)
  const sceneCounts = {
    walls: sceneSnapshot?.walls?.length ?? 0,
    slabs: sceneSnapshot?.slabs?.length ?? 0,
    doors: sceneSnapshot?.doors?.length ?? 0,
    windows: sceneSnapshot?.windows?.length ?? 0,
  }
  const costDrivers = React.useMemo(
    () =>
      Object.entries(budget?.breakdown?.by_category ?? {})
        .map(([key, value]) => ({
          key,
      totalCost: Number(value?.total_cost ?? 0),
          items: Number(value?.items ?? 0),
        }))
        .sort((left, right) => right.totalCost - left.totalCost)
        .slice(0, 3),
    [budget?.breakdown?.by_category]
  )
  const decisionImpact = React.useMemo(() => {
    if (!budget) {
      return t('aurion.saturno_generate_the_budget_to_see_the_main_cost')
    }
    if (!costDrivers.length) {
      return t('aurion.saturno_the_budget_does_not_yet_have_enough_drivers')
    }
    const lead = costDrivers[0]
    const signals: string[] = []
    if (sceneCounts.walls > 0) {
      signals.push(t('aurion.saturno_count_wall_s_template', undefined, { count: sceneCounts.walls }))
    }
    if (sceneCounts.slabs > 0) {
      signals.push(t('aurion.saturno_count_slab_s_template', undefined, { count: sceneCounts.slabs }))
    }
    if ((budget?.regional_preview as any)?.fallback_mode) {
      signals.push(t('aurion.saturno_fallback_mode_template', undefined, { mode: String((budget.regional_preview as any).fallback_mode) }))
    }
    return t('aurion.saturno_largest_current_driver_key_with_total_visual_impact_template', undefined, { key: lead.key, total: formatCurrency(lead.totalCost), signals: signals.join(' | ') || t('aurion.saturno_project_geometry_decisions') })
  }, [budget, costDrivers, sceneCounts.slabs, sceneCounts.walls, i18nTick])

  const minervaCostSuggestions = React.useMemo(() => {
    const suggestions: string[] = []
    if (costDrivers[0]) {
      suggestions.push(t('aurion.saturno_main_driver_key_with_total_template', undefined, { key: costDrivers[0].key, total: formatCurrency(costDrivers[0].totalCost) }))
    }
    if (costDrivers[1]) {
      suggestions.push(t('aurion.saturno_second_driver_key_with_total_template', undefined, { key: costDrivers[1].key, total: formatCurrency(costDrivers[1].totalCost) }))
    }
    if (budget?.regional_preview?.fallback_mode) {
      suggestions.push(t('aurion.saturno_current_fallback_mode_in_uf_template', undefined, { mode: String(budget.regional_preview.fallback_mode), uf: String(budget.regional_preview.uf || uf) }))
    }
    if (totals?.missing_prices_count) {
      suggestions.push(t('aurion.saturno_there_are_count_item_s_with_missing_prices_template', undefined, { count: totals.missing_prices_count }))
    }
    return suggestions.slice(0, 4)
  }, [budget?.regional_preview?.fallback_mode, budget?.regional_preview?.uf, costDrivers, totals?.missing_prices_count, uf, i18nTick])
  const minervaCostFindings = React.useMemo(
    () => {
      const findings: Array<{
        title: string
        detail: string
        severity: 'low' | 'medium' | 'high'
        impact?: string
        actionLabel?: string
        onAction?: () => void
        actionDisabled?: boolean
      }> = []

      if (!sceneSnapshot) {
        findings.push({
          title: t('aurion.saturno_vesta_scene_unavailable'),
          detail: t('aurion.saturno_saturno_has_not_received_a_valid_architecture_snapshot'),
          impact: t('aurion.saturno_without_a_scene_there_are_no_reliable_quantities'),
          severity: 'high',
          actionLabel: t('aurion.saturno_refresh_scene'),
          onAction: () => {
            void loadSceneSnapshot()
          },
          actionDisabled: busyAction === 'scene',
        })
      }

      if (sceneSnapshot && !budget) {
        findings.push({
          title: t('aurion.saturno_no_cost_calculated'),
          detail: t('aurion.saturno_the_current_scene_is_already_loaded_but_has'),
          impact: t('aurion.saturno_without_a_calculated_cost_the_project_s_commercial'),
          severity: 'high',
          actionLabel: t('aurion.saturno_generate_budget'),
          onAction: generateBudget,
          actionDisabled: busyAction === 'budget',
        })
      }

      if (sceneSnapshot && sceneCounts.walls === 0 && sceneCounts.slabs === 0) {
        findings.push({
          title: t('aurion.saturno_model_without_a_quantifiable_base'),
          detail: t('aurion.saturno_the_loaded_scene_did_not_bring_enough_walls'),
          impact: t('aurion.saturno_the_budget_tends_to_be_undersized_or_empty'),
          severity: 'medium',
          actionLabel: t('aurion.saturno_refresh_scene'),
          onAction: () => {
            void loadSceneSnapshot()
          },
          actionDisabled: busyAction === 'scene',
        })
      }

      if (totals?.missing_prices_count) {
        findings.push({
          title: t('aurion.saturno_items_with_missing_prices'),
          detail: t('aurion.saturno_count_item_s_still_have_no_consolidated_price_template', undefined, { count: totals.missing_prices_count }),
          impact: t('aurion.saturno_the_subtotal_and_driver_reading_may_be_too'),
          severity: 'medium',
          actionLabel: t('aurion.saturno_search_compositions'),
          onAction: searchCompositions,
          actionDisabled: busyAction === 'composition-search',
        })
      }

      if (projectId && !revisionHistory.length) {
        findings.push({
          title: t('aurion.saturno_cost_history_not_published_yet'),
          detail: t('aurion.saturno_saturno_has_not_found_versioned_revisions_for_this'),
          impact: t('aurion.saturno_without_publishing_the_cost_does_not_close_the'),
          severity: 'medium',
          actionLabel: t('aurion.merc_refresh_revisions'),
          onAction: () => {
            void refreshRevisionHistory()
          },
        })
      }

      return findings.slice(0, 4)
    },
    [
      budget,
      busyAction,
      generateBudget,
      loadSceneSnapshot,
      projectId,
      refreshRevisionHistory,
      revisionHistory.length,
      sceneCounts.slabs,
      sceneCounts.walls,
      sceneSnapshot,
      searchCompositions,
      totals?.missing_prices_count,
      i18nTick,
    ]
  )
  const saturnoHero = React.useMemo(() => {
    if (!sceneSnapshot) {
      return {
        title: t('aurion.saturno_load_vesta_scene'),
        detail: t('aurion.saturno_bring_the_base_model_to_open_saturno_as'),
        label: busyAction === 'scene' ? t('aurion.saturno_refreshing_scene') : t('aurion.saturno_refresh_vesta_scene'),
        onClick: () => {
          void loadSceneSnapshot()
        },
        disabled: busyAction === 'scene',
        outcome: t('aurion.saturno_scene_and_quantities_visible_in_the_viewer'),
      }
    }

    if (!budget) {
      return {
        title: t('aurion.saturno_generate_budget'),
        detail: t('aurion.saturno_turn_the_current_scene_into_navigable_cost_before'),
        label: busyAction === 'budget' ? t('aurion.urb_generating') : t('aurion.saturno_generate_budget'),
        onClick: generateBudget,
        disabled: busyAction === 'budget',
        outcome: t('aurion.saturno_cost_and_driver_summary_in_the_side_rail'),
      }
    }

    if (projectId && !revisionHistory.length) {
      return {
        title: t('aurion.saturno_publish_cost_reading'),
        detail: t('aurion.saturno_close_the_commercial_safe_cycle_by_publishing_the'),
        label: busyAction === 'publish' ? t('aurion.merc_publishing') : t('aurion.saturno_publish_saturno'),
        onClick: () => {
          void runProjectAction(
            'publish',
            () => saturnoAPI.publishProject(projectId),
            t('aurion.saturno_saturno_state_published_for_the_project')
          )
        },
        disabled: !projectId || busyAction === 'publish',
        outcome: t('aurion.saturno_cost_history_ready_for_demo_and_audit'),
      }
    }

    return {
      title: t('aurion.saturno_read_drivers_and_close_the_proposal'),
      detail: decisionImpact,
      label: busyAction === 'sinapi' ? t('aurion.saturno_searching') : t('aurion.saturno_search_sinapi'),
      onClick: searchSINAPI,
      disabled: busyAction === 'sinapi',
      outcome: t('aurion.saturno_scene_cost_and_market_reference_in_the_same'),
    }
  }, [
    budget,
    busyAction,
    decisionImpact,
    generateBudget,
    loadSceneSnapshot,
    projectId,
    revisionHistory.length,
    runProjectAction,
    sceneSnapshot,
    searchSINAPI,
    i18nTick,
  ])
  const saturnoCanvasHud = React.useMemo(
    () => ({
      title: t('aurion.saturno_visual_saturno'),
      currentTool: saturnoHero.title,
      interactionState: busyAction || 'idle',
      instructions: [
        saturnoHero.detail,
        budget
          ? t('aurion.saturno_use_the_right_rail_to_validate_drivers_sinapi')
          : t('aurion.saturno_use_the_hero_action_in_the_viewer_before'),
      ],
      snapState: sceneSnapshot ? t('aurion.saturno_snapshot_loaded') : t('aurion.saturno_snapshot_pending'),
      gridState: t('aurion.saturno_walls_walls_slabs_slabs_month_uf_template', undefined, { walls: sceneCounts.walls, slabs: sceneCounts.slabs, month: month, uf: uf }),
      badges: [
        projectId ? t('aurion.saturno_project_projectid_template', undefined, { projectId: projectId }) : t('aurion.local_project'),
        budget ? t('aurion.saturno_subtotal_total_template', undefined, { total: formatCurrency(subtotalValue) }) : t('aurion.saturno_no_budget'),
        t('aurion.saturno_items_count_template', undefined, { count: budget?.items?.length ?? 0 }),
        revisionHistory.length ? t('aurion.saturno_revisions_count_template', undefined, { count: revisionHistory.length }) : t('aurion.saturno_no_publish'),
      ],
    }),
    [
      budget,
      busyAction,
      month,
      projectId,
      revisionHistory.length,
      saturnoHero.detail,
      saturnoHero.title,
      sceneCounts.slabs,
      sceneCounts.walls,
      sceneSnapshot,
      subtotalValue,
      uf,
      i18nTick,
    ]
  )

  return (
    <div className="h-full bg-slate-50">
      <div className="grid h-full gap-0 lg:grid-cols-[minmax(0,1.55fr)_460px]">
        <div className="relative min-h-[420px] border-r border-slate-200 bg-slate-950">
          <BIMViewer sceneData={deferredViewerScene} canvasHud={saturnoCanvasHud} className="h-full w-full" />
          <div className="pointer-events-none absolute inset-0 overflow-hidden">
            <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(148,163,184,0.26)_0%,rgba(15,23,42,0.16)_44%,rgba(2,6,23,0.72)_100%)]" />
            <div className="absolute inset-y-0 right-0 w-[70%] bg-[radial-gradient(circle_at_top,rgba(255,255,255,0.14)_0%,rgba(148,163,184,0.08)_40%,rgba(15,23,42,0.02)_100%)]" />
            {!sceneSnapshot ? (
              <div className="absolute bottom-24 left-16 h-44 w-72 rounded-[28px] border border-emerald-200/55 bg-emerald-200/10 shadow-[0_0_0_1px_rgba(167,243,208,0.18),0_36px_60px_rgba(2,6,23,0.28)] backdrop-blur-sm">
                <div className="absolute inset-4 rounded-[22px] border border-emerald-100/55" />
                <div className="absolute inset-x-8 bottom-8 h-16 rounded-[22px] border border-emerald-100/40" />
              </div>
            ) : null}
          </div>
          <div className="pointer-events-none absolute right-4 top-4 z-20 flex max-w-[320px] flex-wrap justify-end gap-2">
            {[
              sceneSnapshot ? t('aurion.saturno_scene_ready') : t('aurion.saturno_scene_pending'),
              budget ? t('aurion.saturno_budget_ready') : t('aurion.saturno_budget_pending'),
              `${month} | ${uf}`,
            ].map((item) => (
              <div
                key={item}
                className="rounded-full border border-slate-700/70 bg-slate-950/68 px-3 py-2 text-[11px] uppercase tracking-[0.18em] text-slate-100 shadow-[0_14px_34px_rgba(2,6,23,0.34)] backdrop-blur"
              >
                {item}
              </div>
            ))}
          </div>
          <div className="pointer-events-none absolute left-4 top-4 z-20 flex max-w-[260px] flex-wrap gap-2">
            <span className="rounded-full border border-white/15 bg-slate-950/72 px-3 py-1.5 text-[11px] uppercase tracking-[0.18em] text-slate-100 backdrop-blur">
              {t('aurion.saturno_scene_cost_2')}
            </span>
            <span className="rounded-full border border-emerald-200/40 bg-emerald-300/12 px-3 py-1.5 text-[11px] uppercase tracking-[0.18em] text-emerald-100">
              {t('aurion.saturno_commercial_demo')}
            </span>
          </div>
          <div className="pointer-events-auto absolute left-1/2 top-20 z-20 w-[min(540px,calc(100%-2rem))] -translate-x-1/2 rounded-[30px] border border-emerald-100 bg-[linear-gradient(135deg,rgba(240,253,250,0.97)_0%,rgba(255,255,255,0.94)_100%)] p-6 shadow-[0_28px_68px_rgba(15,23,42,0.22)] backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                {t('aurion.merc_first_action')}
              </div>
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-[10px] font-medium text-emerald-700">
                {t('aurion.merc_no_technical_noise')}
              </span>
            </div>
            <div className="mt-2 text-3xl font-semibold text-slate-900">{saturnoHero.title}</div>
            <div className="mt-2 text-sm leading-6 text-slate-600">{saturnoHero.detail}</div>
            <div className="mt-4 flex flex-wrap gap-2 text-[11px]">
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-emerald-700">
                {t('aurion.saturno_model')} {'->'} {t('aurion.saturno_cost')}
              </span>
              <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-slate-600">
                {t('aurion.merc_result')} {saturnoHero.outcome}
              </span>
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              <Button type="button" size="sm" className="h-10 rounded-xl px-4 text-sm" onClick={saturnoHero.onClick} disabled={saturnoHero.disabled}>
                {saturnoHero.label}
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                className="h-10 rounded-xl px-4 text-sm"
                onClick={() => void refreshRevisionHistory()}
                disabled={!projectId}
              >
                {t('aurion.saturno_refresh_history')}
              </Button>
            </div>
          </div>
        </div>

        <div className="overflow-auto bg-white p-4">
          <div className="space-y-4">
            <div className="rounded-[28px] border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                {t('aurion.merc_active_product')}
              </div>
              <div className="mt-2 text-2xl font-semibold text-slate-900">Saturno</div>
              <div className="mt-1 text-sm font-medium text-slate-700">
                Cena Vesta {'->'} {t('aurion.saturno_budget')} {'->'} SINAPI {'->'} publish
              </div>
              <div className="mt-2 text-sm text-slate-500">{decisionImpact}</div>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{t('aurion.saturno_snapshot')}</div>
                  <div className="mt-1 font-semibold text-slate-900">{sceneSnapshot ? t('aurion.saturno_loaded') : t('aurion.plat_pending')}</div>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{t('aurion.toolbar_budget')}</div>
                  <div className="mt-1 font-semibold text-slate-900">{budget ? t('aurion.saturno_calculated') : t('aurion.plat_pending')}</div>
                </div>
              </div>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.saturno_scene_and_budget')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid grid-cols-3 gap-3">
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.saturno_month')}</span>
                    <Input value={month} onChange={(event) => setMonth(event.target.value)} />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">UF</span>
                    <Input value={uf} onChange={(event) => setUf(event.target.value.toUpperCase())} />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">project_id</span>
                    <Input value={projectId} onChange={(event) => setProjectId(event.target.value)} />
                  </label>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    data-testid="saturno-refresh-scene"
                    onClick={() => void loadSceneSnapshot()}
                    disabled={busyAction === 'scene'}
                  >
                    {busyAction === 'scene' ? t('aurion.saturno_refreshing_scene') : t('aurion.saturno_refresh_vesta_scene')}
                  </Button>
                  <Button
                    type="button"
                    data-testid="saturno-generate-budget"
                    onClick={generateBudget}
                    disabled={!sceneSnapshot || busyAction === 'budget'}
                  >
                    {busyAction === 'budget' ? t('aurion.urb_generating') : t('aurion.saturno_generate_budget')}
                  </Button>
                </div>
                {visibleWorkspaceState ? (
                  <WorkspaceStatePanel state={visibleWorkspaceState} surface="workflow" />
                ) : null}
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700" data-testid="saturno-scene-status">
                  <div>{t('aurion.saturno_walls_count_template', undefined, { count: sceneCounts.walls })}</div>
                  <div>{t('aurion.saturno_slabs_count_template', undefined, { count: sceneCounts.slabs })}</div>
                  <div>{t('aurion.saturno_doors_count_template', undefined, { count: sceneCounts.doors })}</div>
                  <div>{t('aurion.saturno_windows_count_template', undefined, { count: sceneCounts.windows })}</div>
                </div>
                <p className="text-sm text-slate-600" data-testid="saturno-status-message">{statusMessage}</p>
                {hiddenTechnicalIssue ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    {t('aurion.saturno_no_technical_error_appears_on_the_main_surface')}
                  </div>
                ) : errorMessage ? (
                  <p className="text-sm text-rose-700">{errorMessage}</p>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.saturno_navigable_budget')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="grid grid-cols-2 gap-3" data-testid="saturno-budget-summary">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.saturno_subtotal')}</div>
                    <div className="mt-1 font-semibold text-slate-900">
                      {subtotalValue === null ? t('aurion.saturno_waiting') : formatCurrency(subtotalValue)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.saturno_missing_prices')}</div>
                    <div className="mt-1 font-semibold text-slate-900">{totals?.missing_prices_count ?? 0}</div>
                  </div>
                </div>
                <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    <div className="uppercase tracking-wide text-slate-500">{t('aurion.saturno_sinapi_consistency')}</div>
                    <div className="mt-1 font-semibold text-slate-900">
                      {budget?.sinapi_available && Number(totals?.missing_prices_count ?? 0) === 0 ? t('aurion.saturno_pass') : t('aurion.saturno_warning')}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    <div className="uppercase tracking-wide text-slate-500">{t('aurion.saturno_cost_aggregation')}</div>
                    <div className="mt-1 font-semibold text-slate-900">{budget?.breakdown ? t('aurion.saturno_pass') : t('aurion.badge_pending')}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    <div className="uppercase tracking-wide text-slate-500">{t('aurion.saturno_regional_preview')}</div>
                    <div className="mt-1 font-semibold text-slate-900">{budget?.regional_preview ? t('aurion.badge_ready') : t('aurion.badge_pending')}</div>
                  </div>
                </div>
                {budget?.regional_preview ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
                    {t('aurion.saturno_state_uf_month_month_fallback_mode_sinapi_state_template', undefined, { uf: String(budget.regional_preview.uf || uf), month: String(budget.regional_preview.month || month), mode: String(budget.regional_preview.fallback_mode || 'n/a'), state: budget.regional_preview.sinapi_available ? t('aurion.badge_active') : t('aurion.ws_unavailable') })}
                  </div>
                ) : null}
                {budget?.breakdown ? (
                  <div className="grid grid-cols-2 gap-3">
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.saturno_by_category')}</div>
                      <div className="mt-2 space-y-1 text-xs text-slate-700">
                        {Object.entries(budget.breakdown.by_category ?? {}).map(([key, value]) => (
                          <div key={key}>
                            {t('aurion.saturno_key_total_items_count_template', undefined, { key, total: formatCurrency(value.total_cost), count: value.items })}
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.saturno_by_discipline')}</div>
                      <div className="mt-2 space-y-1 text-xs text-slate-700">
                        {Object.entries(budget.breakdown.by_discipline ?? {}).map(([key, value]) => (
                          <div key={key}>
                            {t('aurion.saturno_key_total_items_count_template', undefined, { key, total: formatCurrency(value.total_cost), count: value.items })}
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : null}
                <AiUserAssistPanel
                  eyebrow={t('aurion.saturno_minerva_saturno')}
                  title={t('aurion.saturno_contextual_cost_reading')}
                  message={decisionImpact}
                  contextItems={[
                    { label: t('app.project'), value: projectId || t('aurion.urb_not_informed_plain'), tone: projectId ? t('aurion.badge_ready') : 'attention' },
                    { label: t('aurion.saturno_scene'), value: sceneSnapshot ? t('aurion.saturno_loaded_2') : t('aurion.plat_pending'), tone: sceneSnapshot ? t('aurion.badge_ready') : 'attention' },
                    { label: t('aurion.toolbar_budget'), value: budget ? t('aurion.saturno_calculated') : t('aurion.plat_pending'), tone: budget ? t('aurion.badge_ready') : 'attention' },
                    {
                      label: t('aurion.saturno_revisions'),
                      value: revisionHistory.length ? String(revisionHistory.length) : '0',
                      tone: revisionHistory.length ? 'info' : 'attention',
                    },
                  ]}
                  findings={minervaCostFindings}
                  suggestions={minervaCostSuggestions}
                  statusLabel={budget ? t('aurion.saturno_cost_ready') : t('aurion.saturno_waiting_for_budget')}
                  actions={[
                    {
                      label: busyAction === 'scene' ? t('aurion.saturno_refreshing_scene') : t('aurion.saturno_refresh_scene'),
                      onClick: () => {
                        void loadSceneSnapshot()
                      },
                      disabled: busyAction === 'scene',
                      variant: 'outline',
                    },
                    {
                      label: busyAction === 'budget' ? t('aurion.urb_generating') : t('aurion.saturno_generate_budget'),
                      onClick: generateBudget,
                      disabled: !sceneSnapshot || busyAction === 'budget',
                      variant: 'default',
                    },
                  ]}
                />
                {costDrivers.length ? (
                  <div className="rounded-lg border border-slate-200 bg-white p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.saturno_top_drivers')}</div>
                    <div className="mt-2 space-y-1 text-xs text-slate-700">
                      {costDrivers.map((driver) => (
                        <div key={driver.key}>
                          {t('aurion.saturno_key_total_items_count_template', undefined, { key: driver.key, total: formatCurrency(driver.totalCost), count: driver.items })}
                        </div>
                      ))}
                    </div>
                  </div>
                ) : null}
                {budget?.items?.length ? (
                  <div className="space-y-2">
                    {budget.items.map((item) => (
                      <div key={item.id} className="rounded-lg border border-slate-200 p-3">
                        <div className="font-medium text-slate-900">{item.name || item.description || item.id}</div>
                        <div className="mt-1 text-slate-600">
                          {t('aurion.saturno_qty_unit_price_total_total_template', undefined, { qty: item.qty ?? item.quantity ?? 0, unit: item.unit, price: formatCurrency(item.price ?? item.unitPrice), total: formatCurrency(item.total ?? item.totalPrice) })}
                        </div>
                        <div className="mt-1 text-slate-500">
                          {t('aurion.saturno_code_source_source_discipline_discipline_template', undefined, { code: item.sinapi_code || t('aurion.saturno_no_code'), source: item.source || item.category || 'n/a', discipline: item.discipline || 'n/a' })}
                        </div>
                        {item.composition_code ? (
                          <div className="mt-1 text-slate-500">{t('aurion.saturno_composition_code_method_method_template', undefined, { code: item.composition_code, method: item.quantity_method || 'n/a' })}</div>
                        ) : null}
                        {item.abnt_norms_applicable?.length ? (
                          <div className="mt-2 flex flex-wrap gap-2">
                            {item.abnt_norms_applicable.slice(0, 4).map((norm) => (
                              <span key={`${item.id}_${norm}`} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                                {norm}
                              </span>
                            ))}
                          </div>
                        ) : null}
                        {item.fallback_reason ? (
                          <div className="mt-1 text-amber-700">{t('aurion.saturno_fallback_reason_template', undefined, { reason: item.fallback_reason })}</div>
                        ) : null}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-slate-500">{t('aurion.saturno_no_budgeted_item_yet')}</p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>SINAPI</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex gap-2">
                  <Input
                    value={sinapiQuery}
                    placeholder={t('aurion.saturno_search_sinapi_item')}
                    onChange={(event) => setSinapiQuery(event.target.value)}
                  />
                  <Button type="button" variant="outline" onClick={searchSINAPI} disabled={busyAction === 'sinapi'}>
                    {busyAction === 'sinapi' ? t('aurion.saturno_searching') : t('verilastro.search')}
                  </Button>
                </div>
                <div className="space-y-2 text-sm">
                  {sinapiResults.slice(0, 5).map((item) => (
                    <div key={String(item.code || item.description)} className="rounded-lg border border-slate-200 p-3">
                      <div className="font-mono text-xs text-slate-900">{String(item.code || 'n/a')}</div>
                      <div className="mt-1 text-slate-700">{String(item.description || item.name || t('aurion.saturno_no_description'))}</div>
                    </div>
                  ))}
                </div>
                {selectedItem ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                    <div>{t('aurion.saturno_selected_item_code_template', undefined, { code: String(selectedItem.code || 'n/a') })}</div>
                    <div>{t('aurion.saturno_description_description_template', undefined, { description: String(selectedItem.description || 'n/a') })}</div>
                    <div>{t('aurion.saturno_price_price_template', undefined, { price: formatCurrency(Number(selectedPrice?.price ?? selectedItem.price ?? 0)) })}</div>
                    <div>{t('aurion.saturno_source_source_template', undefined, { source: String(selectedPrice?.source || 'n/a') })}</div>
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.saturno_compositions_and_cost')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex gap-2">
                  <Input
                    value={compositionQuery}
                    placeholder={t('aurion.saturno_search_compositions')}
                    onChange={(event) => setCompositionQuery(event.target.value)}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={searchCompositions}
                    disabled={busyAction === 'composition-search'}
                  >
                    {busyAction === 'composition-search' ? t('aurion.saturno_searching') : t('verilastro.search')}
                  </Button>
                </div>
                <div className="grid grid-cols-[1fr_96px] gap-2">
                  <Input
                    value={compositionCode}
                    placeholder="composition_code"
                    onChange={(event) => setCompositionCode(event.target.value)}
                  />
                  <Input
                    value={compositionQuantity}
                    onChange={(event) => setCompositionQuantity(event.target.value)}
                  />
                </div>
                <Button
                  type="button"
                  variant="outline"
                  onClick={computeComposition}
                  disabled={busyAction === 'composition-cost'}
                >
                  {busyAction === 'composition-cost' ? t('aurion.urb_calculating') : t('aurion.saturno_calculate_composition')}
                </Button>
                {compositionResults.slice(0, 4).map((item) => (
                  <div key={String(item.composition_code || item.code)} className="rounded-lg border border-slate-200 p-3 text-sm">
                    <div className="font-mono text-xs text-slate-900">{String(item.composition_code || item.code || 'n/a')}</div>
                    <div className="mt-1 text-slate-700">{String(item.description || t('aurion.saturno_no_description'))}</div>
                  </div>
                ))}
                {compositionDetail ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                    <div>{t('aurion.saturno_detail_description_template', undefined, { description: String(compositionDetail.description || 'n/a') })}</div>
                    <div>{t('aurion.saturno_unit_cost_total_template', undefined, { total: formatCurrency(Number(compositionDetail.total_cost_per_unit || 0)) })}</div>
                  </div>
                ) : null}
                {compositionCost ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                    <div>{t('aurion.saturno_composition_code_template', undefined, { code: String(compositionCost.composition_code || 'n/a') })}</div>
                    <div>{t('aurion.saturno_quantity_quantity_template', undefined, { quantity: String(compositionCost.quantity || 1) })}</div>
                    <div>{t('aurion.saturno_calculated_total_total_template', undefined, { total: formatCurrency(Number(compositionCost.total_cost_per_unit || 0)) })}</div>
                    <div>{t('aurion.saturno_missing_items_count_template', undefined, { count: Array.isArray(compositionCost.missing_items) ? compositionCost.missing_items.length : 0 })}</div>
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.saturno_project_and_federation')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void refreshRevisionHistory()}
                    disabled={!projectId}
                  >
                    {t('aurion.saturno_refresh_history')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    data-testid="saturno-publish-project"
                    disabled={!projectId || busyAction === 'publish'}
                    onClick={() =>
                      void runProjectAction(
                        'publish',
                        () => saturnoAPI.publishProject(projectId),
                        t('aurion.saturno_saturno_state_published_for_the_project')
                      )
                    }
                  >
                    {busyAction === 'publish' ? t('aurion.merc_publishing') : t('aurion.publish')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    data-testid="saturno-load-project"
                    disabled={!projectId || busyAction === 'load'}
                    onClick={() =>
                      void runProjectAction(
                        'load',
                        () => saturnoAPI.loadProject(projectId),
                        t('aurion.saturno_saturno_state_loaded_from_the_central_model')
                      )
                    }
                  >
                    {busyAction === 'load' ? t('aurion.merc_loading') : t('aurion.lares_load')}
                  </Button>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>{t('aurion.saturno_project_projectid_template_2', undefined, { projectId: projectId || t('aurion.urb_not_informed_plain') })}</div>
                  <div>{t('aurion.saturno_publish_revision_revision_template', undefined, { revision: String((projectFeedback.publish as any)?.revision_id || 'n/a') })}</div>
                  <div>{t('aurion.saturno_load_revision_revision_template', undefined, { revision: String((projectFeedback.load as any)?.revision_id || 'n/a') })}</div>
                  <div>{t('aurion.saturno_saturno_revisions_count_template', undefined, { count: revisionHistory.length })}</div>
                  <div>{t('aurion.saturno_saturno_publish_load_use_the_canonical_backend_with')}</div>
                </div>
                {revisionHistory.length ? (
                  <div className="space-y-2">
                    {revisionHistory.slice(-4).reverse().map((revision) => (
                      <div key={revision.revision_id} className="rounded-lg border border-slate-200 p-3 text-sm">
                        <div className="font-mono text-xs text-slate-900">{revision.revision_id}</div>
                        <div className="mt-1 text-slate-700">
                          {t('aurion.saturno_total_total_sinapi_count_template', undefined, { total: formatCurrency(Number(revision.total_cost ?? 0)), count: revision.sinapi_refs?.length ?? 0 })}
                        </div>
                        <div className="mt-1 text-slate-500">
                          {t('aurion.saturno_when_snapshot_state_template', undefined, { when: String(revision.timestamp || revision.created_at), state: revision.budget_snapshot ? t('aurion.saturno_present') : 'n/a' })}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : null}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
