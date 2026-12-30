import React from 'react'
import { getModulePresentation, resolveModulePresentationId } from '@/app/modulePresentation'
import { switchWorkspaceModule } from '@/app/workspaceModuleSwitch'
import { useAppStore } from '@/state/appStore'
import type { ModuleType } from '@/types'
import { DEMO_MODULES, isDemoMode } from '@/app/appMode'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

const WORKSPACE_MODULES: ModuleType[] = [
  'vesta',
  'lares',
  'naiade',
  'topos',
  'flora',
  'jupiter',
  'netuno',
  'vulcano',
  'saturno',
  'mercurio',
  'stadium',
  'apolo',
]

function isModuleActive(activeModule: ModuleType, moduleId: ModuleType): boolean {
  return resolveModulePresentationId(activeModule) === resolveModulePresentationId(moduleId)
}

export const ModuleSwitcherBar: React.FC = () => {
  const activeModule = useAppStore((state) => state.activeModule)
  const modules = isDemoMode() ? DEMO_MODULES : WORKSPACE_MODULES
  useI18nTick() // re-render ao trocar idioma/país no seletor

  return (
    <nav
      aria-label={t('aurion.workspace_module_selector_aria')}
      data-testid="module-selector"
      className="z-30 shrink-0 border-b border-slate-200 bg-white/95 px-2 py-1 shadow-sm backdrop-blur"
    >
      <div className="flex min-w-0 items-center gap-1 overflow-x-auto">
        {modules.map((moduleId) => {
          const presentation = getModulePresentation(moduleId)
          const active = isModuleActive(activeModule, moduleId)
          return (
            <button
              key={moduleId}
              type="button"
              title={presentation.publicName}
              aria-current={active ? 'page' : undefined}
              data-testid={`workspace-module-switch-${moduleId}`}
              data-module-testid={`module-${moduleId}`}
              onClick={() => switchWorkspaceModule(moduleId)}
              className={`flex h-8 shrink-0 items-center gap-1.5 rounded-md border px-2 text-[11px] font-semibold transition ${
                active
                  ? 'border-sky-300 bg-sky-50 text-sky-900 shadow-sm'
                  : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50'
              }`}
            >
              <img
                src={presentation.brandIconPath}
                alt=""
                className={`h-5 w-5 rounded border p-px ${
                  active ? 'border-sky-200 bg-white' : 'border-slate-200 bg-slate-50'
                }`}
              />
              <span>{presentation.publicName}</span>
              <span data-testid={`module-${moduleId}`} className="sr-only">
                {presentation.publicName}
              </span>
            </button>
          )
        })}
      </div>
    </nav>
  )
}
