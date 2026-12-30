import React from 'react'
import { getModulePresentation, resolveModulePresentationId } from '@/app/modulePresentation'
import { switchWorkspaceModule } from '@/app/workspaceModuleSwitch'
import { useAppStore } from '@/state/appStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import type { ModuleType, RevisionSummary } from '@/types'
import { loadLatestPublishedRevision } from '@/modules/shared/revisionContext'
import { isPublicDemoMode } from '@/app/publicDemoMode'
import { LanguageSelector, currentLocale, t, useI18nTick } from '@/i18n/LanguageSelector'
import type { MessageKey } from '@/i18n/messages'

interface HeaderProps {
  immersive: boolean
  canvasDominant: boolean
}

interface ModuleTabGroup {
  id: string
  label: string
  labelKey: MessageKey
  modules: ModuleType[]
}

const MODULE_TAB_GROUPS: ModuleTabGroup[] = [
  {
    id: 'core',
    label: 'NÚCLEO',
    labelKey: 'aurion.core',
    modules: ['core', 'kernel', 'editor'],
  },
  {
    id: 'disciplines',
    label: 'DISCIPLINAS',
    labelKey: 'aurion.disciplines_caps',
    modules: ['vesta', 'vulcano', 'jupiter', 'netuno', 'saturno', 'mercurio', 'flora', 'topos', 'lares', 'naiade', 'stadium', 'apolo'],
  },
  {
    id: 'platform',
    label: 'PLATAFORMA / IA',
    labelKey: 'aurion.platform_ai',
    modules: ['minerva', 'athena', 'hephaestus', 'atlas', 'chronos', 'hermes', 'gaia', 'ai', 'urban', 'plugins'],
  },
]

function cardClasses(emphasis = false): string {
  return emphasis
    ? 'rounded-full border border-cyan-200/30 bg-cyan-200/14 px-3 py-1.5 shadow-sm backdrop-blur'
    : 'rounded-full border border-white/10 bg-white/8 px-3 py-1.5 shadow-sm backdrop-blur'
}

function formatTimestamp(value?: string | null): string {
  if (!value) {
    return 'n/a'
  }
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) {
    return value
  }
  return new Intl.DateTimeFormat(currentLocale(), {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date)
}

function isTabActive(activeModule: ModuleType, candidate: ModuleType): boolean {
  return resolveModulePresentationId(activeModule) === resolveModulePresentationId(candidate)
}

export const Header: React.FC<HeaderProps> = ({ immersive, canvasDominant }) => {
  const activeModule = useAppStore((state) => state.activeModule)
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const activeWorkspaceViewKind = useAppStore((state) => state.activeWorkspaceViewKind)
  const activeScaleLabel = useAppStore((state) => state.activeScaleLabel)
  const presentation = getModulePresentation(activeModule)
  const hud = useWorkspaceShellStore((state) => state.hud)
  const workflowMode = useWorkspaceShellStore((state) => state.workflowMode)
  const selectionSummary = useWorkspaceShellStore((state) => state.selectionSummary)
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [loadingRevision, setLoadingRevision] = React.useState(false)
  const publicDemo = isPublicDemoMode()
  useI18nTick() // re-render ao trocar idioma/país no seletor

  React.useEffect(() => {
    if (!currentProject?.id) {
      setLatestRevision(null)
      setLoadingRevision(false)
      return
    }

    let cancelled = false
    setLoadingRevision(true)
    void loadLatestPublishedRevision(currentProject.id)
      .then((result) => {
        if (cancelled) {
          return
        }
        setLoadingRevision(false)
        if (result.error) {
          setLatestRevision(null)
          return
        }

        const resolvedRevisionId = result.revisionId || currentProject.revisionId || ''
        setLatestRevision(result.latestRevision)

        if (resolvedRevisionId && currentProject.revisionId !== resolvedRevisionId) {
          setProject({
            ...currentProject,
            revisionId: resolvedRevisionId,
          })
        }
      })
      .catch(() => {
        if (!cancelled) {
          setLoadingRevision(false)
          setLatestRevision(null)
        }
      })

    return () => {
      cancelled = true
    }
  }, [currentProject, setProject])

  const activeRevisionId = currentProject?.revisionId || latestRevision?.revision_id || ''

  const handleModuleSwitch = React.useCallback(
    (moduleId: ModuleType) => {
      switchWorkspaceModule(moduleId)
    },
    []
  )

  const minimalContextCards = [
    {
      label: t('app.project'),
      value: currentProject?.name || t('aurion.no_project'),
      detail: currentProject?.id || t('aurion.new_project_lower'),
      emphasis: true,
    },
    {
      label: t('aurion.scale'),
      value: activeScaleLabel,
      detail: activeWorkspaceViewKind,
    },
    ...(!canvasDominant
      ? [
          {
            label: t('aurion.tool'),
            value: hud.toolLabel,
            detail: workflowMode,
          },
        ]
      : []),
  ]

  if (canvasDominant) {
    return (
      <header
        className="sticky top-0 z-40 border-b px-2 py-px shadow-[0_1px_0_rgba(15,23,42,0.18)]"
        style={{
          borderColor: '#16335e',
          background: 'linear-gradient(90deg, rgba(8,30,66,0.90) 0%, rgba(15,23,42,0.90) 100%)',
        }}
      >
        <div className="flex h-[14px] min-w-0 items-center justify-between gap-1.5">
          <div className="flex min-w-0 items-center gap-1">
            <img
              src="/branding/aurion_bim_logo_principal.png"
              alt="Aurion BIM"
              className="h-3 w-auto shrink-0 rounded-sm bg-white/95 px-1 py-px"
            />
            <span className="truncate text-[8px] font-semibold uppercase tracking-[0.16em] text-slate-200">
              {presentation.publicName}
            </span>
          </div>
          <div className="hidden min-w-0 items-center gap-1 text-[8px] text-slate-400 sm:flex">
            <span className="max-w-[132px] truncate">{currentProject?.name || t('aurion.new_project')}</span>
            {activeRevisionId ? <span className="text-slate-500">/</span> : null}
            {activeRevisionId ? <span className="max-w-[76px] truncate">{activeRevisionId}</span> : null}
            <LanguageSelector />
          </div>
        </div>
      </header>
    )
  }

  return (
    <header
      className={`sticky top-0 z-40 border-b px-3 shadow-sm transition-all ${canvasDominant ? 'py-px' : 'py-0.5'}`}
      style={{
        borderColor: '#16335e',
        background:
          'linear-gradient(90deg, rgba(8,30,66,0.98) 0%, rgba(9,46,99,0.98) 52%, rgba(15,23,42,0.98) 100%)',
      }}
    >
      <div className={`flex flex-col ${canvasDominant ? 'gap-0.5' : 'gap-1'}`}>
        <div className={`flex flex-col ${canvasDominant ? 'gap-1' : 'gap-1.5'} xl:flex-row xl:items-center xl:justify-between`}>
          <div className="flex min-w-0 items-center gap-1.5">
            <img
              src="/branding/aurion_bim_logo_principal.png"
              alt="Aurion BIM"
              className={`w-auto shrink-0 rounded-md bg-white/95 px-2 py-0.5 ${canvasDominant ? 'h-[18px]' : 'h-5'}`}
            />
            <div className="min-w-0">
              <div className={`font-semibold uppercase tracking-[0.2em] text-slate-300 hidden sm:block ${canvasDominant ? 'text-[8px]' : 'text-[9px]'}`}>
                {presentation.publicName}
              </div>
              <div className={`font-semibold text-white hidden xl:block truncate ${canvasDominant ? 'text-[11px]' : 'text-xs'}`}>
                {currentProject?.name || t('aurion.new_project')}
              </div>
            </div>
          </div>

          <div className={`flex flex-wrap items-center justify-start xl:justify-end ${canvasDominant ? 'gap-1' : 'gap-1.5'}`}>
            <LanguageSelector />
            {minimalContextCards.map((card) => (
              <div
                key={card.label}
                className={`rounded-full border border-white/10 bg-white/6 shadow-sm backdrop-blur ${
                  canvasDominant ? 'px-2 py-0.5' : 'px-2 py-1'
                }`}
              >
                {!canvasDominant ? (
                  <span className="text-[9px] uppercase tracking-[0.16em] text-slate-300 hidden md:inline">{card.label}: </span>
                ) : null}
                <span className={`font-semibold text-white ${canvasDominant ? 'text-[11px]' : 'text-xs'}`}>{card.value}</span>
              </div>
            ))}
          </div>
        </div>

        {!publicDemo && !canvasDominant ? (
          <nav className="-mx-1 hidden overflow-x-auto pb-0.5 lg:block" aria-label={t('aurion.modules_aria')}>
            <div className="flex min-w-max gap-2 px-1">
              {MODULE_TAB_GROUPS.map((group) => (
                <div
                  key={group.id}
                  role="group"
                  aria-label={t(group.labelKey)}
                  className="hidden min-w-fit rounded-lg border border-white/10 bg-white/5 px-2 py-0.5 backdrop-blur xl:block"
                >
                  <div className="flex flex-wrap gap-1">
                    {group.modules.map((moduleId) => {
                      const modulePresentation = getModulePresentation(moduleId)
                      const active = isTabActive(activeModule, moduleId)
                      return (
                        <button
                          key={moduleId}
                          type="button"
                          title={`${modulePresentation.publicName}`}
                          className={`group flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-left transition ${
                            active
                              ? 'border-white bg-white text-slate-950 shadow-sm'
                              : 'border-white/10 bg-white/4 text-white hover:bg-white/10'
                          }`}
                          onClick={() => handleModuleSwitch(moduleId)}
                        >
                          <img
                            src={modulePresentation.brandIconPath}
                            alt={modulePresentation.publicName}
                            className={`h-4 w-4 rounded border p-px ${
                              active ? 'border-slate-200 bg-slate-50' : 'border-white/10 bg-white/10'
                            }`}
                          />
                          <div className="truncate text-[10px] font-semibold">{modulePresentation.publicName}</div>
                        </button>
                      )
                    })}
                  </div>
                </div>
              ))}
            </div>
          </nav>
        ) : null}
      </div>
    </header>
  )
}
