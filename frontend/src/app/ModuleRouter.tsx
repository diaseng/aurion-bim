import React, { Suspense, lazy } from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { getModulePresentation } from '@/app/modulePresentation'
import { WorkspaceNoticeStrip } from '@/modules/shared/WorkspaceNoticeStrip'
import { useAppStore } from '@/state/appStore'
import { isOnboardingFirstRun } from '@/state/onboardingState'
import type { ModuleType } from '@/types'
import { isPublicDemoMode, isPublicDemoModule } from './publicDemoMode'

const DEMO_BUILD =
  import.meta.env.VITE_AURION_APP_MODE === 'demo' ||
  import.meta.env.VITE_AURION_PUBLIC_DEMO === 'true'

function lazyModule<T extends React.ComponentType<any>>(
  loader: () => Promise<Record<string, unknown>>,
  exportName: string
): React.LazyExoticComponent<T> {
  return lazy(async () => {
    const module = await loader()
    return { default: module[exportName] as T }
  })
}

const ProductHubModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/ProductHubModule'), 'ProductHubModule')
const CoreModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/CoreModule'), 'CoreModule')
const KernelModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/KernelModule'), 'KernelModule')
const EditorModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/EditorModule'), 'EditorModule')
const VestaModule = lazyModule(() => import('@/modules/VestaModule'), 'VestaModule')
const VulcanoModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/VulcanoModule'), 'VulcanoModule')
const NetunoModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/NetunoModule'), 'NetunoModule')
const JupiterModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/JupiterModule'), 'JupiterModule')
const NaiadeModule = lazyModule(() => import('@/modules/NaiadeModule'), 'NaiadeModule')
const AIModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/AIModule'), 'AIModule')
const LaresModule = lazyModule(() => import('@/modules/LaresModule'), 'LaresModule')
const StadiumModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/StadiumModule'), 'StadiumModule')
const ApoloModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/ApoloModule'), 'ApoloModule')
const ToposModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/ToposModule'), 'ToposModule')
const UrbanModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/UrbanModule'), 'UrbanModule')
const FloraModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/FloraModule'), 'FloraModule')
const SaturnoModule = lazyModule(() => import('@/modules/SaturnoModule'), 'SaturnoModule')
const MercurioModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/MercurioModule'), 'MercurioModule')
const CatalogModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/CatalogModule'), 'CatalogModule')
const AtlasModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/AtlasModule'), 'AtlasModule')
const ChronosModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/ChronosModule'), 'ChronosModule')
const HermesModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/HermesModule'), 'HermesModule')
const GaiaModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/GaiaModule'), 'GaiaModule')
const HephaestusModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/HephaestusModule'), 'HephaestusModule')
const AdminModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/AdminModule'), 'AdminModule')
const OnboardingModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/OnboardingModule'), 'OnboardingModule')
const MarketplaceModule = DEMO_BUILD ? null : lazyModule(() => import('@/modules/MarketplaceModule'), 'MarketplaceModule')

function ModuleLoadingState({ activeModule }: { activeModule: ModuleType }) {
  useI18nTick() // re-render ao trocar idioma/país
  const presentation = getModulePresentation(activeModule)

  return (
    <div className="flex h-full min-h-[280px] items-center justify-center bg-slate-100 px-5 py-6">
      <div className="w-full max-w-2xl rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
              {t('aurion.router_workspace_loading')}
            </div>
            <div className="mt-1 text-lg font-semibold text-slate-900">
              {t('aurion.router_opening_template', undefined, { name: translateServerLabel(presentation.publicName) })}
            </div>
            <div className="mt-1 text-sm text-slate-600">
              {t('aurion.router_loading_desc')}
            </div>
          </div>
          <div className="rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-medium text-sky-700">
            {translateServerLabel(presentation.publicSubtitle)}
          </div>
        </div>

        <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-100">
          <div className="h-full w-full rounded-full bg-[linear-gradient(90deg,#0ea5e9_0%,#22c55e_100%)] animate-pulse" />
        </div>

        <WorkspaceNoticeStrip
          className="mt-4"
          items={[
            {
              tone: 'info',
              message: t('aurion.router_loading_notice'),
            },
          ]}
        />
      </div>
    </div>
  )
}

function renderActiveModule(activeModule: ModuleType) {
  if (DEMO_BUILD) {
    switch (activeModule) {
      case 'lares':
      case 'interior':
        return <LaresModule />
      case 'naiade':
        return <NaiadeModule />
      case 'saturno':
        return <SaturnoModule />
      case 'vesta':
      default:
        return <VestaModule />
    }
  }

  switch (activeModule) {
    case 'hub':
      return ProductHubModule ? <ProductHubModule /> : <VestaModule />
    case 'core':
      return CoreModule ? <CoreModule /> : <VestaModule />
    case 'kernel':
      return KernelModule ? <KernelModule /> : <VestaModule />
    case 'editor':
      return EditorModule ? <EditorModule /> : <VestaModule />
    case 'vesta':
      return <VestaModule />
    case 'electrical':
    case 'jupiter':
      return JupiterModule ? <JupiterModule /> : <VestaModule />
    case 'hydraulic':
    case 'netuno':
      return NetunoModule ? <NetunoModule /> : <VestaModule />
    case 'structural':
    case 'vulcano':
      return VulcanoModule ? <VulcanoModule /> : <VestaModule />
    case 'interior':
    case 'lares':
      return <LaresModule />
    case 'naiade':
      return <NaiadeModule />
    case 'ai':
    case 'minerva':
    case 'athena':
      return AIModule ? <AIModule /> : <VestaModule />
    case 'stadium':
      return StadiumModule ? <StadiumModule /> : <VestaModule />
    case 'apolo':
    case 'apollo':
      return ApoloModule ? <ApoloModule /> : <VestaModule />
    case 'topos':
      return ToposModule ? <ToposModule /> : <VestaModule />
    case 'urban':
      return UrbanModule ? <UrbanModule /> : <VestaModule />
    case 'flora':
      return FloraModule ? <FloraModule /> : <VestaModule />
    case 'saturno':
      return SaturnoModule ? <SaturnoModule /> : <VestaModule />
    case 'mercurio':
      return MercurioModule ? <MercurioModule /> : <VestaModule />
    case 'catalog':
      return CatalogModule ? <CatalogModule /> : <VestaModule />
    case 'atlas':
      return AtlasModule ? <AtlasModule /> : <VestaModule />
    case 'chronos':
      return ChronosModule ? <ChronosModule /> : <VestaModule />
    case 'hermes':
      return HermesModule ? <HermesModule /> : <VestaModule />
    case 'gaia':
      return GaiaModule ? <GaiaModule /> : <VestaModule />
    case 'hephaestus':
      return HephaestusModule ? <HephaestusModule /> : <VestaModule />
    case 'plugins':
    case 'marketplace':
      return MarketplaceModule ? <MarketplaceModule /> : <VestaModule />
    case 'admin':
      return <CoreModule />
    case 'onboarding':
      return OnboardingModule ? <OnboardingModule /> : <VestaModule />
    default:
      return <ProductHubModule />
  }
}

export const ModuleRouter: React.FC = () => {
  const activeModule = useAppStore(state => state.activeModule)
  const setActiveModule = useAppStore(state => state.setActiveModule)
  const publicDemo = isPublicDemoMode()
  const panelParam = typeof window !== 'undefined'
    ? new URLSearchParams(window.location.search).get('panel')
    : null
  const moduleParam = typeof window !== 'undefined'
    ? new URLSearchParams(window.location.search).get('module')
    : null
  const forcedModule = moduleParam ? (moduleParam as ModuleType) : null
  const forceHub = panelParam === 'hub'
  const forceAdmin = panelParam === 'admin'
  const forceOnboarding = panelParam === 'onboarding'
  const forceMarketplace = panelParam === 'marketplace'
  const shouldRunOnboarding = !publicDemo && !forcedModule && !forceAdmin && !forceMarketplace && !forceHub && (forceOnboarding || isOnboardingFirstRun())
  const moduleTransitionKey = `${panelParam || 'workspace'}:${activeModule}`

  React.useEffect(() => {
    if (publicDemo) {
      const nextModule = forcedModule && isPublicDemoModule(forcedModule) ? forcedModule : isPublicDemoModule(activeModule) ? activeModule : 'vesta'
      if (nextModule !== activeModule) {
        setActiveModule(nextModule)
      }
      return
    }
    if (!forcedModule || forcedModule === activeModule) {
      return
    }
    setActiveModule(forcedModule)
  }, [activeModule, forcedModule, publicDemo, setActiveModule])

  const requestedModule: ModuleType = React.useMemo(() => {
    if (publicDemo) {
      if (forcedModule && isPublicDemoModule(forcedModule)) {
        return forcedModule
      }
      return isPublicDemoModule(activeModule) ? activeModule : 'vesta'
    }
    if (forcedModule) {
      return forcedModule
    }
    if (shouldRunOnboarding) {
      return 'onboarding'
    }
    if (forceAdmin) {
      return 'admin'
    }
    if (forceMarketplace) {
      return 'marketplace'
    }
    if (forceHub) {
      return 'hub'
    }
    return activeModule
  }, [activeModule, forceAdmin, forceHub, forceMarketplace, forcedModule, publicDemo, shouldRunOnboarding])

  return (
    <div className="h-full">
      <div key={moduleTransitionKey} className="h-full animate-[aurion-module-enter_220ms_ease-out]">
        <Suspense fallback={<ModuleLoadingState activeModule={requestedModule} />}>
          {renderActiveModule(requestedModule)}
        </Suspense>
      </div>
    </div>
  )
}
