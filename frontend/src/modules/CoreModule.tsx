import React from 'react'
import { getModulePresentation } from '@/app/modulePresentation'
import {
  normalizeRegistryEngines,
  systemAPI,
  type SystemHealthResponse,
  type SystemIntegrityResponse,
  type SystemModulesResponse,
  type SystemReadyResponse,
} from '@/api/system'
import { Button, Card, CardContent, CardHeader, CardTitle } from '@/components/ui'

export const CoreModule: React.FC = () => {
  const presentation = React.useMemo(() => getModulePresentation('core'), [])
  const [health, setHealth] = React.useState<SystemHealthResponse | null>(null)
  const [ready, setReady] = React.useState<SystemReadyResponse | null>(null)
  const [metrics, setMetrics] = React.useState<Record<string, unknown> | null>(null)
  const [integrity, setIntegrity] = React.useState<SystemIntegrityResponse | null>(null)
  const [modules, setModules] = React.useState<SystemModulesResponse | null>(null)
  const [registryEngines, setRegistryEngines] = React.useState<Array<Record<string, unknown>>>([])
  const [statusMessage, setStatusMessage] = React.useState(
    'Core consolidado a partir de /system, /registry e /system/modules.'
  )
  const [errorMessage, setErrorMessage] = React.useState('')
  const [loading, setLoading] = React.useState(false)

  const refresh = React.useCallback(async () => {
    setLoading(true)
    setErrorMessage('')
    const [healthResponse, readyResponse, metricsResponse, integrityResponse, modulesResponse, registryResponse] = await Promise.all([
      systemAPI.getSystemHealth(),
      systemAPI.getSystemReady(),
      systemAPI.getSystemMetricsBasic(),
      systemAPI.getSystemIntegrity(),
      systemAPI.getSystemModules(),
      systemAPI.getRegistry(),
    ])
    setLoading(false)

    if (healthResponse.error && readyResponse.error && modulesResponse.error) {
      setErrorMessage(healthResponse.error || readyResponse.error || modulesResponse.error || 'Sistema indisponivel.')
      return
    }

    setHealth(healthResponse.data ?? null)
    setReady(readyResponse.data ?? null)
    setMetrics((metricsResponse.data as Record<string, unknown>) ?? null)
    setIntegrity(integrityResponse.data ?? null)
    setModules(modulesResponse.data ?? null)
    setRegistryEngines(normalizeRegistryEngines(registryResponse.data).map((entry) => entry as Record<string, unknown>))
    setStatusMessage('Core sincronizado com sinais reais de readiness, integridade e mapa canonico.')
  }, [])

  React.useEffect(() => {
    void refresh()
  }, [refresh])

  const moduleRows = Array.isArray(modules?.all_modules) ? modules.all_modules.slice(0, 12) : []
  const primaryNavigation = Array.isArray(modules?.primary_navigation) ? modules.primary_navigation : []
  const checks = ready && typeof ready.checks === 'object' && ready.checks ? Object.entries(ready.checks as Record<string, boolean>) : []

  return (
    <div className="h-full overflow-auto bg-slate-50 p-5">
      <div className="mx-auto flex max-w-7xl flex-col gap-4">
        <header className="rounded-2xl border border-slate-200 bg-white p-5">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <div className="text-xs font-medium uppercase tracking-[0.18em] text-slate-500">
                Plataforma Canonica
              </div>
              <h2 className="mt-2 text-2xl font-semibold text-slate-950">{presentation.publicName}</h2>
              <p className="mt-2 max-w-3xl text-sm text-slate-600">{presentation.description}</p>
              <p className="mt-2 max-w-3xl text-sm text-slate-500">
                Core agora expõe o mapa completo do sistema, readiness, integridade e registry sem depender do painel administrativo.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Ready</div>
                <div className="text-sm font-semibold text-slate-900">{String(ready?.ready ?? 'n/a')}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Engines</div>
                <div className="text-sm font-semibold text-slate-900">{registryEngines.length}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Modules</div>
                <div className="text-sm font-semibold text-slate-900">{String(modules?.counts?.total ?? 'n/a')}</div>
              </div>
            </div>
          </div>
        </header>

        <div className="grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,420px)]">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Saude do Sistema</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void refresh()} disabled={loading}>
                    {loading ? 'Atualizando...' : 'Atualizar sistema'}
                  </Button>
                </div>
                <p className="text-sm text-slate-600">{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
                <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Service</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">{String(health?.service || 'n/a')}</div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Status</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">{String(health?.status || 'n/a')}</div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Runtime</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">{String(health?.runtime_env || 'n/a')}</div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Uptime</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">{String(health?.uptime || 'n/a')}</div>
                  </div>
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  Integridade: {String(integrity?.status || 'n/a')} | Requests {String(metrics?.requests_total || 'n/a')} | Errors {String(metrics?.errors_total || 'n/a')}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Mapa Canonico</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  {primaryNavigation.length ? primaryNavigation.map((moduleId) => (
                    <span key={String(moduleId)} className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-600">
                      {String(moduleId)}
                    </span>
                  )) : (
                    <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-600">
                      primary navigation indisponivel
                    </span>
                  )}
                </div>
                <div className="space-y-2">
                  {moduleRows.map((moduleRow) => (
                    <div key={moduleRow.module_id} className="rounded-xl border border-slate-200 bg-white p-3">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div>
                          <div className="font-medium text-slate-900">
                            {moduleRow.canonical_product_name || moduleRow.name}
                          </div>
                          <div className="mt-1 text-xs text-slate-500">
                            {moduleRow.module_id} | {moduleRow.layer}
                          </div>
                        </div>
                        <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
                          {moduleRow.status}
                        </span>
                      </div>
                      <div className="mt-2 text-xs text-slate-500">
                        {moduleRow.description || ''}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Readiness</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                {checks.length ? checks.map(([key, value]) => (
                  <div key={key} className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                    <span>{key}</span>
                    <span className="font-medium text-slate-900">{String(value)}</span>
                  </div>
                )) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    Checks de readiness nao retornaram neste ambiente.
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Registry Engines</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-700">
                {registryEngines.length ? registryEngines.slice(0, 10).map((entry, index) => (
                  <div key={`${String(entry.module || entry.name || index)}_${index}`} className="rounded-xl border border-slate-200 bg-white p-3">
                    <div className="font-medium text-slate-900">{String(entry.module || entry.name || 'engine')}</div>
                    <div className="mt-1 text-xs text-slate-500">{String(entry.base_url || entry.url || 'sem url')}</div>
                  </div>
                )) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-slate-600">
                    Registry vazio neste ambiente.
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
