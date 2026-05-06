import React from 'react'
import { catalogAPI, type CatalogItem } from '@/api/catalog'
import { CatalogPanel } from './catalog/CatalogPanel'
import { Button, Card, CardContent, CardHeader, CardTitle } from '@/components/ui'

export const CatalogModule: React.FC = () => {
  const [items, setItems] = React.useState<CatalogItem[]>([])
  const [query, setQuery] = React.useState('')
  const [selectedItemId, setSelectedItemId] = React.useState<string | null>(null)
  const [loading, setLoading] = React.useState(false)
  const [statusMessage, setStatusMessage] = React.useState(
    'Catalogo canonico carregado com foco em proveniencia, source_type e prontidao comercial real.'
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
    setStatusMessage(`Catalogo sincronizado com ${nextItems.length} item(ns) reais do registry atual.`)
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
                Produto Canonico
              </div>
              <h2 className="mt-2 text-2xl font-semibold text-slate-950">Catalog</h2>
              <p className="mt-2 max-w-3xl text-sm text-slate-600">
                Proveniencia, fabricante, linha de produto, source_type e confianca comercial expostos sobre o registry real.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Items</div>
                <div className="text-sm font-semibold text-slate-900">{items.length}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Reais</div>
                <div className="text-sm font-semibold text-slate-900">
                  {items.filter((item) => !item.placeholder).length}
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Com fabricante</div>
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
                <CardTitle>Catalog Surface</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void refresh()} disabled={loading}>
                    {loading ? 'Atualizando...' : 'Atualizar catalogo'}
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
                    setStatusMessage(`Catalog item ${item.name} selecionado para handoff real de produto.`)
                  }}
                />
              </CardContent>
            </Card>
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Resumo Comercial</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  O Catalog deixa de ser apoio invisivel e passa a comunicar confianca comercial, binding tecnico e proveniencia clara.
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  Nenhum item e “embelezado” artificialmente: placeholder continua marcado como placeholder e readiness comercial vem dos dados reais.
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Item Selecionado</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-700">
                {selectedItem ? (
                  <>
                    <div>
                      <span className="font-semibold text-slate-900">Nome:</span> {selectedItem.name}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">Disciplina:</span> {selectedItem.discipline}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">source_type:</span> {selectedItem.source_type}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">Fabricante:</span> {selectedItem.manufacturer || 'n/a'}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">Linha:</span> {selectedItem.product_line || 'n/a'}
                    </div>
                    <div>
                      <span className="font-semibold text-slate-900">SINAPI:</span> {selectedItem.sinapi_code || 'n/a'}
                    </div>
                  </>
                ) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-slate-600">
                    Nenhum item selecionado.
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
