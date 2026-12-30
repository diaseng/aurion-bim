import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { Header } from '@/components/layout/Header'
import { ModuleSwitcherBar } from '@/components/layout/ModuleSwitcherBar'
import { Sidebar } from '@/components/layout/Sidebar'
import { MainPanel } from '@/components/layout/MainPanel'
import { PropertiesPanel } from '@/components/layout/PropertiesPanel'
import { ConsolePanel } from '@/components/layout/ConsolePanel'
import type { LayoutPresetId } from './modulePresentation'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import { useAppStore } from '@/state/appStore'
import { useProjectStore } from '@/state/projectStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import { licensingAPI, type LicensingSessionState } from '@/api/licensing'
import { resolveApiBaseUrl } from '@/api/base'
import {
  createLicensingState,
  loadLicensingState,
  saveLicensingState,
  type LicensingStateModel,
} from '@/state/licensingState'
import { prefersPixelLockedShell, resolveChromeProfile, resolveWorkflowMode } from './workspaceExperience'
import { getPublicDemoSessionId, isPublicDemoMode, resetPublicDemoClientState } from './publicDemoMode'

interface AppShellProps {
  children: React.ReactNode
}

function compactToastMessage(message: string): string {
  const normalized = String(message || '').replace(/\s+/g, ' ').trim()
  if (!normalized) {
    return ''
  }
  const segments = normalized
    .split('|')
    .map((segment) => segment.trim())
    .filter(Boolean)
  const compact = (segments.length ? segments.slice(0, 2).join(' | ') : normalized).trim()
  if (compact.length <= 120) {
    return compact
  }
  return `${compact.slice(0, 117).trimEnd()}...`
}

export const AppShell: React.FC<AppShellProps> = ({ children }) => {
  useI18nTick() // re-render ao trocar idioma/país
  const [layoutPreset, setLayoutPreset] = React.useState<LayoutPresetId>('modeling')
  const [showSidebar, setShowSidebar] = React.useState(false)
  const [showProperties, setShowProperties] = React.useState(true)
  const [showConsole, setShowConsole] = React.useState(false)
  const activeModule = useAppStore((state) => state.activeModule)
  const resetForPublicDemo = useAppStore((state) => state.resetForPublicDemo)
  const editMode = useAppStore((state) => state.editMode)
  const selectedElements = useAppStore((state) => state.selectedElements)
  const toasts = useRuntimeFeedbackStore((state) => state.toasts)
  const dismissToast = useRuntimeFeedbackStore((state) => state.dismissToast)
  const pushToast = useRuntimeFeedbackStore((state) => state.pushToast)
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const activeRibbonAction = useWorkspaceShellStore((state) => state.activeRibbonAction)
  const interactionState = useWorkspaceShellStore((state) => state.interactionState)
  const focusMode = useWorkspaceShellStore((state) => state.focusMode)
  const selectionSummary = useWorkspaceShellStore((state) => state.selectionSummary)
  const entryTransition = useWorkspaceShellStore((state) => state.entryTransition)
  const setWorkflowMode = useWorkspaceShellStore((state) => state.setWorkflowMode)
  const setShellFocusMode = useWorkspaceShellStore((state) => state.setFocusMode)
  const resetModuleContext = useWorkspaceShellStore((state) => state.resetModuleContext)
  const [licensingState, setLicensingState] = React.useState<LicensingStateModel>(() => loadLicensingState())
  const [sessionState, setSessionState] = React.useState<LicensingSessionState | null>(null)
  const visibleToasts = React.useMemo(() => toasts.slice(0, 2), [toasts])
  const suppressLicensingToast = prefersPixelLockedShell(activeModule)
  const publicDemo = isPublicDemoMode()

  React.useEffect(() => {
    if (!publicDemo) {
      return
    }

    const resetDemo = async () => {
      resetPublicDemoClientState()
      useProjectStore.getState().resetProject()
      resetForPublicDemo()
      resetModuleContext({
        action: 'Selecionar',
        section: 'architecture',
        tool: 'Selecionar',
        mode: t('aurion.shell_vesta_ready'),
        hint: t('aurion.select_tool_hint'),
      })
      setShellFocusMode(false)
      setShowSidebar(false)
      setShowProperties(false)
      setShowConsole(false)

      if (window.__AURION_RUNTIME_CONFIG__?.browserMockBackend === true) {
        return
      }

      const controller = new AbortController()
      const timeout = window.setTimeout(() => controller.abort(), 1200)
      try {
        await fetch(`${resolveApiBaseUrl()}/demo/reset`, {
          method: 'POST',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            'X-Aurion-Demo-Session': getPublicDemoSessionId(),
          },
          body: JSON.stringify({ mode: 'public_demo' }),
          signal: controller.signal,
        })
      } catch {
        // The static fallback still works without a reset endpoint.
      } finally {
        window.clearTimeout(timeout)
      }
    }

    void resetDemo()
  }, [publicDemo, resetForPublicDemo, resetModuleContext, setShellFocusMode])

  React.useEffect(() => {
    setWorkflowMode(resolveWorkflowMode(activeModule))
  }, [activeModule, setWorkflowMode])

  React.useEffect(() => {
    if (!prefersPixelLockedShell(activeModule)) {
      return
    }
    setShowSidebar(false)
    setShowProperties(false)
    setShowConsole(false)
  }, [activeModule])

  const chrome = React.useMemo(
    () =>
      resolveChromeProfile({
        activeModule,
        showSidebar,
        showProperties,
        showConsole,
        focusMode,
        interactionState,
        hasSelectionContext: selectedElements.length > 0 || Boolean(selectionSummary),
        activeRibbonAction,
        editMode,
      }),
    [activeModule, activeRibbonAction, editMode, focusMode, interactionState, selectedElements.length, selectionSummary, showConsole, showProperties, showSidebar]
  )

  React.useEffect(() => {
    if (!toasts.length) {
      return
    }
    const timers = toasts.map((toast) =>
      window.setTimeout(() => dismissToast(toast.id), toast.level === 'error' ? 6000 : 4200)
    )
    return () => {
      timers.forEach((timer) => window.clearTimeout(timer))
    }
  }, [dismissToast, toasts])

  React.useEffect(() => {
    let active = true

    const syncSecurity = async () => {
      const licensingEnvelope = await licensingAPI.getLicensingStatus()
      if (!active) {
        return
      }

      const nextLicensingState = createLicensingState(licensingEnvelope.shell, {
        error: licensingEnvelope.error ?? null,
      })
      setLicensingState(nextLicensingState)
      saveLicensingState(nextLicensingState)

      const validatedSession = await licensingAPI.validateSession({
        tenant_id: licensingEnvelope.tenant_id,
      })
      if (!active) {
        return
      }

      if (validatedSession.valid) {
        setSessionState(validatedSession)
        return
      }

      const startedSession = await licensingAPI.startSession({
        tenant_id: licensingEnvelope.tenant_id,
      })
      if (!active) {
        return
      }

      setSessionState(startedSession)

      if (
        licensingEnvelope.shell.license_mode !== 'dev' &&
        (!startedSession.valid || licensingEnvelope.shell.trial_active === false)
      ) {
        const licensingMessage = licensingEnvelope.shell.trial_active === false
          ? t('aurion.trial_expired')
          : t('aurion.shell_session_restricted')
        if (suppressLicensingToast) {
          pushLog({
            level: 'warning',
            source: t('aurion.shell_licensing'),
            message: licensingMessage,
          })
        } else {
          pushToast({
            level: 'warning',
            source: t('aurion.shell_licensing'),
            message: licensingMessage,
          })
        }
      }
    }

    void syncSecurity()
    const timer = window.setInterval(() => {
      void syncSecurity()
    }, 60000)

    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [pushLog, pushToast, suppressLicensingToast])

  return (
    <div className="relative h-screen flex flex-col bg-slate-100">
      <Header
        immersive={chrome.immersive}
        canvasDominant={chrome.canvasDominant}
      />
      <ModuleSwitcherBar />

      <div className="flex min-h-0 flex-1 overflow-hidden">
        {chrome.showSidebar ? (
          <Sidebar layoutPreset={layoutPreset} onLayoutPresetChange={setLayoutPreset} />
        ) : null}

        <div className="flex min-w-0 flex-1 overflow-hidden">
          <MainPanel
            layoutPreset={layoutPreset}
            showSidebar={chrome.showSidebar}
            showProperties={chrome.showProperties}
            immersive={chrome.immersive}
            compactRibbon={chrome.compactRibbon}
            canvasDominant={chrome.canvasDominant}
            focusMode={focusMode}
            onToggleSidebar={() => setShowSidebar((current) => !current)}
            onToggleProperties={() => setShowProperties((current) => !current)}
          >
            {children}
          </MainPanel>

          {chrome.showProperties ? <PropertiesPanel layoutPreset={layoutPreset} immersive={chrome.immersive} /> : null}
        </div>
      </div>

      {chrome.showConsole ? <ConsolePanel layoutPreset={layoutPreset} immersive={chrome.immersive} /> : null}

      {toasts.length ? (
        <div className="pointer-events-none fixed bottom-3 right-3 z-[80] flex w-full max-w-[236px] flex-col gap-1">
          {visibleToasts.map((toast) => (
            <div
              key={toast.id}
              title={translateServerLabel(toast.message)}
              className={`rounded-xl border px-2.5 py-2 text-left text-[9px] shadow-[0_10px_20px_rgba(15,23,42,0.08)] backdrop-blur ${
                toast.level === 'error'
                  ? 'border-rose-200/50 bg-rose-50/82 text-rose-800'
                  : toast.level === 'warning'
                    ? 'border-amber-200/50 bg-amber-50/82 text-amber-800'
                    : toast.level === 'success'
                      ? 'border-emerald-200/50 bg-emerald-50/82 text-emerald-800'
                      : 'border-sky-200/50 bg-sky-50/82 text-sky-800'
              }`}
            >
              <div className="text-[8px] font-semibold uppercase tracking-[0.16em] opacity-70">
                {translateServerLabel(toast.source)}
              </div>
              <div className="mt-0.5 font-medium leading-3.5 [display:-webkit-box] [-webkit-box-orient:vertical] [-webkit-line-clamp:2] overflow-hidden">
                {compactToastMessage(translateServerLabel(toast.message))}
              </div>
            </div>
          ))}
          {toasts.length > visibleToasts.length ? (
            <div className="self-end rounded-full border border-slate-300/70 bg-white/78 px-2 py-1 text-[8px] font-semibold uppercase tracking-[0.16em] text-slate-500 shadow-sm backdrop-blur">
              {t('aurion.shell_notices_template', undefined, { count: toasts.length - visibleToasts.length })}
            </div>
          ) : null}
        </div>
      ) : null}

      {entryTransition.active ? (
        <div className="pointer-events-none absolute inset-0 z-[90] overflow-hidden">
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(15,23,42,0.12)_0%,rgba(15,23,42,0.68)_55%,rgba(2,6,23,0.92)_100%)] backdrop-blur-[5px]" />
          <div className="absolute inset-0 aurion-entry-grid opacity-40" />
          <div className="absolute left-1/2 top-1/2 w-[68vw] max-w-[920px] -translate-x-1/2 -translate-y-1/2 rounded-lg border border-white/12 bg-white/8 p-8 shadow-2xl animate-[aurion-enter_680ms_ease-out_forwards]">
            <div className="text-[12px] font-semibold uppercase tracking-[0.28em] text-cyan-100">{t('aurion.shell_entry_transition')}</div>
            <div className="mt-4 flex items-center justify-between gap-6">
              <div>
                <div className="text-3xl font-semibold text-white">{translateServerLabel(entryTransition.label)}</div>
                <div className="mt-2 text-sm text-slate-200">{translateServerLabel(entryTransition.detail)}</div>
              </div>
              <div className="rounded-full border border-white/15 bg-white/10 px-4 py-2 text-sm text-slate-100">
                {entryTransition.targetModule || activeModule}
              </div>
            </div>
            <div className="mt-6 h-2 overflow-hidden rounded-full bg-white/10">
              <div className="h-full w-full origin-left rounded-full bg-[linear-gradient(90deg,#38bdf8_0%,#22c55e_100%)] animate-[aurion-progress_720ms_ease-out_forwards]" />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )
}
