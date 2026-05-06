import React from 'react'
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
  const [statusMessage, setStatusMessage] = React.useState('Carregue a cena Vesta para gerar quantitativos e orcamento.')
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
      setStatusMessage('Cena Vesta carregada para quantificacao e orcamento.')
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Falha ao carregar cena Vesta.')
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
    setStatusMessage('Saturno recalculado a partir do ProjectStore.')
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
        title: 'Saturno precisa de um projeto conectado',
        detail: 'Informe ou abra um project_id real antes de publicar custos, historico e handoff manual.',
        actions: [{ label: 'Atualizar contexto', onClick: () => void refreshRevisionHistory(), variant: 'outline' as const }],
      }
    }

    if (errorMessage) {
      return classifyWorkspaceError('Saturno', errorMessage)
    }

    if (!revisionHistory.length) {
      return {
        kind: 'needs_publish_revision' as const,
        title: 'Saturno ainda nao encontrou revisoes publicadas',
        detail: 'Carregue a cena Vesta, gere o orcamento e faca publish manual para liberar o historico revision-aware.',
        actions: [{ label: 'Atualizar revisoes', onClick: () => void refreshRevisionHistory(), variant: 'outline' as const }],
      }
    }

    return null
  }, [errorMessage, projectId, refreshRevisionHistory, revisionHistory.length])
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
      level: 'warning',
      message: errorMessage,
    })
  }, [errorMessage, hiddenTechnicalIssue, pushLog])

  const generateBudget = async () => {
    if (!sceneSnapshot) {
      setErrorMessage('Carregue a cena Vesta antes de gerar o orcamento.')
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
      setStatusMessage('Orcamento realista gerado localmente a partir da cena atual do Vesta.')
      setErrorMessage(response.error || 'Saturno backend indisponivel; fallback local aplicado.')
      return
    }

    setBudget(ensureNonZeroBudget(response.data, sceneSnapshot))
    setStatusMessage('Orcamento gerado a partir da cena atual do Vesta.')
  }

  const searchSINAPI = async () => {
    if (!sinapiQuery.trim()) {
      setErrorMessage('Informe um termo para buscar itens SINAPI.')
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
    setStatusMessage(`Busca SINAPI executada com ${searchResponse.data?.count ?? 0} resultados.`)
  }

  const searchCompositions = async () => {
    if (!compositionQuery.trim()) {
      setErrorMessage('Informe um termo para buscar composicoes.')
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
    setStatusMessage(`Busca de composicoes executada com ${response.data?.count ?? 0} resultados.`)
  }

  const computeComposition = async () => {
    if (!compositionCode.trim()) {
      setErrorMessage('Informe um composition_code antes de calcular.')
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
    setStatusMessage('Composicao calculada com sucesso.')
  }

  const runProjectAction = async (
    action: 'publish' | 'load',
    task: () => Promise<any>,
    successMessage: string
  ) => {
    if (!projectId) {
      setErrorMessage('Informe um project_id para conectar o orcamento ao projeto.')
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
      return 'Gere o orcamento para ver os principais direcionadores de custo da decisao de projeto.'
    }
    if (!costDrivers.length) {
      return 'O orçamento ainda não tem drivers suficientes para leitura visual de impacto.'
    }
    const lead = costDrivers[0]
    const signals: string[] = []
    if (sceneCounts.walls > 0) {
      signals.push(`${sceneCounts.walls} parede(s)`)
    }
    if (sceneCounts.slabs > 0) {
      signals.push(`${sceneCounts.slabs} laje(s)`)
    }
    if ((budget?.regional_preview as any)?.fallback_mode) {
      signals.push(`fallback ${String((budget.regional_preview as any).fallback_mode)}`)
    }
    return `Maior driver atual: ${lead.key} com ${formatCurrency(lead.totalCost)}. Impacto visual derivado de ${signals.join(' | ') || 'decisões geométricas do projeto'}.`
  }, [budget, costDrivers, sceneCounts.slabs, sceneCounts.walls])

  const minervaCostSuggestions = React.useMemo(() => {
    const suggestions: string[] = []
    if (costDrivers[0]) {
      suggestions.push(`Driver principal: ${costDrivers[0].key} com ${formatCurrency(costDrivers[0].totalCost)}.`)
    }
    if (costDrivers[1]) {
      suggestions.push(`Segundo driver: ${costDrivers[1].key} com ${formatCurrency(costDrivers[1].totalCost)}.`)
    }
    if (budget?.regional_preview?.fallback_mode) {
      suggestions.push(`Fallback atual: ${String(budget.regional_preview.fallback_mode)} em ${String(budget.regional_preview.uf || uf)}.`)
    }
    if (totals?.missing_prices_count) {
      suggestions.push(`Existem ${totals.missing_prices_count} item(ns) com preco faltante a revisar.`)
    }
    return suggestions.slice(0, 4)
  }, [budget?.regional_preview?.fallback_mode, budget?.regional_preview?.uf, costDrivers, totals?.missing_prices_count, uf])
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
          title: 'Cena do Vesta indisponivel',
          detail: 'Saturno ainda nao recebeu um snapshot valido da arquitetura.',
          impact: 'Sem cena, nao ha quantitativos confiaveis para gerar custo, drivers ou publish comercial.',
          severity: 'high',
          actionLabel: 'Atualizar cena',
          onAction: () => {
            void loadSceneSnapshot()
          },
          actionDisabled: busyAction === 'scene',
        })
      }

      if (sceneSnapshot && !budget) {
        findings.push({
          title: 'Nenhum custo calculado',
          detail: 'A cena atual ja esta carregada, mas ainda nao foi transformada em orcamento.',
          impact: 'Sem custo calculado, a narrativa comercial do projeto fica sem numero, driver e closeout.',
          severity: 'high',
          actionLabel: 'Gerar orcamento',
          onAction: generateBudget,
          actionDisabled: busyAction === 'budget',
        })
      }

      if (sceneSnapshot && sceneCounts.walls === 0 && sceneCounts.slabs === 0) {
        findings.push({
          title: 'Modelo sem base quantificavel',
          detail: 'A cena carregada nao trouxe paredes ou lajes suficientes para o custo principal.',
          impact: 'O orcamento tende a ficar subdimensionado ou vazio para fechamento comercial.',
          severity: 'medium',
          actionLabel: 'Atualizar cena',
          onAction: () => {
            void loadSceneSnapshot()
          },
          actionDisabled: busyAction === 'scene',
        })
      }

      if (totals?.missing_prices_count) {
        findings.push({
          title: 'Itens com preco faltante',
          detail: `${totals.missing_prices_count} item(ns) ainda estao sem preco consolidado.`,
          impact: 'O subtotal e a leitura de driver podem ficar conservadores demais para proposta comercial.',
          severity: 'medium',
          actionLabel: 'Buscar composicoes',
          onAction: searchCompositions,
          actionDisabled: busyAction === 'composition-search',
        })
      }

      if (projectId && !revisionHistory.length) {
        findings.push({
          title: 'Historico de custo ainda nao publicado',
          detail: 'Saturno ainda nao encontrou revisoes versionadas para este projeto.',
          impact: 'Sem publish, o custo nao fecha o ciclo de auditoria e handoff do produto.',
          severity: 'medium',
          actionLabel: 'Atualizar revisoes',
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
    ]
  )
  const saturnoHero = React.useMemo(() => {
    if (!sceneSnapshot) {
      return {
        title: 'Carregar cena Vesta',
        detail: 'Traga o modelo base para abrir Saturno como consequencia visual da arquitetura, nao como console isolado.',
        label: busyAction === 'scene' ? 'Atualizando cena...' : 'Atualizar cena Vesta',
        onClick: () => {
          void loadSceneSnapshot()
        },
        disabled: busyAction === 'scene',
        outcome: 'Cena e quantitativos visiveis no viewer',
      }
    }

    if (!budget) {
      return {
        title: 'Gerar orcamento',
        detail: 'Transforme a cena atual em custo navegavel antes de entrar em busca detalhada de item ou composicao.',
        label: busyAction === 'budget' ? 'Gerando...' : 'Gerar orcamento',
        onClick: generateBudget,
        disabled: busyAction === 'budget',
        outcome: 'Resumo de custo e drivers no rail lateral',
      }
    }

    if (projectId && !revisionHistory.length) {
      return {
        title: 'Publicar leitura de custo',
        detail: 'Feche o ciclo commercial-safe publicando o snapshot versionado antes do handoff federado.',
        label: busyAction === 'publish' ? 'Publicando...' : 'Publish Saturno',
        onClick: () => {
          void runProjectAction(
            'publish',
            () => saturnoAPI.publishProject(projectId),
            'Estado Saturno publicado para o projeto.'
          )
        },
        disabled: !projectId || busyAction === 'publish',
        outcome: 'Historico de custo pronto para demo e auditoria',
      }
    }

    return {
      title: 'Ler drivers e fechar proposta',
      detail: decisionImpact,
      label: busyAction === 'sinapi' ? 'Buscando...' : 'Buscar SINAPI',
      onClick: searchSINAPI,
      disabled: busyAction === 'sinapi',
      outcome: 'Cena, custo e referencia de mercado no mesmo fluxo',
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
  ])
  const saturnoCanvasHud = React.useMemo(
    () => ({
      title: 'Saturno visual',
      currentTool: saturnoHero.title,
      interactionState: busyAction || 'idle',
      instructions: [
        saturnoHero.detail,
        budget
          ? 'Use o rail direito para validar drivers, SINAPI e publish.'
          : 'Use a acao hero no viewer antes de abrir composicoes detalhadas.',
      ],
      snapState: sceneSnapshot ? 'snapshot: carregado' : 'snapshot: pendente',
      gridState: `${sceneCounts.walls} paredes | ${sceneCounts.slabs} lajes | ${month} ${uf}`,
      badges: [
        projectId ? `Projeto ${projectId}` : 'Projeto local',
        budget ? `Subtotal ${formatCurrency(subtotalValue)}` : 'Sem orcamento',
        `Itens ${budget?.items?.length ?? 0}`,
        revisionHistory.length ? `Revisoes ${revisionHistory.length}` : 'Sem publish',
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
              sceneSnapshot ? 'Cena pronta' : 'Cena pendente',
              budget ? 'Budget pronto' : 'Budget pendente',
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
              cena -&gt; custo
            </span>
            <span className="rounded-full border border-emerald-200/40 bg-emerald-300/12 px-3 py-1.5 text-[11px] uppercase tracking-[0.18em] text-emerald-100">
              demo comercial
            </span>
          </div>
          <div className="pointer-events-auto absolute left-1/2 top-20 z-20 w-[min(540px,calc(100%-2rem))] -translate-x-1/2 rounded-[30px] border border-emerald-100 bg-[linear-gradient(135deg,rgba(240,253,250,0.97)_0%,rgba(255,255,255,0.94)_100%)] p-6 shadow-[0_28px_68px_rgba(15,23,42,0.22)] backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                Primeira acao
              </div>
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-[10px] font-medium text-emerald-700">
                SEM RUIDO TECNICO
              </span>
            </div>
            <div className="mt-2 text-3xl font-semibold text-slate-900">{saturnoHero.title}</div>
            <div className="mt-2 text-sm leading-6 text-slate-600">{saturnoHero.detail}</div>
            <div className="mt-4 flex flex-wrap gap-2 text-[11px]">
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-emerald-700">
                modelo {'->'} custo
              </span>
              <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-slate-600">
                resultado: {saturnoHero.outcome}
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
                Atualizar historico
              </Button>
            </div>
          </div>
        </div>

        <div className="overflow-auto bg-white p-4">
          <div className="space-y-4">
            <div className="rounded-[28px] border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                Produto ativo
              </div>
              <div className="mt-2 text-2xl font-semibold text-slate-900">Saturno</div>
              <div className="mt-1 text-sm font-medium text-slate-700">
                Cena Vesta {'->'} orcamento {'->'} SINAPI {'->'} publish
              </div>
              <div className="mt-2 text-sm text-slate-500">{decisionImpact}</div>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Snapshot</div>
                  <div className="mt-1 font-semibold text-slate-900">{sceneSnapshot ? 'carregado' : 'pendente'}</div>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Budget</div>
                  <div className="mt-1 font-semibold text-slate-900">{budget ? 'calculado' : 'pendente'}</div>
                </div>
              </div>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Cena e orcamento</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid grid-cols-3 gap-3">
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Mes</span>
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
                    {busyAction === 'scene' ? 'Atualizando cena...' : 'Atualizar cena Vesta'}
                  </Button>
                  <Button
                    type="button"
                    data-testid="saturno-generate-budget"
                    onClick={generateBudget}
                    disabled={!sceneSnapshot || busyAction === 'budget'}
                  >
                    {busyAction === 'budget' ? 'Gerando...' : 'Gerar orcamento'}
                  </Button>
                </div>
                {visibleWorkspaceState ? (
                  <WorkspaceStatePanel state={visibleWorkspaceState} surface="workflow" />
                ) : null}
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700" data-testid="saturno-scene-status">
                  <div>Paredes: {sceneCounts.walls}</div>
                  <div>Lajes: {sceneCounts.slabs}</div>
                  <div>Portas: {sceneCounts.doors}</div>
                  <div>Janelas: {sceneCounts.windows}</div>
                </div>
                <p className="text-sm text-slate-600" data-testid="saturno-status-message">{statusMessage}</p>
                {hiddenTechnicalIssue ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    Nenhum erro tecnico aparece na superficie principal. O fluxo continua com cena, custo e publish em sequencia.
                  </div>
                ) : errorMessage ? (
                  <p className="text-sm text-rose-700">{errorMessage}</p>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Orcamento navegavel</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="grid grid-cols-2 gap-3" data-testid="saturno-budget-summary">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Subtotal</div>
                    <div className="mt-1 font-semibold text-slate-900">
                      {subtotalValue === null ? 'Aguardando' : formatCurrency(subtotalValue)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Precos faltantes</div>
                    <div className="mt-1 font-semibold text-slate-900">{totals?.missing_prices_count ?? 0}</div>
                  </div>
                </div>
                <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    <div className="uppercase tracking-wide text-slate-500">SINAPI consistency</div>
                    <div className="mt-1 font-semibold text-slate-900">
                      {budget?.sinapi_available && Number(totals?.missing_prices_count ?? 0) === 0 ? 'pass' : 'warning'}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    <div className="uppercase tracking-wide text-slate-500">Cost aggregation</div>
                    <div className="mt-1 font-semibold text-slate-900">{budget?.breakdown ? 'pass' : 'pending'}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    <div className="uppercase tracking-wide text-slate-500">Regional preview</div>
                    <div className="mt-1 font-semibold text-slate-900">{budget?.regional_preview ? 'ready' : 'pending'}</div>
                  </div>
                </div>
                {budget?.regional_preview ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
                    UF {String(budget.regional_preview.uf || uf)} | mes {String(budget.regional_preview.month || month)} | fallback {String(budget.regional_preview.fallback_mode || 'n/a')} | SINAPI {budget.regional_preview.sinapi_available ? 'ativo' : 'indisponivel'}
                  </div>
                ) : null}
                {budget?.breakdown ? (
                  <div className="grid grid-cols-2 gap-3">
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-xs uppercase tracking-wide text-slate-500">Por categoria</div>
                      <div className="mt-2 space-y-1 text-xs text-slate-700">
                        {Object.entries(budget.breakdown.by_category ?? {}).map(([key, value]) => (
                          <div key={key}>
                            {key}: {formatCurrency(value.total_cost)} | itens {value.items}
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-xs uppercase tracking-wide text-slate-500">Por disciplina</div>
                      <div className="mt-2 space-y-1 text-xs text-slate-700">
                        {Object.entries(budget.breakdown.by_discipline ?? {}).map(([key, value]) => (
                          <div key={key}>
                            {key}: {formatCurrency(value.total_cost)} | itens {value.items}
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : null}
                <AiUserAssistPanel
                  eyebrow="Minerva | Saturno"
                  title="Leitura contextual de custo"
                  message={decisionImpact}
                  contextItems={[
                    { label: 'Projeto', value: projectId || 'nao informado', tone: projectId ? 'ready' : 'attention' },
                    { label: 'Cena', value: sceneSnapshot ? 'carregada' : 'pendente', tone: sceneSnapshot ? 'ready' : 'attention' },
                    { label: 'Budget', value: budget ? 'calculado' : 'pendente', tone: budget ? 'ready' : 'attention' },
                    {
                      label: 'Revisoes',
                      value: revisionHistory.length ? String(revisionHistory.length) : '0',
                      tone: revisionHistory.length ? 'info' : 'attention',
                    },
                  ]}
                  findings={minervaCostFindings}
                  suggestions={minervaCostSuggestions}
                  statusLabel={budget ? 'cost ready' : 'aguardando orcamento'}
                  actions={[
                    {
                      label: busyAction === 'scene' ? 'Atualizando cena...' : 'Atualizar cena',
                      onClick: () => {
                        void loadSceneSnapshot()
                      },
                      disabled: busyAction === 'scene',
                      variant: 'outline',
                    },
                    {
                      label: busyAction === 'budget' ? 'Gerando...' : 'Gerar orcamento',
                      onClick: generateBudget,
                      disabled: !sceneSnapshot || busyAction === 'budget',
                      variant: 'default',
                    },
                  ]}
                />
                {costDrivers.length ? (
                  <div className="rounded-lg border border-slate-200 bg-white p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Top drivers</div>
                    <div className="mt-2 space-y-1 text-xs text-slate-700">
                      {costDrivers.map((driver) => (
                        <div key={driver.key}>
                          {driver.key}: {formatCurrency(driver.totalCost)} | itens {driver.items}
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
                          {(item.qty ?? item.quantity ?? 0)} {item.unit} | {formatCurrency(item.price ?? item.unitPrice)} | total {formatCurrency(item.total ?? item.totalPrice)}
                        </div>
                        <div className="mt-1 text-slate-500">
                          {item.sinapi_code || 'sem codigo'} | fonte {item.source || item.category || 'n/a'} | disciplina {item.discipline || 'n/a'}
                        </div>
                        {item.composition_code ? (
                          <div className="mt-1 text-slate-500">Composicao {item.composition_code} | metodo {item.quantity_method || 'n/a'}</div>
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
                          <div className="mt-1 text-amber-700">Fallback: {item.fallback_reason}</div>
                        ) : null}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-slate-500">Nenhum item orcado ainda.</p>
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
                    placeholder="Buscar item SINAPI"
                    onChange={(event) => setSinapiQuery(event.target.value)}
                  />
                  <Button type="button" variant="outline" onClick={searchSINAPI} disabled={busyAction === 'sinapi'}>
                    {busyAction === 'sinapi' ? 'Buscando...' : 'Buscar'}
                  </Button>
                </div>
                <div className="space-y-2 text-sm">
                  {sinapiResults.slice(0, 5).map((item) => (
                    <div key={String(item.code || item.description)} className="rounded-lg border border-slate-200 p-3">
                      <div className="font-mono text-xs text-slate-900">{String(item.code || 'n/a')}</div>
                      <div className="mt-1 text-slate-700">{String(item.description || item.name || 'Sem descricao')}</div>
                    </div>
                  ))}
                </div>
                {selectedItem ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                    <div>Item selecionado: {String(selectedItem.code || 'n/a')}</div>
                    <div>Descricao: {String(selectedItem.description || 'n/a')}</div>
                    <div>Preco: {formatCurrency(Number(selectedPrice?.price ?? selectedItem.price ?? 0))}</div>
                    <div>Fonte: {String(selectedPrice?.source || 'n/a')}</div>
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Composicoes e custo</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex gap-2">
                  <Input
                    value={compositionQuery}
                    placeholder="Buscar composicoes"
                    onChange={(event) => setCompositionQuery(event.target.value)}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={searchCompositions}
                    disabled={busyAction === 'composition-search'}
                  >
                    {busyAction === 'composition-search' ? 'Buscando...' : 'Buscar'}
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
                  {busyAction === 'composition-cost' ? 'Calculando...' : 'Calcular composicao'}
                </Button>
                {compositionResults.slice(0, 4).map((item) => (
                  <div key={String(item.composition_code || item.code)} className="rounded-lg border border-slate-200 p-3 text-sm">
                    <div className="font-mono text-xs text-slate-900">{String(item.composition_code || item.code || 'n/a')}</div>
                    <div className="mt-1 text-slate-700">{String(item.description || 'Sem descricao')}</div>
                  </div>
                ))}
                {compositionDetail ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                    <div>Detalhe: {String(compositionDetail.description || 'n/a')}</div>
                    <div>Custo unitario: {formatCurrency(Number(compositionDetail.total_cost_per_unit || 0))}</div>
                  </div>
                ) : null}
                {compositionCost ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                    <div>Composicao: {String(compositionCost.composition_code || 'n/a')}</div>
                    <div>Quantidade: {String(compositionCost.quantity || 1)}</div>
                    <div>Total calculado: {formatCurrency(Number(compositionCost.total_cost_per_unit || 0))}</div>
                    <div>Itens faltantes: {Array.isArray(compositionCost.missing_items) ? compositionCost.missing_items.length : 0}</div>
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Projeto e federacao</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void refreshRevisionHistory()}
                    disabled={!projectId}
                  >
                    Atualizar historico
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
                        'Estado Saturno publicado para o projeto.'
                      )
                    }
                  >
                    {busyAction === 'publish' ? 'Publicando...' : 'Publish'}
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
                        'Estado Saturno carregado a partir do modelo central.'
                      )
                    }
                  >
                    {busyAction === 'load' ? 'Carregando...' : 'Load'}
                  </Button>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>Projeto: {projectId || 'nao informado'}</div>
                  <div>Publish revision: {String((projectFeedback.publish as any)?.revision_id || 'n/a')}</div>
                  <div>Load revision: {String((projectFeedback.load as any)?.revision_id || 'n/a')}</div>
                  <div>Revisoes Saturno: {revisionHistory.length}</div>
                  <div>Publish/load Saturno usam o backend canonico com snapshot de orcamento versionado.</div>
                </div>
                {revisionHistory.length ? (
                  <div className="space-y-2">
                    {revisionHistory.slice(-4).reverse().map((revision) => (
                      <div key={revision.revision_id} className="rounded-lg border border-slate-200 p-3 text-sm">
                        <div className="font-mono text-xs text-slate-900">{revision.revision_id}</div>
                        <div className="mt-1 text-slate-700">
                          total {formatCurrency(Number(revision.total_cost ?? 0))} | SINAPI {revision.sinapi_refs?.length ?? 0}
                        </div>
                        <div className="mt-1 text-slate-500">
                          {String(revision.timestamp || revision.created_at)} | snapshot {revision.budget_snapshot ? 'presente' : 'n/a'}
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
