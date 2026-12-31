import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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
    return t('aurion.ph_ativo')
  }
  if (status === 'beta') {
    return t('aurion.ph_beta')
  }
  return t('aurion.ph_em_preparacao')
}

function billingCycleLabel(cycle: BillingCycle): string {
  if (cycle === 'quarterly') {
    return t('aurion.ph_trimestral')
  }
  if (cycle === 'yearly') {
    return t('aurion.ph_anual')
  }
  return t('aurion.ph_mensal')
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
    return t('aurion.ph_modulo_incluido_no_plano_atual')
  }
  if (!shell.trial_active && discipline.trialEligible) {
    return t('aurion.ph_trial_disponivel_para_este_modulo')
  }
  if (discipline.status === 'coming_soon') {
    return t('aurion.ph_modulo_premium_em_disponibilidade_gradual')
  }
  return t('aurion.ph_upgrade_para_plano_template', undefined, { plan: discipline.minPlan })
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
    return t('aurion.ph_abrir_modulo')
  }
  if (action === 'start_trial') {
    return t('aurion.ph_iniciar_trial')
  }
  if (action === 'included') {
    return t('aurion.ph_modulo_incluido')
  }
  if (action === 'unavailable') {
    return t('aurion.ph_modulo_indisponivel')
  }
  if (action === 'awaiting_payment') {
    return t('aurion.ph_aguardando_pagamento')
  }
  return t('aurion.ph_atualizar_plano')
}

function subscriptionCtaLabel(
  subscriptionPlan: LicensingPlan,
  currentPlan: LicensingPlan,
  trialActive: boolean,
  paymentStatus: LicensingShell['payment_status']
): string {
  if (paymentStatus === 'pending_payment') {
    return t('aurion.ph_aguardando_pagamento')
  }
  if (paymentStatus === 'overdue') {
    return subscriptionPlan === currentPlan ? t('aurion.ph_regularizar_plano') : t('aurion.ph_trocar_e_regularizar')
  }
  if (paymentStatus === 'canceled') {
    return subscriptionPlan === currentPlan ? t('aurion.ph_reativar_plano') : t('aurion.ph_trocar_plano')
  }
  if (subscriptionPlan === currentPlan) {
    return t('aurion.ph_plano_atual')
  }
  if (subscriptionPlan === 'trial' && trialActive) {
    return t('aurion.ph_trial_ativo')
  }
  if (PLAN_ORDER[currentPlan] > PLAN_ORDER[subscriptionPlan]) {
    return t('aurion.ph_plano_incluido')
  }
  if (subscriptionPlan === 'enterprise') {
    return t('aurion.ph_solicitar_contato')
  }
  return t('aurion.ph_atualizar_plano')
}

function commercialStatusLabel(status: LicensingShell['commercial_status']): string {
  const normalized = String(status || '').toLowerCase()
  if (normalized === 'dev') {
    return t('aurion.ph_modo_dev_local')
  }
  if (normalized === 'active_subscription') {
    return t('aurion.ph_assinatura_ativa')
  }
  if (normalized === 'pending_payment') {
    return t('aurion.ph_pagamento_pendente')
  }
  if (normalized === 'overdue') {
    return t('aurion.ph_pagamento_vencido')
  }
  if (normalized === 'canceled') {
    return t('aurion.ph_assinatura_cancelada')
  }
  if (normalized === 'inactive') {
    return t('aurion.ph_inativo')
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
  useI18nTick() // re-render ao trocar idioma/país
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
    applyEnvelope(result, t('aurion.ph_licensing_api_indisponivel_fallback_local_aplicado'))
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
    applyEnvelope(startResult, t('aurion.ph_licensing_api_desabilitada_trial_aplicado_em_fallback_local'))
    const refreshed = await refreshLicensingStatus()
    if (refreshed.source === 'api') {
      setStatusMessage(t('aurion.ph_trial_iniciado_via_licensing_api'))
      return
    }
    setStatusMessage(t('aurion.ph_trial_aplicado_com_contingencia_local_previsivel'))
  }, [applyEnvelope, refreshLicensingStatus])

  const handlePlanUpdate = React.useCallback(
    async (plan: LicensingPlan) => {
      setLicensingState((previous) => ({ ...previous, loading: true, error: null }))
      const updateResult = await licensingAPI.updatePlan({ plan })
      applyEnvelope(updateResult, t('aurion.ph_licensing_api_desabilitada_upgrade_aplicado_em_fallback_local'))
      const refreshed = await refreshLicensingStatus()
      if (refreshed.source === 'api') {
        setStatusMessage(t('aurion.ph_plano_atualizado_para_via_licensing_api_template', undefined, { plan }))
        return
      }
      setStatusMessage(t('aurion.ph_plano_aplicado_em_fallback_local_previsivel_template', undefined, { plan }))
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
          t('aurion.ph_checkout_asaas_criado_para_aguardando_confirmacao_de_pagamento_template', undefined, { cycle: billingCycleLabel(selectedBillingCycle).toLowerCase() })
        )
        return
      }

      if (checkout.status === 'disabled') {
        await handlePlanUpdate(plan)
        setStatusMessage(t('aurion.ph_billing_asaas_desabilitado_fallback_de_licensing_aplicado'))
        return
      }

      await handlePlanUpdate(plan)
      setStatusMessage(t('aurion.ph_falha_no_checkout_asaas_fallback_de_licensing_aplicado'))
    },
    [handlePlanUpdate, handleStartTrial, refreshLicensingStatus, selectedBillingCycle]
  )

  const handleCancelSubscription = React.useCallback(async () => {
    setLicensingState((previous) => ({ ...previous, loading: true, error: null }))
    const result = await licensingAPI.cancelSubscription()
    await refreshLicensingStatus()
    if (result.status === 'canceled') {
      setStatusMessage(t('aurion.ph_assinatura_cancelada_em_safe_mode_e_licensing_atualizado'))
      return
    }
    if (result.status === 'disabled') {
      setStatusMessage(t('aurion.ph_billing_asaas_desabilitado_nenhuma_alteracao_comercial_aplicada'))
      return
    }
    setStatusMessage(result.error || result.detail || t('aurion.ph_falha_ao_cancelar_assinatura'))
  }, [refreshLicensingStatus])

  const loadProjectIntoVestaCanvas = React.useCallback(
    async (
      project: ReturnType<typeof mapProjectRecordToAppProject>,
      options: { resetExisting: boolean; preferPublishedRevision: boolean }
    ) => {
      if (!project.id) {
        return {
          ok: false,
          detail: t('aurion.ph_projeto_sem_project_id_valido_para_abrir_o_vesta'),
        }
      }

      if (options.preferPublishedRevision) {
        const revisionsResponse = await projectsAPI.listRevisions(project.id)
        if (revisionsResponse.error && !String(revisionsResponse.error).includes('404')) {
          return {
            ok: false,
            detail: t('aurion.ph_falha_ao_resolver_revisoes_do_projeto_template', undefined, { error: revisionsResponse.error }),
          }
        }

        const revisions = revisionsResponse.data ?? []
        const latestRevisionId = revisions.at(-1)?.revision_id || ''
        if (latestRevisionId) {
          const loadResponse = await vestaAPI.loadProject(project.id)
          if (loadResponse.error) {
            return {
              ok: false,
              detail: t('aurion.ph_falha_ao_carregar_o_modelo_publicado_do_vesta_template', undefined, { error: loadResponse.error }),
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
          detail: t('aurion.ph_falha_ao_carregar_a_cena_inicial_do_vesta_template', undefined, { error: sceneResponse.error }),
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
          description: seed ? t('aurion.ph_carregado_pelo_product_hub_template', undefined, { label: seed.label }) : project.description || '',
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
        message: t('aurion.ph_project_loaded_template', undefined, { name: project.name }),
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
      setEntryFeedback('creating_project', t('aurion.ph_criando_projeto'), t('aurion.ph_em_preparacao_no_workspace_template', undefined, { name: params.name }))
      beginCanvasEntryTransition(t('aurion.ph_entrando_no_projeto'), t('aurion.ph_canvas_do_vesta_template', undefined, { name: params.name }))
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
        const detail = createResponse.error || t('aurion.ph_falha_ao_criar_o_projeto_real_antes_de_abrir_o_vesta')
        setEntryFeedback('error', t('aurion.ph_project_creation_failed'), detail)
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
      setEntryFeedback('opening_workspace', t('aurion.ph_opening_workspace'), t('aurion.ph_projeto_criado_preparando_handoff_para_o_vesta_template', undefined, { name: project.name }))
      pushLog({
        source: 'product-hub',
        level: 'success',
        message: t('aurion.ph_project_created_template', undefined, { id: project.id }),
      })

      setEntryFeedback('loading_canvas', t('aurion.ph_loading_canvas'), t('aurion.ph_cena_inicial_do_vesta_para_template', undefined, { name: project.name }))
      const loadResult = await loadProjectIntoVestaCanvas(project, {
        resetExisting: true,
        preferPublishedRevision: false,
      })
      if (!loadResult.ok) {
        setEntryFeedback('error', t('aurion.ph_vesta_scene_unavailable'), loadResult.detail)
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
        message: t('aurion.ph_scene_loaded_template', undefined, { id: project.id, mode: loadResult.mode }),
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
      setEntryFeedback('opening_workspace', t('aurion.ph_opening_workspace'), t('aurion.ph_em_reabertura_segura_template', undefined, { name: project.name }))
      beginCanvasEntryTransition(t('aurion.ph_reabrindo_projeto'), t('aurion.ph_workspace_ativo_template', undefined, { name: project.name }))
      setEntryFeedback('loading_canvas', t('aurion.ph_loading_canvas'), t('aurion.ph_restaurando_cena_principal_de_template', undefined, { name: project.name }))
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
        setEntryFeedback('error', t('aurion.ph_vesta_scene_unavailable'), loadResult.detail)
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
        message: t('aurion.ph_scene_restored_template', undefined, { id: project.id, mode: loadResult.mode }),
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
      setTemplatesError(t('aurion.ph_falha_ao_carregar_templates_reais_do_product_hub'))
      setTemplatesLoading(false)
      return response
    }

    setExampleTemplates(response.data?.items ?? [])
    setTemplatesLoading(false)
    return response
  }, [])

  const handleTemplateAction = React.useCallback(
    async (templateId: string) => {
      setEntryFeedback('opening_workspace', t('aurion.ph_opening_workspace'), t('aurion.ph_abrindo_template_no_vesta_template', undefined, { templateId }))
      const response = await templatesAPI.getExampleTemplate(templateId)
      if (response.error || !response.data?.item) {
        const detail = t('aurion.ph_falha_ao_carregar_template_template', undefined, { templateId })
        setEntryFeedback('error', t('aurion.ph_failed_to_load_template'), detail)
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
        description: t('aurion.ph_carregado_como_template_real_do_product_hub_template', undefined, { label: payload.label }),
        metadata: {
          source: 'product_hub',
          entrypoint: 'template',
          template_id: templateId,
          source_path: payload.source_path || '',
        },
        seed: payload,
        message: t('aurion.ph_abriu_o_vesta_com_projeto_criado_seed_pronta_e_cena_carregada_template', undefined, { label: payload.label }),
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
          description: t('aurion.ph_projeto_inicial_criado_pelo_product_hub_com_cena_default_do_vest'),
          metadata: {
            source: 'product_hub',
            entrypoint: 'novo_projeto',
          },
          message: t('aurion.ph_novo_projeto_criado_vesta_aberto_com_cena_inicial_e_ferramenta_p'),
        })
        return
      }

      if (action.id === 'open-project') {
        const candidate = currentProject || recentProjects[0]
        if (candidate) {
          await reopenProjectInVesta(
            candidate,
            t('aurion.ph_projeto_reaberto_vesta_restaurado_com_cena_e_ferramenta_parede_p_template', undefined, { name: candidate.name })
          )
          return
        }

        pushToast({
          source: 'product-hub',
          level: 'warning',
          message: t('aurion.ph_nenhum_projeto_recente_encontrado_um_novo_projeto_real_sera_cria'),
        })
        await prepareVestaEntry({
          name: 'Projeto Recuperado',
          description: t('aurion.ph_projeto_real_criado_pelo_product_hub_porque_nao_havia_projeto_re'),
          metadata: {
            source: 'product_hub',
            entrypoint: 'abrir_projeto_fallback',
          },
          message: t('aurion.ph_nenhum_projeto_recente_encontrado_novo_projeto_criado_e_aberto_n'),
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
          templatesError ? t('aurion.ph_failed_to_load_template') : t('aurion.ph_loading_templates'),
          templatesError || t('aurion.ph_buscando_templates_reais_antes_de_abrir_o_vesta')
        )
        const templateResponse = await loadExampleTemplates()
        const firstTemplate = templateResponse.data?.items?.[0]
        if (firstTemplate) {
          await handleTemplateAction(firstTemplate.template_id)
          return
        }
        setEntryFeedback(
          'error',
          t('aurion.ph_failed_to_load_template'),
          templateResponse.error || t('aurion.ph_nenhum_template_valido_foi_encontrado_para_abrir_no_vesta')
        )
        return
      }

      if (action.id === 'watch-demo') {
        await prepareVestaEntry({
          name: 'Demo Go-to-Market',
          description: t('aurion.ph_demo_controlada_aberta_pelo_product_hub_com_cena_default_do_vest'),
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
      setStatusMessage(t('aurion.ph_label_template', undefined, { label: action.label, description: action.description }))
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
        description: t('aurion.ph_aberto_pelo_product_hub_com_entrada_direta_no_vesta_template', undefined, { title }),
        metadata: {
          source: 'product_hub',
          entrypoint: 'demo_card',
          source_path: sourcePath,
        },
        message: t('aurion.ph_abriu_o_vesta_com_projeto_criado_cena_carregada_e_canvas_pronto_template', undefined, { title }),
      })
    },
    [prepareVestaEntry]
  )

  const handleDisciplineAction = React.useCallback(
    async (discipline: DisciplineDefinition) => {
      const actionKind = disciplineActionKind(discipline, licensingState)
      if (actionKind === 'start_project' && discipline.targetModule) {
        openModuleFromHub(discipline.targetModule)
        setStatusMessage(t('aurion.ph_aberto_no_workspace_canonico_template', undefined, { name: discipline.name }))
        return
      }
      if (actionKind === 'included') {
        setStatusMessage(t('aurion.ph_modulo_incluido_para_este_tenant_no_plano_atual'))
        return
      }
      if (actionKind === 'awaiting_payment') {
        setStatusMessage(t('aurion.ph_pagamento_pendente_entitlements_serao_ativados_apos_webhook_de_c'))
        return
      }
      if (actionKind === 'unavailable') {
        setStatusMessage(t('aurion.ph_modulo_indisponivel_nesta_release_comercial'))
        return
      }

      const allowedNow = await checkEntitlement(discipline.moduleId)
      if (allowedNow && discipline.targetModule) {
        openModuleFromHub(discipline.targetModule)
        setStatusMessage(t('aurion.ph_modulo_liberado_por_entitlement_atualizado'))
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
    return status === 'confirmed' ? t('aurion.ph_confirmado') : t('aurion.ph_preparado')
  }, [])

  React.useEffect(() => {
    let mounted = true

    const loadStatus = async () => {
      setLicensingState((previous) => ({ ...previous, loading: true, error: null }))
      const result = await licensingAPI.getLicensingStatus()
      if (!mounted) {
        return
      }
      applyEnvelope(result, t('aurion.ph_licensing_shell_em_fallback_local_previsivel'))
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
                    alt={t('aurion.ph_aurion_bim_icon')}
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
                        {aurionBrand.productName} {t('aurion.ph_product_hub')}
                      </h1>
                      <span className="rounded-full border border-slate-200 bg-white/85 px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wide text-slate-700">
                        {t('aurion.ph_launcher')}
                      </span>
                      <span className="rounded-full border border-slate-200 bg-white/85 px-2.5 py-1 text-[11px] text-slate-600">
                        {currentProject?.name || t('aurion.ph_nenhum_projeto_ativo')}
                      </span>
                    </div>
                    <p className="mt-1 text-sm max-w-2xl" style={{ color: aurionBrand.colors.textMuted }}>
                      {t('aurion.ph_criar_retomar_importar_ou_abrir_um_template_para_entrar_direto_n')}
                    </p>
                  </div>

                  {!logoError ? (
                    <img
                      src={aurionBrand.assets.logoPrimary}
                      alt={t('aurion.ph_aurion_bim_official_logo')}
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
                        {t('aurion.ph_retry')}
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
                  {t('aurion.ph_plano')}
                </p>
                <p className="mt-1 text-base font-semibold capitalize" style={{ color: aurionBrand.colors.textPrimary }}>
                  {licensingState.plan}
                </p>
                <p className="mt-1 text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                  {licensingState.license_mode === 'dev'
                    ? t('aurion.ph_modo_dev_local_sem_expiracao')
                    : t('aurion.ph_trial_dias_template', undefined, { state: licensingState.trial_active ? t('aurion.badge_active') : t('aurion.ph_inativo'), days: licensingState.days_remaining })}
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
                  {t('aurion.workspace')}
                </p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  {currentProject?.id || t('aurion.ph_project_id_pendente')}
                </p>
                <p className="mt-1 text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                  {currentProject?.revisionId || t('aurion.ph_revision_id_pendente')}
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
                  {t('aurion.entry_context')}
                </p>
                <p className="mt-1 text-sm font-semibold text-slate-900">
                  {recentProjects[0]?.name || t('aurion.ph_ainda_nao_ha_historico_local')}
                </p>
                <p className="mt-1 text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                  {t('aurion.ph_comercial_pagamento_template', undefined, { status: commercialStatusLabel(licensingState.commercial_status), payment: licensingState.payment_status })}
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
                  {t('app.source')}
                </p>
                <p
                  className="mt-1 text-sm font-semibold"
                  style={{ color: aurionBrand.colors.textPrimary }}
                  data-testid="product-hub-source"
                >
                  {t('aurion.ph_source_mode_template', undefined, { source, mode: licensingState.license_mode })}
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
                    {t('aurion.ph_cancelar_assinatura')}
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
            {t('aurion.ph_explorar_demos_templates_modulos_e_comercial')}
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
                {t('aurion.ph_demo_controlada_de_pre_lancamento')}
              </h2>
              <p className="text-sm mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_do_terreno_ao_orcamento_em_minutos_para_engenheiros_e_arquitetos')}
              </p>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_projeto_base_fixo')} <span className="font-medium">examples/go_to_market_demo.json</span>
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
              {t('aurion.ph_roteiro_alvo_80_120s')}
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
                    description: t('aurion.ph_passo_do_roteiro_controlado_template', undefined, { step: index + 1, duration: step.duration }),
                    targetModule: step.targetModule,
                  })
                }
              >
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.ph_passo_template', undefined, { step: index + 1 } )}</div>
                <div className="mt-1 text-sm font-semibold text-slate-900">{step.label}</div>
                <div className="mt-1 text-xs text-slate-500">{t('aurion.ph_tempo_alvo_template', undefined, { duration: step.duration } )}</div>
              </button>
            ))}
          </div>
        </section>

        <SmallBimEditorDemo
          onOpenModule={(moduleId) => {
            openModuleFromHub(moduleId)
            setStatusMessage(t('aurion.ph_demo_bim_comercial_direcionou_o_fluxo_para_template', undefined, { name: getModulePresentation(moduleId).publicName }))
          }}
          onOpenVestaSeed={(seed) => {
            void prepareVestaEntry({
              name: seed.project?.name || seed.label,
              description: t('aurion.ph_convertido_em_seed_real_da_small_bim_demo_template', undefined, { label: seed.label }),
              metadata: {
                source: 'product_hub',
                entrypoint: 'small_bim_demo',
                seed_id: seed.seed_id,
              },
              seed,
              message: t('aurion.ph_abriu_o_vesta_com_projeto_criado_seed_pronta_e_canvas_restaurado_template', undefined, { label: seed.label }),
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
                {t('aurion.ph_showcase_outdoor_e_templates_reais')}
              </h2>
              <p className="text-sm mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_paisagismo_piscinas_esportes_e_templates_de_implantacao_agora_en')}
              </p>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-lg font-semibold text-slate-900">{exampleTemplates.length}</div>
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('verilastro.templates')}</div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-lg font-semibold text-slate-900">{outdoorCatalogCount}</div>
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.ph_outdoor')}</div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-lg font-semibold text-slate-900">{t('aurion.ph_vesta')}</div>
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.ph_bridge')}</div>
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
                  {t('aurion.ph_mapa_de_produto_x_implementacao')}
                </h2>
                <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                  {t('aurion.ph_a_ui_fala_em_nome_de_produto_os_servicos_internos_e_contratos_se')}
                </p>
              </div>
              <span className="text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_compatibilidade_legacy_preservada')}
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
                    <div className="mt-1 text-xs text-slate-500">{t('aurion.ph_surface_canonica_alinhada_ao_produto')}</div>
                  </div>
                )
              })}
            </div>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                {t('aurion.ph_demos_rapidas')}
              </h2>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_fluxos_baseados_nos_exemplos_reais_do_workspace_para_arquitetura')}
              </p>
            </div>
            <span className="text-xs" style={{ color: aurionBrand.colors.textMuted }}>
              {t('aurion.ph_examples_sample_ifc')}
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
                  {t('aurion.ph_fonte_sugerida')} <span className="font-medium text-gray-700">{demo.sourcePath}</span>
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
                  {demo.actionLabel || t('aurion.ph_abrir_demo')}
                </button>
              </article>
            ))}
          </div>
        </section>

        <section className="space-y-2">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                {t('aurion.ph_templates_carregaveis')}
              </h2>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_seeds_reais_com_niveis_grids_zones_orientacao_custo_base_e_hando')}
              </p>
            </div>
            <span className="text-xs" style={{ color: aurionBrand.colors.textMuted }}>
              examples/templates/*.json
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {templatesLoading ? (
              <article className="bg-white border border-slate-200 rounded-lg p-4 flex flex-col gap-3">
                <div className="text-base font-semibold text-slate-900">{t('aurion.ph_carregando_templates')}</div>
                <div className="text-sm text-slate-600">
                  {t('aurion.ph_buscando_seeds_reais_de_onboarding_para_abrir_no_vesta')}
                </div>
              </article>
            ) : null}
            {!templatesLoading && templatesError ? (
              <article className="bg-rose-50 border border-rose-200 rounded-lg p-4 flex flex-col gap-3">
                <div className="text-base font-semibold text-rose-900">{t('aurion.ph_falha_ao_carregar_template')}</div>
                <div className="text-sm text-rose-800">{templatesError}</div>
                <button
                  type="button"
                  className="h-9 px-3 rounded-md text-sm font-medium border border-rose-300 bg-white text-rose-900"
                  onClick={() => void loadExampleTemplates()}
                >
                  {t('aurion.ph_retry')}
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
                    {t('aurion.ph_nivel_is_template', undefined, { domain: template.domain || 'produto', useType: template.use_type || 'seed', count: template.level_count })}
                  </p>
                </div>
                <div className="text-xs text-gray-500">
                  {t('aurion.ph_fonte_real')} <span className="font-medium text-gray-700">{template.source_path}</span>
                </div>
                <div className="flex flex-wrap gap-2 text-[11px] text-slate-500">
                  <span>{t('aurion.ph_paredes_template', undefined, { count: template.wall_count })}</span>
                  <span>{t('aurion.ph_zones_template', undefined, { count: template.zone_count })}</span>
                  <span>{template.module_handoffs.slice(0, 3).join(' / ') || t('aurion.ph_handoff_base')}</span>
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
                  {t('aurion.ph_carregar_no_vesta')}
                </button>
              </article>
            ))}
            {!templatesLoading && !templatesError && exampleTemplates.length === 0 ? (
              <article className="bg-white border border-slate-200 rounded-lg p-4 flex flex-col gap-3">
                <div className="text-base font-semibold text-slate-900">{t('aurion.ph_nenhum_template_encontrado')}</div>
                <div className="text-sm text-slate-600">
                  {t('aurion.ph_o_product_hub_continua_disponivel_para_novo_projeto_abrir_projet')}
                </div>
              </article>
            ) : null}
          </div>
        </section>

        <section className="space-y-2">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                {t('aurion.ph_modulos_canonicos')}
              </h2>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_catalog_athena_e_minerva_seguem_como_suporte_seguro_dentro_deste')}
              </p>
            </div>
            {licensingState.loading ? (
              <span className="text-xs" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_carregando_licensing')}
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
                  description={t('aurion.ph_naming_canonico_ativo_no_produto_template', undefined, { description: discipline.description })}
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
            {t('aurion.ph_planos_e_assinatura')}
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
                {t('aurion.ph_ciclo_de_cobranca')}
              </p>
              <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
                {t('aurion.ph_escolha_mensal_trimestral_ou_anual_para_iniciar_nova_assinatura')}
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
              {t('aurion.ph_bloco_institucional_e_legal')}
            </h2>
            <p className="text-sm mt-1" style={{ color: aurionBrand.colors.textMuted }}>
              {t('aurion.ph_e_um_produto_comercial_proprietario_template', undefined, { software: aurionBrand.legal.software, license: aurionBrand.legal.license })}
            </p>
            <p className="text-xs mt-1" style={{ color: aurionBrand.colors.textMuted }}>
              {t('aurion.ph_titular_ano_base_contato_template', undefined, { owner: aurionBrand.legal.owner, year: aurionBrand.legal.year })}{' '}
              <a href={`mailto:${aurionBrand.legal.contactEmail}`} className="underline">
                {aurionBrand.legal.contactEmail}
              </a>
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <h3 className="text-sm font-semibold" style={{ color: aurionBrand.colors.textPrimary }}>
                {t('aurion.ph_presenca_oficial')}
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
                {t('aurion.ph_base_legal_comercial')}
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
