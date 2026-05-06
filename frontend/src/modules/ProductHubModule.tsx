import React from 'react'
import type { BillingCycle, BillingPlan, LicensingPlan, LicensingShell } from '@/api/licensing'
import { licensingAPI } from '@/api/licensing'
import { useAppStore } from '@/state/appStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import type { ModuleType, Project } from '@/types'
import {
  createLicensingState,
  loadLicensingState,
  saveLicensingState,
  type LicensingStateModel,
} from '@/state/licensingState'
import {
  DEMO_DEFINITIONS,
  DISCIPLINE_DEFINITIONS,
  HERO_ACTION_DEFINITIONS,
  PLAN_COMPARISON_FEATURES,
  PROMOTION_DEFINITIONS,
  SUBSCRIPTION_DEFINITIONS,
  CONTROLLED_DEMO_SCRIPT,
  type DisciplineDefinition,
} from './productHubConfig'
import {
  DisciplineCard,
  PlanComparisonLite,
  ProjectEntryWorkbench,
  PromotionBanner,
  SubscriptionCard,
} from '@/components/hub'
import { aurionBrand, type LinkStatus } from '@/theme/aurionBrand'
import { getModulePresentation } from '@/app/modulePresentation'
import { clearForcedPanelParam } from '@/app/shellNavigation'
import { apiClient } from '@/api/client'
import { projectsAPI, mapProjectRecordToAppProject } from '@/api/projects'
import { markOnboardingCompleted } from '@/state/onboardingState'
import { SmallBimEditorDemo } from './shared/SmallBimEditorDemo'
import { templatesAPI, type ExampleTemplateSummary } from '@/api/templates'
import {
  clearPendingVestaSeed,
  savePendingVestaSeed,
  type VestaSceneSeed,
} from './shared/vestaSeedBridge'
import { catalogAPI } from '@/api/catalog'
import { vestaAPI } from '@/api/vesta'

type LicensingEnvelope = Awaited<ReturnType<typeof licensingAPI.getLicensingStatus>>
type DisciplineActionKind =
  | 'start_project'
  | 'start_trial'
  | 'upgrade_plan'
  | 'included'
  | 'unavailable'
  | 'awaiting_payment'

type HubEntryPhase =
  | 'idle'
  | 'creating_project'
  | 'opening_workspace'
  | 'loading_canvas'
  | 'fallback'
  | 'error'

interface HubEntryState {
  phase: HubEntryPhase
  title: string
  detail: string
}

const BILLING_CUSTOMER_FALLBACK = {
  name: 'Aurion BIM Customer',
  email: 'billing@aurion.local',
  cpfCnpj: '00000000000',
}

const BILLING_CYCLE_OPTIONS: BillingCycle[] = ['monthly', 'quarterly', 'yearly']

const PLAN_ORDER: Record<LicensingPlan, number> = {
  trial: 0,
  starter: 1,
  pro: 2,
  enterprise: 3,
}

function isPlanEligible(currentPlan: LicensingPlan, minPlan: LicensingPlan): boolean {
  return PLAN_ORDER[currentPlan] >= PLAN_ORDER[minPlan]
}

function statusText(status: DisciplineDefinition['status']): string {
  if (status === 'active') {
    return 'Ativo'
  }
  if (status === 'beta') {
    return 'Beta'
  }
  return 'Em preparacao'
}

function billingCycleLabel(cycle: BillingCycle): string {
  if (cycle === 'quarterly') {
    return 'Trimestral'
  }
  if (cycle === 'yearly') {
    return 'Anual'
  }
  return 'Mensal'
}

function formatCurrency(amount: number | null, currency = 'BRL'): string {
  if (amount === null || !Number.isFinite(amount)) {
    return 'n/a'
  }
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency,
    maximumFractionDigits: 2,
  }).format(amount)
}

function formatDate(dateText: string | null): string {
  if (!dateText) {
    return 'n/a'
  }
  const parsed = new Date(dateText)
  if (Number.isNaN(parsed.getTime())) {
    return dateText
  }
  return new Intl.DateTimeFormat('pt-BR').format(parsed)
}

function explicitEntitlement(
  discipline: DisciplineDefinition,
  shell: LicensingShell
): boolean | null {
  const value = shell.entitlements?.[discipline.moduleId]
  if (typeof value === 'boolean') {
    return value
  }
  return null
}

function isDisciplineAvailable(
  discipline: DisciplineDefinition,
  shell: LicensingShell
): boolean {
  const explicit = explicitEntitlement(discipline, shell)
  if (explicit !== null) {
    return explicit
  }
  if (shell.licensed_modules.includes(discipline.moduleId)) {
    return true
  }
  if (discipline.trialEligible && shell.trial_active) {
    return true
  }
  return isPlanEligible(shell.plan, discipline.minPlan)
}

function disciplinePlanLabel(
  discipline: DisciplineDefinition,
  shell: LicensingShell
): string {
  if (isDisciplineAvailable(discipline, shell)) {
    return 'modulo incluido no plano atual'
  }
  if (!shell.trial_active && discipline.trialEligible) {
    return 'trial disponivel para este modulo'
  }
  if (discipline.status === 'coming_soon') {
    return 'modulo premium em disponibilidade gradual'
  }
  return `upgrade para plano ${discipline.minPlan}`
}

function disciplineActionKind(
  discipline: DisciplineDefinition,
  shell: LicensingShell
): DisciplineActionKind {
  const available = isDisciplineAvailable(discipline, shell)
  if (available && discipline.targetModule) {
    return 'start_project'
  }
  if (available) {
    return 'included'
  }
  if (shell.payment_status === 'pending_payment') {
    return 'awaiting_payment'
  }
  if (discipline.status === 'coming_soon') {
    return 'unavailable'
  }
  if (!shell.trial_active && discipline.trialEligible) {
    return 'start_trial'
  }
  return 'upgrade_plan'
}

function disciplineActionLabel(
  discipline: DisciplineDefinition,
  shell: LicensingShell
): string {
  const action = disciplineActionKind(discipline, shell)
  if (action === 'start_project') {
    return 'Abrir modulo'
  }
  if (action === 'start_trial') {
    return 'Iniciar trial'
  }
  if (action === 'included') {
    return 'Modulo incluido'
  }
  if (action === 'unavailable') {
    return 'Modulo indisponivel'
  }
  if (action === 'awaiting_payment') {
    return 'Aguardando pagamento'
  }
  return 'Atualizar plano'
}

function subscriptionCtaLabel(
  subscriptionPlan: LicensingPlan,
  currentPlan: LicensingPlan,
  trialActive: boolean,
  paymentStatus: LicensingShell['payment_status']
): string {
  if (paymentStatus === 'pending_payment') {
    return 'Aguardando pagamento'
  }
  if (paymentStatus === 'overdue') {
    return subscriptionPlan === currentPlan ? 'Regularizar plano' : 'Trocar e regularizar'
  }
  if (paymentStatus === 'canceled') {
    return subscriptionPlan === currentPlan ? 'Reativar plano' : 'Trocar plano'
  }
  if (subscriptionPlan === currentPlan) {
    return 'Plano atual'
  }
  if (subscriptionPlan === 'trial' && trialActive) {
    return 'Trial ativo'
  }
  if (PLAN_ORDER[currentPlan] > PLAN_ORDER[subscriptionPlan]) {
    return 'Plano incluido'
  }
  if (subscriptionPlan === 'enterprise') {
    return 'Solicitar contato'
  }
  return 'Atualizar plano'
}

function commercialStatusLabel(status: LicensingShell['commercial_status']): string {
  const normalized = String(status || '').toLowerCase()
  if (normalized === 'dev') {
    return 'modo dev local'
  }
  if (normalized === 'active_subscription') {
    return 'assinatura ativa'
  }
  if (normalized === 'pending_payment') {
    return 'pagamento pendente'
  }
  if (normalized === 'overdue') {
    return 'pagamento vencido'
  }
  if (normalized === 'canceled') {
    return 'assinatura cancelada'
  }
  if (normalized === 'inactive') {
    return 'inativo'
  }
  return 'trial'
}

function cloneSeedForProject(
  seed: VestaSceneSeed,
  projectId: string,
  projectName: string
): VestaSceneSeed {
  return {
    ...seed,
    project: {
      ...seed.project,
      id: projectId,
      name: projectName,
    },
  }
}

const RECENT_PROJECTS_STORAGE_KEY = 'aurion_recent_projects_v1'
const RECENT_PROJECT_LIMIT = 5

function loadRecentProjects(): Project[] {
  if (typeof window === 'undefined') {
    return []
  }
  try {
    const raw = window.localStorage.getItem(RECENT_PROJECTS_STORAGE_KEY)
    if (!raw) {
      return []
    }
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) {
      return []
    }
    return parsed
      .filter((item) => item && typeof item === 'object')
      .map((item) => mapProjectRecordToAppProject(item as Record<string, unknown>))
      .slice(0, RECENT_PROJECT_LIMIT)
  } catch {
    return []
  }
}

function saveRecentProjects(projects: Project[]) {
  if (typeof window === 'undefined') {
    return
  }
  window.localStorage.setItem(
    RECENT_PROJECTS_STORAGE_KEY,
    JSON.stringify(
      projects.slice(0, RECENT_PROJECT_LIMIT).map((project) => ({
        id: project.id,
        project_id: project.id,
        name: project.name,
        description: project.description,
        created_at: project.createdAt,
        updated_at: project.updatedAt,
        tenant_id: project.tenantId,
      }))
    )
  )
}

function upsertRecentProject(project: Project): Project[] {
  const nextProjects = [
    project,
    ...loadRecentProjects().filter((item) => item.id !== project.id),
  ].slice(0, RECENT_PROJECT_LIMIT)
  saveRecentProjects(nextProjects)
  return nextProjects
}

export const ProductHubModule: React.FC = () => {
  const setActiveModule = useAppStore((state) => state.setActiveModule)
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const setEditMode = useAppStore((state) => state.setEditMode)
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const pushToast = useRuntimeFeedbackStore((state) => state.pushToast)

  const [licensingState, setLicensingState] = React.useState<LicensingStateModel>(() =>
    loadLicensingState()
  )
  const [source, setSource] = React.useState<'api' | 'fallback' | 'local'>('local')
  const [selectedBillingCycle, setSelectedBillingCycle] = React.useState<BillingCycle>('monthly')
  const [statusMessage, setStatusMessage] = React.useState('')
  const [logoError, setLogoError] = React.useState(false)
  const [iconError, setIconError] = React.useState(false)
  const [heroError, setHeroError] = React.useState(false)
  const [exampleTemplates, setExampleTemplates] = React.useState<ExampleTemplateSummary[]>([])
  const [templatesLoading, setTemplatesLoading] = React.useState(false)
  const [templatesError, setTemplatesError] = React.useState('')
  const [outdoorCatalogCount, setOutdoorCatalogCount] = React.useState(0)
  const [recentProjects, setRecentProjects] = React.useState<Project[]>(() => loadRecentProjects())
  const [entryState, setEntryState] = React.useState<HubEntryState>({
    phase: 'idle',
    title: '',
    detail: '',
  })

  const setEntryFeedback = React.useCallback((phase: HubEntryPhase, title: string, detail: string) => {
    setEntryState({
      phase,
      title,
      detail,
    })
  }, [])

  const clearEntryFeedback = React.useCallback(() => {
    setEntryState({
      phase: 'idle',
      title: '',
      detail: '',
    })
  }, [])

  const openModuleFromHub = React.useCallback(
    (moduleId: ModuleType) => {
      if (!moduleId) {
        return
      }
      markOnboardingCompleted()
      clearForcedPanelParam()
      setActiveModule(moduleId)
    },
    [setActiveModule]
  )

  const beginCanvasEntryTransition = React.useCallback((label: string, detail: string) => {
    const shell = useWorkspaceShellStore.getState()
    shell.startEntryTransition({
      label,
      detail,
      targetModule: 'vesta',
    })
    shell.setInteractionState('idle')
  }, [])

  const finishCanvasEntryTransition = React.useCallback(() => {
    window.setTimeout(() => {
      const shell = useWorkspaceShellStore.getState()
      shell.completeEntryTransition()
      shell.setWorkflowMode('modeling')
      shell.setInteractionState('tool_selected')
      shell.setFocusMode(true)
    }, 220)
  }, [])

  const cancelCanvasEntryTransition = React.useCallback(() => {
    const shell = useWorkspaceShellStore.getState()
    shell.completeEntryTransition()
    shell.setWorkflowMode('project')
    shell.setInteractionState('idle')
    shell.setFocusMode(false)
  }, [])

  const updateLicensingState = React.useCallback((nextState: LicensingStateModel) => {
    setLicensingState(nextState)
    saveLicensingState(nextState)
  }, [])

  const applyEnvelope = React.useCallback(
    (result: LicensingEnvelope, fallbackMessage?: string) => {
      const next = createLicensingState(result.shell, {
        loading: false,
        error: result.error ?? null,
      })
      updateLicensingState(next)
      setSource(result.source)
      if (next.billing_cycle) {
        setSelectedBillingCycle(next.billing_cycle)
      }
      if (result.source === 'fallback' && fallbackMessage) {
        setStatusMessage(fallbackMessage)
      }
    },
    [updateLicensingState]
  )

  const refreshLicensingStatus = React.useCallback(async () => {
    setLicensingState((previous) => ({ ...previous, loading: true, error: null }))
    const result = await licensingAPI.getLicensingStatus()
    applyEnvelope(result, 'Licensing API indisponivel. Fallback local aplicado.')
    return result
  }, [applyEnvelope])

  const checkEntitlement = React.useCallback(
    async (moduleId: string): Promise<boolean> => {
      const entitlement = await licensingAPI.checkEntitlement({ module: moduleId })
      setLicensingState((previous) => {
        const next = {
          ...previous,
          entitlements: {
            ...previous.entitlements,
            [moduleId]: entitlement.allowed,
          },
          error: null,
        }
        saveLicensingState(next)
        return next
      })
      return entitlement.allowed
    },
    []
  )

  const handleStartTrial = React.useCallback(async () => {
    setLicensingState((previous) => ({ ...previous, loading: true, error: null }))
    const startResult = await licensingAPI.startTrial()
    applyEnvelope(startResult, 'Licensing API desabilitada. Trial aplicado em fallback local.')
    const refreshed = await refreshLicensingStatus()
    if (refreshed.source === 'api') {
      setStatusMessage('Trial iniciado via Licensing API.')
      return
    }
    setStatusMessage('Trial aplicado com contingencia local previsivel.')
  }, [applyEnvelope, refreshLicensingStatus])

  const handlePlanUpdate = React.useCallback(
    async (plan: LicensingPlan) => {
      setLicensingState((previous) => ({ ...previous, loading: true, error: null }))
      const updateResult = await licensingAPI.updatePlan({ plan })
      applyEnvelope(updateResult, 'Licensing API desabilitada. Upgrade aplicado em fallback local.')
      const refreshed = await refreshLicensingStatus()
      if (refreshed.source === 'api') {
        setStatusMessage(`Plano atualizado para ${plan} via Licensing API.`)
        return
      }
      setStatusMessage(`Plano ${plan} aplicado em fallback local previsivel.`)
    },
    [applyEnvelope, refreshLicensingStatus]
  )

  const handleCommercialCta = React.useCallback(
    async (kind: 'trial' | 'activation' | 'subscribe', planHint?: LicensingPlan) => {
      if (kind === 'trial') {
        await handleStartTrial()
        return
      }
      const plan = (planHint || (kind === 'activation' ? 'starter' : 'pro')) as BillingPlan
      const checkout = await licensingAPI.createCheckoutSession({
        plan,
        billing_cycle: selectedBillingCycle,
        customer: BILLING_CUSTOMER_FALLBACK,
      })

      if (checkout.status === 'created') {
        await refreshLicensingStatus()
        if (checkout.checkout_url && typeof window !== 'undefined' && typeof window.open === 'function') {
          window.open(checkout.checkout_url, '_blank', 'noopener,noreferrer')
        }
        setStatusMessage(
          `Checkout Asaas criado para ${billingCycleLabel(selectedBillingCycle).toLowerCase()}. Aguardando confirmacao de pagamento.`
        )
        return
      }

      if (checkout.status === 'disabled') {
        await handlePlanUpdate(plan)
        setStatusMessage('Billing Asaas desabilitado. Fallback de licensing aplicado.')
        return
      }

      await handlePlanUpdate(plan)
      setStatusMessage('Falha no checkout Asaas. Fallback de licensing aplicado.')
    },
    [handlePlanUpdate, handleStartTrial, refreshLicensingStatus, selectedBillingCycle]
  )

  const handleCancelSubscription = React.useCallback(async () => {
    setLicensingState((previous) => ({ ...previous, loading: true, error: null }))
    const result = await licensingAPI.cancelSubscription()
    await refreshLicensingStatus()
    if (result.status === 'canceled') {
      setStatusMessage('Assinatura cancelada em SAFE MODE e licensing atualizado.')
      return
    }
    if (result.status === 'disabled') {
      setStatusMessage('Billing Asaas desabilitado. Nenhuma alteracao comercial aplicada.')
      return
    }
    setStatusMessage(result.error || result.detail || 'Falha ao cancelar assinatura.')
  }, [refreshLicensingStatus])

  const loadProjectIntoVestaCanvas = React.useCallback(
    async (
      project: ReturnType<typeof mapProjectRecordToAppProject>,
      options: { resetExisting: boolean; preferPublishedRevision: boolean }
    ) => {
      if (!project.id) {
        return {
          ok: false,
          detail: 'Projeto sem project_id valido para abrir o Vesta.',
        }
      }

      if (options.preferPublishedRevision) {
        const revisionsResponse = await projectsAPI.listRevisions(project.id)
        if (revisionsResponse.error && !String(revisionsResponse.error).includes('404')) {
          return {
            ok: false,
            detail: `Falha ao resolver revisoes do projeto: ${revisionsResponse.error}`,
          }
        }

        const revisions = revisionsResponse.data ?? []
        const latestRevisionId = revisions.at(-1)?.revision_id || ''
        if (latestRevisionId) {
          const loadResponse = await vestaAPI.loadProject(project.id)
          if (loadResponse.error) {
            return {
              ok: false,
              detail: `Falha ao carregar o modelo publicado do Vesta: ${loadResponse.error}`,
            }
          }

          return {
            ok: true,
            revisionId: latestRevisionId,
            mode: 'published_load' as const,
          }
        }
      }

      const sceneResponse = await apiClient.post<any>('/vesta/scene/default', {
        project_id: project.id,
        create_default_grids: true,
        reset_existing: options.resetExisting,
      })
      if (sceneResponse.error) {
        return {
          ok: false,
          detail: `Falha ao carregar a cena inicial do Vesta: ${sceneResponse.error}`,
        }
      }

      return {
        ok: true,
        revisionId: project.revisionId || '',
        mode: 'scene_default' as const,
      }
    },
    []
  )

  const openProjectInVesta = React.useCallback(
    (
      project: ReturnType<typeof mapProjectRecordToAppProject>,
      message: string,
      seed?: VestaSceneSeed | null
    ) => {
      setProject(
        mapProjectRecordToAppProject({
          id: project.id,
          project_id: project.id,
          name: project.name,
          description: seed ? `${seed.label} carregado pelo Product Hub.` : project.description || '',
          revision_id: project.revisionId || '',
          metadata: seed
            ? {
                source_type: seed.source_type,
              }
            : {
                source_type: 'product_hub_entry',
              },
        })
      )
      if (seed) {
        savePendingVestaSeed(seed)
      } else {
        clearPendingVestaSeed()
      }
      setRecentProjects(upsertRecentProject(project))
      setViewMode('2d')
      setEditMode('select')
      markOnboardingCompleted()
      clearForcedPanelParam()
      setActiveModule('vesta')
      {
        const shell = useWorkspaceShellStore.getState()
        shell.setWorkflowMode('modeling')
        shell.setInteractionState('idle')
        shell.setFocusMode(true)
      }
      clearEntryFeedback()
      setStatusMessage(message)
      pushLog({
        source: 'product-hub',
        level: 'info',
        message: `project loaded: ${project.name}`,
      })
      pushToast({
        source: 'product-hub',
        level: 'success',
        message,
      })
    },
    [clearEntryFeedback, pushLog, pushToast, setActiveModule, setEditMode, setProject, setViewMode]
  )

  const prepareVestaEntry = React.useCallback(
    async (params: {
      name: string
      description: string
      metadata?: Record<string, unknown>
      seed?: VestaSceneSeed | null
      message: string
    }) => {
      setEntryFeedback('creating_project', 'criando projeto...', `${params.name} em preparacao no workspace.`)
      beginCanvasEntryTransition('Entrando no projeto', `${params.name} -> canvas do Vesta`)
      const createResponse = await projectsAPI.createProject({
        name: params.name,
        description: params.description,
        metadata: params.metadata,
      })
      const projectPayload =
        createResponse.data?.project ??
        (createResponse.data?.project_id
          ? {
              id: createResponse.data.project_id,
              project_id: createResponse.data.project_id,
              name: createResponse.data?.name || params.name,
              description: params.description,
              created_at: createResponse.data?.created_at || new Date().toISOString(),
            }
          : null)

      if (createResponse.error || !projectPayload) {
        const detail = createResponse.error || 'Falha ao criar o projeto real antes de abrir o Vesta.'
        setEntryFeedback('error', 'project creation failed', detail)
        setStatusMessage(detail)
        pushLog({
          source: 'product-hub',
          level: 'error',
          message: detail,
        })
        pushToast({
          source: 'product-hub',
          level: 'error',
          message: detail,
        })
        cancelCanvasEntryTransition()
        return
      }

      const project = mapProjectRecordToAppProject(projectPayload)
      setEntryFeedback('opening_workspace', 'opening workspace...', `Projeto ${project.name} criado. Preparando handoff para o Vesta.`)
      pushLog({
        source: 'product-hub',
        level: 'success',
        message: `project created: ${project.id}`,
      })

      setEntryFeedback('loading_canvas', 'loading canvas...', `Cena inicial do Vesta para ${project.name}.`)
      const loadResult = await loadProjectIntoVestaCanvas(project, {
        resetExisting: true,
        preferPublishedRevision: false,
      })
      if (!loadResult.ok) {
        setEntryFeedback('error', 'vesta scene unavailable', loadResult.detail)
        setStatusMessage(loadResult.detail)
        pushLog({
          source: 'product-hub',
          level: 'error',
          message: loadResult.detail,
        })
        pushToast({
          source: 'product-hub',
          level: 'error',
          message: loadResult.detail,
        })
        cancelCanvasEntryTransition()
        return
      }

      project.revisionId = loadResult.revisionId || project.revisionId
      pushLog({
        source: 'product-hub',
        level: 'success',
        message: `scene loaded: ${project.id} | ${loadResult.mode}`,
      })

      const seed = params.seed
        ? cloneSeedForProject(params.seed, project.id, project.name)
        : null
      openProjectInVesta(project, params.message, seed)
      finishCanvasEntryTransition()
    },
    [
      beginCanvasEntryTransition,
      cancelCanvasEntryTransition,
      finishCanvasEntryTransition,
      loadProjectIntoVestaCanvas,
      openProjectInVesta,
      pushLog,
      pushToast,
      setEntryFeedback,
    ]
  )

  const reopenProjectInVesta = React.useCallback(
    async (project: Project, message: string) => {
      setEntryFeedback('opening_workspace', 'opening workspace...', `${project.name} em reabertura segura.`)
      beginCanvasEntryTransition('Reabrindo projeto', `${project.name} -> workspace ativo`)
      setEntryFeedback('loading_canvas', 'loading canvas...', `Restaurando cena principal de ${project.name}.`)
      const loadResult = await loadProjectIntoVestaCanvas(mapProjectRecordToAppProject({
        id: project.id,
        project_id: project.id,
        name: project.name,
        description: project.description,
        revision_id: project.revisionId || '',
      }), {
        resetExisting: false,
        preferPublishedRevision: true,
      })

      if (!loadResult.ok) {
        setEntryFeedback('error', 'vesta scene unavailable', loadResult.detail)
        setStatusMessage(loadResult.detail)
        pushLog({
          source: 'product-hub',
          level: 'error',
          message: loadResult.detail,
        })
        pushToast({
          source: 'product-hub',
          level: 'error',
          message: loadResult.detail,
        })
        cancelCanvasEntryTransition()
        return
      }

      const nextProject = {
        ...project,
        revisionId: loadResult.revisionId || project.revisionId,
      }
      pushLog({
        source: 'product-hub',
        level: 'success',
        message: `scene restored: ${project.id} | ${loadResult.mode}`,
      })

      openProjectInVesta(nextProject, message)
      finishCanvasEntryTransition()
    },
    [
      beginCanvasEntryTransition,
      cancelCanvasEntryTransition,
      finishCanvasEntryTransition,
      loadProjectIntoVestaCanvas,
      openProjectInVesta,
      pushLog,
      pushToast,
      setEntryFeedback,
    ]
  )

  const loadExampleTemplates = React.useCallback(async () => {
    setTemplatesLoading(true)
    setTemplatesError('')
    const response = await templatesAPI.listExampleTemplates()
    if (response.error) {
      setExampleTemplates([])
      setTemplatesError('Falha ao carregar templates reais do Product Hub.')
      setTemplatesLoading(false)
      return response
    }

    setExampleTemplates(response.data?.items ?? [])
    setTemplatesLoading(false)
    return response
  }, [])

  const handleTemplateAction = React.useCallback(
    async (templateId: string) => {
      setEntryFeedback('opening_workspace', 'opening workspace...', `Abrindo template ${templateId} no Vesta.`)
      const response = await templatesAPI.getExampleTemplate(templateId)
      if (response.error || !response.data?.item) {
        const detail = `Falha ao carregar template ${templateId}.`
        setEntryFeedback('error', 'failed to load template', detail)
        setStatusMessage(detail)
        pushToast({
          source: 'product-hub',
          level: 'error',
          message: detail,
        })
        return
      }
      const payload = response.data.item as VestaSceneSeed
      await prepareVestaEntry({
        name: payload.project?.name || payload.label,
        description: `${payload.label} carregado como template real do Product Hub.`,
        metadata: {
          source: 'product_hub',
          entrypoint: 'template',
          template_id: templateId,
          source_path: payload.source_path || '',
        },
        seed: payload,
        message: `${payload.label} abriu o Vesta com projeto criado, seed pronta e cena carregada.`,
      })
    },
    [prepareVestaEntry, pushToast, setEntryFeedback]
  )

  const handleHeroAction = React.useCallback(
    async (action: {
      id: string
      label: string
      description: string
      targetModule: DisciplineDefinition['targetModule'] | 'onboarding'
    }) => {
      if (action.id === 'create-project') {
        await prepareVestaEntry({
          name: 'Novo Projeto',
          description: 'Projeto inicial criado pelo Product Hub com cena default do Vesta.',
          metadata: {
            source: 'product_hub',
            entrypoint: 'novo_projeto',
          },
          message: 'Novo Projeto criado. Vesta aberto com cena inicial e ferramenta parede pronta.',
        })
        return
      }

      if (action.id === 'open-project') {
        const candidate = currentProject || recentProjects[0]
        if (candidate) {
          await reopenProjectInVesta(
            candidate,
            `Projeto ${candidate.name} reaberto. Vesta restaurado com cena e ferramenta parede prontas.`
          )
          return
        }

        pushToast({
          source: 'product-hub',
          level: 'warning',
          message: 'Nenhum projeto recente encontrado. Um novo projeto real sera criado no Vesta.',
        })
        await prepareVestaEntry({
          name: 'Projeto Recuperado',
          description: 'Projeto real criado pelo Product Hub porque nao havia projeto recente disponivel.',
          metadata: {
            source: 'product_hub',
            entrypoint: 'abrir_projeto_fallback',
          },
          message: 'Nenhum projeto recente encontrado. Novo Projeto criado e aberto no Vesta.',
        })
        return
      }

      if (action.id === 'open-template') {
        if (exampleTemplates.length) {
          await handleTemplateAction(exampleTemplates[0].template_id)
          return
        }

        setEntryFeedback(
          templatesError ? 'error' : 'opening_workspace',
          templatesError ? 'failed to load template' : 'loading templates...',
          templatesError || 'Buscando templates reais antes de abrir o Vesta.'
        )
        const templateResponse = await loadExampleTemplates()
        const firstTemplate = templateResponse.data?.items?.[0]
        if (firstTemplate) {
          await handleTemplateAction(firstTemplate.template_id)
          return
        }
        setEntryFeedback(
          'error',
          'failed to load template',
          templateResponse.error || 'Nenhum template valido foi encontrado para abrir no Vesta.'
        )
        return
      }

      if (action.id === 'watch-demo') {
        await prepareVestaEntry({
          name: 'Demo Go-to-Market',
          description: 'Demo controlada aberta pelo Product Hub com cena default do Vesta.',
          metadata: {
            source: 'product_hub',
            entrypoint: 'demo',
            demo_id: action.id,
          },
          message: 'Demo aberta no Vesta com canvas ativo, grid visivel e cena pronta para modelar.',
        })
        return
      }

      if (action.targetModule) {
        openModuleFromHub(action.targetModule)
      }
      setStatusMessage(`${action.label}: ${action.description}`)
    },
    [
      currentProject,
      exampleTemplates,
      handleTemplateAction,
      loadExampleTemplates,
      openModuleFromHub,
      prepareVestaEntry,
      pushToast,
      recentProjects,
      reopenProjectInVesta,
      setEntryFeedback,
      templatesError,
    ]
  )

  const handleDemoAction = React.useCallback(
    async (title: string, sourcePath: string) => {
      await prepareVestaEntry({
        name: title,
        description: `${title} aberto pelo Product Hub com entrada direta no Vesta.`,
        metadata: {
          source: 'product_hub',
          entrypoint: 'demo_card',
          source_path: sourcePath,
        },
        message: `${title} abriu o Vesta com projeto criado, cena carregada e canvas pronto para desenhar.`,
      })
    },
    [prepareVestaEntry]
  )

  const handleDisciplineAction = React.useCallback(
    async (discipline: DisciplineDefinition) => {
      const actionKind = disciplineActionKind(discipline, licensingState)
      if (actionKind === 'start_project' && discipline.targetModule) {
        openModuleFromHub(discipline.targetModule)
        setStatusMessage(`${discipline.name} aberto no workspace canonico.`)
        return
      }
      if (actionKind === 'included') {
        setStatusMessage('Modulo incluido para este tenant no plano atual.')
        return
      }
      if (actionKind === 'awaiting_payment') {
        setStatusMessage('Pagamento pendente. Entitlements serao ativados apos webhook de confirmacao.')
        return
      }
      if (actionKind === 'unavailable') {
        setStatusMessage('Modulo indisponivel nesta release comercial.')
        return
      }

      const allowedNow = await checkEntitlement(discipline.moduleId)
      if (allowedNow && discipline.targetModule) {
        openModuleFromHub(discipline.targetModule)
        setStatusMessage('Modulo liberado por entitlement atualizado.')
        return
      }

      if (actionKind === 'start_trial') {
        await handleStartTrial()
        return
      }
      await handlePlanUpdate(discipline.minPlan)
    },
    [checkEntitlement, handlePlanUpdate, handleStartTrial, licensingState, openModuleFromHub]
  )

  const linkStatusLabel = React.useCallback((status: LinkStatus): string => {
    return status === 'confirmed' ? 'confirmado' : 'preparado'
  }, [])

  React.useEffect(() => {
    let mounted = true

    const loadStatus = async () => {
      setLicensingState((previous) => ({ ...previous, loading: true, error: null }))
      const result = await licensingAPI.getLicensingStatus()
      if (!mounted) {
        return
      }
      applyEnvelope(result, 'Licensing shell em fallback local previsivel.')
    }

    void loadStatus()
    return () => {
      mounted = false
    }
  }, [applyEnvelope])

  React.useEffect(() => {
    let active = true
    void loadExampleTemplates().then(() => {
      if (!active) {
        return
      }
    })
    return () => {
      active = false
    }
  }, [loadExampleTemplates])

  React.useEffect(() => {
    let active = true
    void catalogAPI.listItems().then((response) => {
      if (!active || response.error) {
        return
      }
      const items = response.data?.items ?? []
      const count = items.filter((item) => {
        const discipline = String(item.discipline || '').toLowerCase()
        const sourceType = String(item.source_type || '').toLowerCase()
        return (
          ['flora', 'naiade', 'stadium'].includes(discipline) ||
          sourceType === 'landscape_catalog_pilot'
        )
      }).length
      setOutdoorCatalogCount(count)
    })
    return () => {
      active = false
    }
  }, [])

  React.useEffect(() => {
    if (!currentProject?.id) {
      return
    }
    setRecentProjects((previous) => {
      const next = [
        currentProject,
        ...previous.filter((item) => item.id !== currentProject.id),
      ].slice(0, RECENT_PROJECT_LIMIT)
      saveRecentProjects(next)
      return next
    })
  }, [currentProject])

  return (
    <div
      className="relative h-full w-full overflow-auto p-5"
      style={{ backgroundColor: aurionBrand.colors.surfaceBase }}
    >
      <div className="max-w-7xl mx-auto space-y-4">
        <header
          className="relative isolate overflow-hidden rounded-lg border p-4"
          style={{
            backgroundColor: aurionBrand.colors.surfaceCard,
            borderColor: aurionBrand.colors.border,
            backgroundImage: heroError
              ? 'linear-gradient(135deg, rgba(255,255,255,0.97), rgba(248,250,252,0.99))'
              : `linear-gradient(135deg, rgba(255,255,255,0.95), rgba(248,250,252,0.98)), url(${aurionBrand.assets.siteHero})`,
            backgroundSize: 'cover',
            backgroundPosition: 'center',
          }}
        >
          <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
            <div className="min-w-0 flex-1">
              <div className="flex items-start gap-3">
                {!iconError ? (
                  <img
                    src={aurionBrand.assets.iconMark}
                    alt="Aurion BIM icon"
                    className="h-11 w-11 rounded-md border bg-white/80 object-contain"
                    style={{ borderColor: aurionBrand.colors.border }}
                    onError={() => setIconError(true)}
                    data-testid="aurion-brand-icon"
                  />
                ) : (
                  <div
                    className="flex h-11 w-11 items-center justify-center rounded-md text-white"
                    style={{ backgroundColor: aurionBrand.colors.primary }}
                    data-testid="aurion-brand-icon-fallback"
                  >
                    A
                  </div>
                )}

                <div className="min-w-0 flex-1 space-y-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h1 className="text-2xl font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                        {aurionBrand.productName} Product Hub
                      </h1>
                      <span className="rounded-full border border-slate-200 bg-white/85 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide text-slate-700">
                        Launcher
                      </span>
                      <span className="rounded-full border border-slate-200 bg-white/85 px-2.5 py-1 text-[11px] text-slate-600">
                        {currentProject?.name || 'Nenhum projeto ativo'}
                      </span>
                    </div>
                    <p className="mt-1 text-sm max-w-2xl" style={{ color: aurionBrand.colors.textMuted }}>
                      Criar, retomar, importar ou abrir um template para entrar direto no workspace.
                    </p>
                  </div>

                  {!logoError ? (
                    <img
                      src={aurionBrand.assets.logoPrimary}
                      alt="Aurion BIM official logo"
                      className="h-10 w-auto object-contain"
                      onError={() => setLogoError(true)}
                      data-testid="aurion-brand-logo"
                    />
                  ) : (
                    <div
                      className="inline-flex h-10 items-center rounded-md px-3 text-sm font-semibold text-white"
                      style={{ backgroundColor: aurionBrand.colors.primary }}
                      data-testid="aurion-brand-logo-fallback"
                    >
                      {aurionBrand.productName}
                    </div>
                  )}

                  <div className="relative z-10 flex flex-wrap gap-2 pointer-events-auto" data-testid="hub-primary-actions">
                    {HERO_ACTION_DEFINITIONS.map((action) => {
                      const isPrimary = action.id === 'create-project'
                      return (
                        <button
                          key={action.id}
                          type="button"
                          data-testid={`hub-primary-action-${action.id}`}
                          className={isPrimary ? aurionBrand.cta.primaryClass : aurionBrand.cta.secondaryClass}
                          style={
                            isPrimary
                              ? { backgroundColor: aurionBrand.colors.primary }
                              : {
                                  borderColor: aurionBrand.colors.secondary,
                                  color: aurionBrand.colors.primary,
                                }
                          }
                          onClick={() => void handleHeroAction(action)}
                        >
                          {action.label}
                        </button>
                      )
                    })}
                  </div>
                </div>
              </div>

              {entryState.phase !== 'idle' ? (
                <div
                  data-testid="hub-entry-state"
                  className={`mt-4 rounded-xl border px-4 py-3 text-sm ${
                    entryState.phase === 'error'
                      ? 'border-rose-200 bg-rose-50 text-rose-900'
                      : entryState.phase === 'fallback'
                        ? 'border-amber-200 bg-amber-50 text-amber-900'
                        : 'border-sky-200 bg-sky-50 text-sky-900'
                  }`}
                >
                  <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
                    <div>
                      <div className="text-[11px] font-semibold uppercase tracking-[0.18em] opacity-75">
                        {entryState.title}
                      </div>
                      <div className="mt-1 font-medium">{entryState.detail}</div>
                    </div>
                    {templatesError ? (
                      <button
                        type="button"
                        className="rounded-lg border border-current px-3 py-2 text-xs font-semibold"
                        onClick={() => void loadExampleTemplates()}
                      >
                        Retry
                      </button>
                    ) : null}
                  </div>
                </div>
              ) : null}
            </div>

            <div className="grid gap-2 sm:grid-cols-2 xl:w-[360px]">
              <div
                className="rounded-lg border p-3"
                style={{
                  backgroundColor: aurionBrand.colors.surfaceMuted,
                  borderColor: aurionBrand.colors.border,
                }}
              >
                <p className="text-[11px] uppercase tracking-wide" style={{ color: aurionBrand.colors.textMuted }}>
                  Plano
                </p>
                <p className="mt-1 text-base font-semibold capitalize" style={{ color: aurionBrand.colors.textPrimary }}>
                  {licensingState.plan}
                </p>
                <p className="mt-1 text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                  {licensingState.license_mode === 'dev'
                    ? 'modo dev local | sem expiracao'
                    : `trial ${licensingState.trial_active ? 'ativo' : 'inativo'} | dias ${licensingState.days_remaining}`}
                </p>
              </div>

              <div
                className="rounded-lg border p-3"
                style={{
                  backgroundColor: aurionBrand.colors.surfaceMuted,
                  borderColor: aurionBrand.colors.border,
                }}
              >
                <p className="text-[11px] uppercase tracking-wide" style={{ color: aurionBrand.colors.textMuted }}>
                  Workspace
                </p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  {currentProject?.id || 'project_id pendente'}
                </p>
                <p className="mt-1 text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                  {currentProject?.revisionId || 'revision_id pendente'}
                </p>
              </div>

              <div
                className="rounded-lg border p-3"
                style={{
                  backgroundColor: aurionBrand.colors.surfaceMuted,
                  borderColor: aurionBrand.colors.border,
                }}
              >
                <p className="text-[11px] uppercase tracking-wide" style={{ color: aurionBrand.colors.textMuted }}>
                  Contexto
                </p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  {recentProjects[0]?.name || 'Ainda nao ha historico local'}
                </p>
                <p className="mt-1 text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                  comercial {commercialStatusLabel(licensingState.commercial_status)} | pagamento {licensingState.payment_status}
                </p>
              </div>

              <div
                className="rounded-lg border p-3"
                style={{
                  backgroundColor: aurionBrand.colors.surfaceMuted,
                  borderColor: aurionBrand.colors.border,
                }}
              >
                <p className="text-[11px] uppercase tracking-wide" style={{ color: aurionBrand.colors.textMuted }}>
                  Fonte
                </p>
                <p
                  className="mt-1 text-sm font-semibold"
                  style={{ color: aurionBrand.colors.textPrimary }}
                  data-testid="product-hub-source"
                >
                  source: {source} | mode: {licensingState.license_mode}
                </p>
                <p className="mt-1 text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                  {licensingState.license_source} | {formatCurrency(licensingState.billing_amount, licensingState.billing_currency)} | {formatDate(licensingState.next_due_date)}
                </p>
                {(licensingState.payment_status === 'active_subscription' ||
                  licensingState.payment_status === 'pending_payment' ||
                  licensingState.payment_status === 'overdue') && (
                  <button
                    type="button"
                    className="mt-2 rounded-md border border-rose-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-800"
                    onClick={() => {
                      void handleCancelSubscription()
                    }}
                  >
                    Cancelar assinatura
                  </button>
                )}
              </div>
            </div>
          </div>
        </header>

        <ProjectEntryWorkbench />

        <details
          className="rounded-lg border"
          style={{
            backgroundColor: aurionBrand.colors.surfaceCard,
            borderColor: aurionBrand.colors.border,
          }}
        >
          <summary
            className="cursor-pointer list-none px-4 py-3 text-sm font-semibold"
            style={{ color: aurionBrand.colors.textPrimary }}
          >
            Explorar demos, templates, modulos e comercial
          </summary>
          <div className="space-y-4 px-4 pb-4">

        <section
          className="border rounded-lg p-4 space-y-3"
          style={{
            backgroundColor: aurionBrand.colors.surfaceCard,
            borderColor: aurionBrand.colors.border,
          }}
        >
          <div className="flex flex-col gap-2 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                Demo controlada de pre-lancamento
              </h2>
              <p className="text-sm mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                Do terreno ao orcamento em minutos para engenheiros e arquitetos de pequenos escritorios.
              </p>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                Projeto base fixo: <span className="font-medium">examples/go_to_market_demo.json</span>
              </p>
            </div>
            <div
              className="rounded-lg border px-3 py-2 text-xs"
              style={{
                backgroundColor: aurionBrand.colors.surfaceMuted,
                borderColor: aurionBrand.colors.border,
                color: aurionBrand.colors.textMuted,
              }}
            >
              roteiro alvo: 80-120s
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
            {CONTROLLED_DEMO_SCRIPT.map((step, index) => (
              <button
                key={step.id}
                type="button"
                className="rounded-lg border bg-white p-3 text-left transition hover:border-slate-400"
                style={{ borderColor: aurionBrand.colors.border }}
                onClick={() =>
                  void handleHeroAction({
                    id: step.id,
                    label: step.label,
                    description: `Passo ${index + 1} do roteiro controlado (${step.duration}).`,
                    targetModule: step.targetModule,
                  })
                }
              >
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Passo {index + 1}</div>
                <div className="mt-1 text-sm font-semibold text-slate-900">{step.label}</div>
                <div className="mt-1 text-xs text-slate-500">Tempo alvo: {step.duration}</div>
              </button>
            ))}
          </div>
        </section>

        <SmallBimEditorDemo
          onOpenModule={(moduleId) => {
            openModuleFromHub(moduleId)
            setStatusMessage(`Demo BIM comercial direcionou o fluxo para ${getModulePresentation(moduleId).publicName}.`)
          }}
          onOpenVestaSeed={(seed) => {
            void prepareVestaEntry({
              name: seed.project?.name || seed.label,
              description: `${seed.label} convertido em seed real da Small BIM Demo.`,
              metadata: {
                source: 'product_hub',
                entrypoint: 'small_bim_demo',
                seed_id: seed.seed_id,
              },
              seed,
              message: `${seed.label} abriu o Vesta com projeto criado, seed pronta e canvas restaurado.`,
            })
          }}
        />

        <section
          className="border rounded-lg p-4"
          style={{
            backgroundColor: aurionBrand.colors.surfaceCard,
            borderColor: aurionBrand.colors.border,
          }}
        >
          <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                Showcase outdoor e templates reais
              </h2>
              <p className="text-sm mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                Paisagismo, piscinas, esportes e templates de implantacao agora entram no Product Hub como carga real,
                com bridge para o Vesta e leitura pronta de catalogo comercial.
              </p>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-lg font-semibold text-slate-900">{exampleTemplates.length}</div>
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Templates</div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-lg font-semibold text-slate-900">{outdoorCatalogCount}</div>
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Outdoor</div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-lg font-semibold text-slate-900">Vesta</div>
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Bridge</div>
              </div>
            </div>
          </div>
        </section>

        {PROMOTION_DEFINITIONS.map((promotion) => (
          <PromotionBanner
            key={promotion.id}
            title={promotion.title}
            description={promotion.description}
            cta={promotion.cta}
            tone={promotion.tone}
            onAction={() => {
              const actionKind = promotion.id === 'trial' ? 'trial' : 'subscribe'
              void handleCommercialCta(actionKind)
            }}
          />
        ))}

        {statusMessage ? (
          <div
            className="text-sm border rounded-lg p-3"
            style={{
              color: aurionBrand.colors.primary,
              backgroundColor: '#e9f2ff',
              borderColor: '#b9d4ff',
            }}
          >
            {statusMessage}
          </div>
        ) : null}

        {licensingState.error ? (
          <div className="text-xs rounded border border-amber-200 bg-amber-50 p-2 text-amber-800">
            licensing fallback ativo: {licensingState.error}
          </div>
        ) : null}

        <section className="space-y-2">
          <div
            className="border rounded-lg p-4"
            style={{
              backgroundColor: aurionBrand.colors.surfaceCard,
              borderColor: aurionBrand.colors.border,
            }}
          >
            <div className="flex items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                  Mapa de produto x implementacao
                </h2>
                <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                  A UI fala em nome de produto; os servicos internos e contratos seguem preservados em SAFE MODE.
                </p>
              </div>
              <span className="text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                compatibilidade legacy preservada
              </span>
            </div>
            <div className="mt-3 grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
              {DISCIPLINE_DEFINITIONS.map((discipline) => {
                const presentation = getModulePresentation(discipline.targetModule || 'hub')
                return (
                  <div key={`alias-${discipline.id}`} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="flex items-center gap-3">
                      <img
                        src={presentation.brandIconPath}
                        alt=""
                        className="h-8 w-8 rounded-lg border border-slate-200 bg-white p-1 object-contain"
                      />
                      <div className="text-sm font-semibold text-slate-900">
                        {presentation.publicName} - {presentation.publicSubtitle}
                      </div>
                    </div>
                    <div className="mt-1 text-xs text-slate-500">surface canonica alinhada ao produto</div>
                  </div>
                )
              })}
            </div>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                Demos rapidas
              </h2>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                Fluxos baseados nos exemplos reais do workspace para arquitetura, Vesta, Vulcano, Lares,
                paisagismo, solar e piscinas.
              </p>
            </div>
            <span className="text-xs" style={{ color: aurionBrand.colors.textMuted }}>
              examples/ + sample IFC
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {DEMO_DEFINITIONS.map((demo) => (
              <article
                key={demo.id}
                data-testid={`demo-card-${demo.id}`}
                className="bg-white border border-gray-200 rounded-lg p-4 flex flex-col gap-3"
              >
                <div>
                  <h3 className="text-base font-semibold text-gray-900">{demo.title}</h3>
                  <p className="text-sm text-gray-600 mt-1">{demo.description}</p>
                </div>
                <div className="text-xs text-gray-500">
                  Fonte sugerida: <span className="font-medium text-gray-700">{demo.sourcePath}</span>
                </div>
                <button
                  type="button"
                  className="h-9 px-3 rounded-md text-sm font-medium border"
                  style={{
                    backgroundColor: '#ffffff',
                    borderColor: aurionBrand.colors.border,
                    color: aurionBrand.colors.textPrimary,
                  }}
                  onClick={() => void handleDemoAction(demo.title, demo.sourcePath)}
                >
                  {demo.actionLabel || 'Abrir demo'}
                </button>
              </article>
            ))}
          </div>
        </section>

        <section className="space-y-2">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                Templates carregaveis
              </h2>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                Seeds reais com niveis, grids, zones, orientacao, custo base e handoffs para virar carga no produto.
              </p>
            </div>
            <span className="text-xs" style={{ color: aurionBrand.colors.textMuted }}>
              examples/templates/*.json
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {templatesLoading ? (
              <article className="bg-white border border-slate-200 rounded-lg p-4 flex flex-col gap-3">
                <div className="text-base font-semibold text-slate-900">Carregando templates...</div>
                <div className="text-sm text-slate-600">
                  Buscando seeds reais de onboarding para abrir no Vesta.
                </div>
              </article>
            ) : null}
            {!templatesLoading && templatesError ? (
              <article className="bg-rose-50 border border-rose-200 rounded-lg p-4 flex flex-col gap-3">
                <div className="text-base font-semibold text-rose-900">Falha ao carregar template</div>
                <div className="text-sm text-rose-800">{templatesError}</div>
                <button
                  type="button"
                  className="h-9 px-3 rounded-md text-sm font-medium border border-rose-300 bg-white text-rose-900"
                  onClick={() => void loadExampleTemplates()}
                >
                  Retry
                </button>
              </article>
            ) : null}
            {exampleTemplates.map((template) => (
              <article
                key={template.template_id}
                className="bg-white border border-gray-200 rounded-lg p-4 flex flex-col gap-3"
              >
                <div>
                  <h3 className="text-base font-semibold text-gray-900">{template.label}</h3>
                  <p className="text-sm text-gray-600 mt-1">
                    {template.domain || 'produto'} | {template.use_type || 'seed'} |{' '}
                    {template.level_count} nivel(is)
                  </p>
                </div>
                <div className="text-xs text-gray-500">
                  Fonte real: <span className="font-medium text-gray-700">{template.source_path}</span>
                </div>
                <div className="flex flex-wrap gap-2 text-[11px] text-slate-500">
                  <span>{template.wall_count} paredes</span>
                  <span>{template.zone_count} zones</span>
                  <span>{template.module_handoffs.slice(0, 3).join(' / ') || 'handoff base'}</span>
                </div>
                <button
                  type="button"
                  className="h-9 px-3 rounded-md text-sm font-medium border"
                  style={{
                    backgroundColor: '#ffffff',
                    borderColor: aurionBrand.colors.border,
                    color: aurionBrand.colors.textPrimary,
                  }}
                  onClick={() => void handleTemplateAction(template.template_id)}
                >
                  Carregar no Vesta
                </button>
              </article>
            ))}
            {!templatesLoading && !templatesError && exampleTemplates.length === 0 ? (
              <article className="bg-white border border-slate-200 rounded-lg p-4 flex flex-col gap-3">
                <div className="text-base font-semibold text-slate-900">Nenhum template encontrado</div>
                <div className="text-sm text-slate-600">
                  O Product Hub continua disponivel para Novo Projeto, Abrir Projeto e Demo Guiada.
                </div>
              </article>
            ) : null}
          </div>
        </section>

        <section className="space-y-2">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                Modulos canonicos
              </h2>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                Catalog, Athena e Minerva seguem como suporte seguro dentro destes fluxos.
              </p>
            </div>
            {licensingState.loading ? (
              <span className="text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                carregando licensing...
              </span>
            ) : null}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {DISCIPLINE_DEFINITIONS.map((discipline) => {
              const available = isDisciplineAvailable(discipline, licensingState)
              const actionKind = disciplineActionKind(discipline, licensingState)
              const presentation = getModulePresentation(discipline.targetModule || 'hub')
              return (
                <DisciplineCard
                  key={discipline.id}
                  id={discipline.id}
                  name={`${presentation.publicName} - ${presentation.publicSubtitle}`}
                  description={`${discipline.description} Naming canonico ativo no produto.`}
                  iconSrc={presentation.brandIconPath}
                  status={statusText(discipline.status)}
                  planAvailability={disciplinePlanLabel(discipline, licensingState)}
                  actionLabel={disciplineActionLabel(discipline, licensingState)}
                  available={available}
                  actionDisabled={
                    actionKind === 'unavailable' ||
                    actionKind === 'awaiting_payment' ||
                    licensingState.loading
                  }
                  onAction={() => {
                    void handleDisciplineAction(discipline)
                  }}
                />
              )
            })}
          </div>
        </section>

        <section className="space-y-2">
          <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
            Planos e assinatura
          </h2>
          <div
            className="border rounded-lg p-4 flex flex-col gap-3 md:flex-row md:items-center md:justify-between"
            style={{
              backgroundColor: aurionBrand.colors.surfaceCard,
              borderColor: aurionBrand.colors.border,
            }}
            data-testid="billing-cycle-picker"
          >
            <div>
              <p className="text-sm font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                Ciclo de cobranca
              </p>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                Escolha mensal, trimestral ou anual para iniciar nova assinatura ou trocar de plano.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {BILLING_CYCLE_OPTIONS.map((cycle) => {
                const active = selectedBillingCycle === cycle
                return (
                  <button
                    key={cycle}
                    type="button"
                    className="h-9 px-3 rounded-md border text-sm font-medium"
                    style={
                      active
                        ? {
                            backgroundColor: aurionBrand.colors.primary,
                            color: '#ffffff',
                            borderColor: aurionBrand.colors.primary,
                          }
                        : {
                            backgroundColor: '#ffffff',
                            color: aurionBrand.colors.textPrimary,
                            borderColor: aurionBrand.colors.border,
                          }
                    }
                    onClick={() => setSelectedBillingCycle(cycle)}
                  >
                    {billingCycleLabel(cycle)}
                  </button>
                )
              })}
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3">
            {SUBSCRIPTION_DEFINITIONS.map((subscription) => {
              const cta = subscriptionCtaLabel(
                subscription.plan,
                licensingState.plan,
                licensingState.trial_active,
                licensingState.payment_status
              )
              const isCurrentPlan = subscription.plan === licensingState.plan
              const priceLabel =
                subscription.priceByCycle?.[selectedBillingCycle] || subscription.priceLabel
              const subtitle =
                subscription.subtitleByCycle?.[selectedBillingCycle] || subscription.subtitle
              const samePlanLocked =
                isCurrentPlan &&
                licensingState.payment_status !== 'canceled' &&
                licensingState.payment_status !== 'overdue'
              return (
                <SubscriptionCard
                  key={subscription.id}
                  title={subscription.title}
                  priceLabel={priceLabel}
                  subtitle={subtitle}
                  highlights={subscription.highlights}
                  cta={cta}
                  featured={subscription.featured}
                  current={isCurrentPlan}
                  disabled={
                    samePlanLocked ||
                    licensingState.loading ||
                    licensingState.payment_status === 'pending_payment'
                  }
                  onAction={() => {
                    const actionKind = subscription.plan === 'trial' ? 'trial' : 'subscribe'
                    void handleCommercialCta(actionKind, subscription.plan)
                  }}
                />
              )
            })}
          </div>
        </section>

        <PlanComparisonLite
          rows={PLAN_COMPARISON_FEATURES}
          currentPlan={licensingState.plan}
          licensedModuleCount={licensingState.licensed_modules.length}
        />

        <section
          className="border rounded-lg p-4 space-y-3"
          style={{
            backgroundColor: aurionBrand.colors.surfaceCard,
            borderColor: aurionBrand.colors.border,
          }}
          data-testid="hub-legal-block"
        >
          <div>
            <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
              Bloco institucional e legal
            </h2>
            <p className="text-sm mt-1" style={{ color: aurionBrand.colors.textMuted }}>
              {aurionBrand.legal.software} e um produto comercial proprietario. {aurionBrand.legal.license}
            </p>
            <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
              Titular: {aurionBrand.legal.owner} | ano-base: {aurionBrand.legal.year} | contato:{' '}
              <a href={`mailto:${aurionBrand.legal.contactEmail}`} className="underline">
                {aurionBrand.legal.contactEmail}
              </a>
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <h3 className="text-sm font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                Presenca oficial
              </h3>
              <ul className="text-sm mt-2 space-y-1" data-testid="official-presence-links">
                {aurionBrand.legal.officialPresenceLinks.map((link) => (
                  <li key={link.id} className="flex items-center justify-between gap-2">
                    <a href={link.href} target="_blank" rel="noreferrer" className="underline">
                      {link.label}
                    </a>
                    <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-100 text-emerald-700">
                      {linkStatusLabel(link.status)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            <div>
              <h3 className="text-sm font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                Base legal/comercial
              </h3>
              <ul className="text-sm mt-2 space-y-1">
                {aurionBrand.legal.legalLinks.map((link) => (
                  <li key={link.id} className="flex items-center justify-between gap-2">
                    <a href={link.href} className="underline">
                      {link.label}
                    </a>
                    <span className="text-[11px] px-2 py-0.5 rounded bg-amber-100 text-amber-700">
                      {linkStatusLabel(link.status)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>
          </div>
        </details>
      </div>

      <img
        src={aurionBrand.assets.siteHero}
        alt=""
        className="hidden"
        onError={() => setHeroError(true)}
      />
    </div>
  )
}
