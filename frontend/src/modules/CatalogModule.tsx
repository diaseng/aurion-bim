import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { catalogAPI, type CatalogItem } from '@/api/catalog'
import { CatalogPanel } from './catalog/CatalogPanel'
import { Button, Card, CardContent, CardHeader, CardTitle } from '@/components/ui'

export const CatalogModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  const [items, setItems] = React.useState<CatalogItem[]>([])
  const [query, setQuery] = React.useState('')
  const [selectedItemId, setSelectedItemId] = React.useState<string | null>(null)
  const [loading, setLoading] = React.useState(false)
  const [statusMessage, setStatusMessage] = React.useState(
    t('aurion.cat_initial_status')
  )
  const [errorMessage, setErrorMessage] = React.useState('')

  const refresh = React.useCallback(async () => {
    setLoading(true)
    setErrorMessage('')
    const response = await catalogAPI.listItems()
    setLoading(false)
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    const nextItems = response.data?.items ?? []
    setItems(nextItems)
    setSelectedItemId((current) => current || nextItems[0]?.id || null)
    setStatusMessage(t('aurion.cat_synced_template', undefined, { count: nextItems.length }))
  }, [])

  React.useEffect(() => {
    void refresh()
  }, [refresh])

  const selectedItem = React.useMemo(
    () => items.find((item) => item.id === selectedItemId) ?? null,
    [items, selectedItemId]
  )

  return (
    <div className="h-full overflow-auto bg-slate-50 p-5">
      <div className="mx-auto flex max-w-7xl flex-col gap-4">
        <header className="rounded-2xl border border-slate-200 bg-white p-5">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <div className="text-xs font-medium uppercase tracking-[0.18em] text-slate-500">
                {t('aurion.cat_canonical_product')}
              </div>
              <h2 className="mt-2 text-2xl font-semibold text-slate-950">{t('aurion.cat_catalog')}</h2>
              <p className="mt-2 max-w-3xl text-sm text-slate-600">
                {t('aurion.cat_subtitle')}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.cat_items')}</div>
                <div className="text-sm font-semibold text-slate-900">{items.length}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.cat_real')}</div>
                <div className="text-sm font-semibold text-slate-900">
                  {items.filter((item) => !item.placeholder).length}
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.cat_with_manufacturer')}</div>
                <div className="text-sm font-semibold text-slate-900">
                  {items.filter((item) => Boolean(item.manufacturer)).length}
                </div>
              </div>
            </div>
          </div>
        </header>

        <div className="grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,420px)]">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.cat_surface')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void refresh()} disabled={loading}>
                    {loading ? t('aurion.cat_updating') : t('aurion.cat_refresh')}
                  </Button>
                </div>
                <p className="text-sm text-slate-600">{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
                <CatalogPanel
                  items={items}
                  loading={loading}
                  selectedItemId={selectedItemId}
                  query={query}
                  onQueryChange={setQuery}
                  onSelectItem={(item) => setSelectedItemId(item.id)}
                  onClearSelection={() => setSelectedItemId(null)}
                  onInsertItem={(item) => {
                    setSelectedItemId(item.id)
                    setStatusMessage(t('aurion.cat_selected_handoff_template', undefined, { name: item.name }))
                  }}
                />
              </CardContent>
            </Card>
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.cat_commercial_summary')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  {t('aurion.cat_commercial_note1')}
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  {t('aurion.cat_commercial_note2')}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.cat_selected_item')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-700">
                {selectedItem ? (
                  <>
                    <div>
                      <span className="font-semibold text-slate-900">{t('aurion.cat_name_colon')}</span> {selectedItem.name}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">{t('aurion.cat_discipline_colon')}</span> {selectedItem.discipline}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">{t('aurion.cat_source_type_colon')}</span> {selectedItem.source_type}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">{t('aurion.cat_manufacturer_colon')}</span> {selectedItem.manufacturer || t('aurion.pipeline_na')}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">{t('aurion.cat_line_colon')}</span> {selectedItem.product_line || t('aurion.pipeline_na')}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">{t('aurion.cat_sinapi_colon')}</span> {selectedItem.sinapi_code || t('aurion.pipeline_na')}
                    </div>
                  </>
                ) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-slate-600">
                    {t('aurion.cat_none_selected')}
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
