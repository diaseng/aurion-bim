import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { Button } from '@/components/ui'
import {
  addViewToSheet,
  createDefaultSheet,
  renderSheet2D,
  validateSheetConsistency,
  type AurionDocumentationView,
  type AurionPaperSize,
  type AurionSheet,
  type AurionSheetOrientation,
  type VestaDocumentationPackage,
} from './vestaDocumentationEngine'

interface VestaSheetDocumentationPanelProps {
  documentation: VestaDocumentationPackage
  modelRevision: number
  projectName?: string
  onStatus?: (message: string) => void
}

const PAPER_OPTIONS: AurionPaperSize[] = ['A4', 'A3', 'A2', 'A1']
const SCALE_OPTIONS = ['1:100', '1:75', '1:50', '1:25', '1:10']

function primitiveStyle(
  primitive: { x: number; y: number; width: number; height: number },
  paper: { widthMm: number; heightMm: number }
): React.CSSProperties {
  return {
    left: `${(primitive.x / paper.widthMm) * 100}%`,
    top: `${(primitive.y / paper.heightMm) * 100}%`,
    width: `${(primitive.width / paper.widthMm) * 100}%`,
    height: `${(primitive.height / paper.heightMm) * 100}%`,
  }
}

function viewTypeLabel(type: AurionDocumentationView['type']): string {
  if (type === 'plan') return t('aurion.plan_view')
  if (type === 'section') return t('aurion.section')
  if (type === 'elevation') return t('aurion.sheet_elevation')
  if (type === '3d') return '3D'
  if (type === 'schedule') return t('aurion.sheet_schedule')
  return t('aurion.sheet_quantity')
}

export function VestaSheetDocumentationPanel({
  documentation,
  modelRevision,
  projectName = 'Aurion BIM',
  onStatus,
}: VestaSheetDocumentationPanelProps) {
  useI18nTick() // re-render ao trocar idioma/país
  const signature = React.useMemo(
    () => `${modelRevision}:${documentation.views.length}:${documentation.sheets.length}`,
    [documentation.sheets.length, documentation.views.length, modelRevision]
  )
  const [sheets, setSheets] = React.useState<AurionSheet[]>(() =>
    documentation.sheets.length
      ? documentation.sheets
      : [createDefaultSheet(documentation.views, { sourceModelRevision: modelRevision, projectName })]
  )
  const [activeSheetId, setActiveSheetId] = React.useState<string>(() => sheets[0]?.id ?? '')
  const [selectedViewId, setSelectedViewId] = React.useState<string>(() => documentation.views[0]?.id ?? '')
  const [paperSize, setPaperSize] = React.useState<AurionPaperSize>('A3')
  const [orientation, setOrientation] = React.useState<AurionSheetOrientation>('landscape')
  const [scale, setScale] = React.useState('1:50')

  React.useEffect(() => {
    const nextSheets = documentation.sheets.length
      ? documentation.sheets
      : [createDefaultSheet(documentation.views, { sourceModelRevision: modelRevision, projectName })]
    setSheets(nextSheets)
    setActiveSheetId((current) => (nextSheets.some((sheet) => sheet.id === current) ? current : nextSheets[0]?.id ?? ''))
    setSelectedViewId((current) => (documentation.views.some((view) => view.id === current) ? current : documentation.views[0]?.id ?? ''))
  }, [documentation.sheets, documentation.views, modelRevision, projectName, signature])

  const activeSheet = sheets.find((sheet) => sheet.id === activeSheetId) ?? sheets[0]
  const selectedView = documentation.views.find((view) => view.id === selectedViewId) ?? documentation.views[0]
  const consistency = React.useMemo(
    () => validateSheetConsistency({ revision: modelRevision }, documentation.views, sheets),
    [documentation.views, modelRevision, sheets]
  )
  const renderedSheet = React.useMemo(
    () => (activeSheet ? renderSheet2D(activeSheet, documentation.views, documentation) : null),
    [activeSheet, documentation]
  )
  const viewports = renderedSheet?.primitives.filter((primitive) => primitive.kind === 'viewport') ?? []
  const titleBlock = renderedSheet?.primitives.find((primitive) => primitive.kind === 'title_block') ?? null

  const handleCreateSheet = React.useCallback(() => {
    const nextSheet = createDefaultSheet(documentation.views, {
      id: `sheet_${paperSize.toLowerCase()}_${orientation}_${sheets.length + 1}`,
      name: `Prancha ${sheets.length + 1}`,
      paperSize,
      orientation,
      sourceModelRevision: modelRevision,
      projectName,
      sheetNumber: `A-${String(sheets.length + 1).padStart(3, '0')}`,
    })
    setSheets((current) => [...current, nextSheet])
    setActiveSheetId(nextSheet.id)
    onStatus?.(t('aurion.sheet_created_template', undefined, { sheet: nextSheet.titleBlock.sheetNumber }))
  }, [documentation.views, modelRevision, onStatus, orientation, paperSize, projectName, sheets.length])

  const handleAddView = React.useCallback(() => {
    if (!activeSheet || !selectedView) return
    const nextSheet = addViewToSheet(activeSheet, selectedView, { scale })
    setSheets((current) => current.map((sheet) => (sheet.id === activeSheet.id ? nextSheet : sheet)))
    onStatus?.(t('aurion.sheet_view_added_template', undefined, { view: selectedView.name }))
  }, [activeSheet, onStatus, scale, selectedView])

  if (!documentation.views.length || !activeSheet || !renderedSheet) {
    return null
  }

  return (
    <section
      className="rounded-xl border border-slate-200 bg-white p-4"
      data-testid="sprint121-documentation-panel"
    >
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div>
          <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">{t('aurion.platform_documentation')}</h3>
          <p className="mt-1 text-sm text-slate-600">
            {t('aurion.sheet_desc')}
          </p>
        </div>
        <span
          className={`rounded-full border px-2 py-1 text-[11px] ${
            consistency.valid
              ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
              : 'border-amber-200 bg-amber-50 text-amber-700'
          }`}
          data-testid="sprint121-sheet-consistency-status"
        >
          {consistency.valid ? t('aurion.sheet_consistent') : t('aurion.sheet_issues_template', undefined, { count: consistency.errors.length })}
        </span>
      </div>

      <div className="mt-4 grid gap-3 xl:grid-cols-[1fr_1.2fr]">
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">{t('aurion.sidebar_views')}</div>
            <div className="mt-2 grid gap-1.5">
              {documentation.views.slice(0, 8).map((view) => (
                <button
                  key={view.id}
                  type="button"
                  className={`rounded-md border px-2 py-2 text-left text-xs transition ${
                    selectedViewId === view.id
                      ? 'border-slate-900 bg-white text-slate-900'
                      : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300'
                  }`}
                  onClick={() => setSelectedViewId(view.id)}
                >
                  <span className="font-semibold">{view.name}</span>
                  <span className="ml-2 text-slate-500">
                    {viewTypeLabel(view.type)} | {view.scale}
                  </span>
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">{t('aurion.sheet_sheets')}</div>
            <div className="mt-2 flex flex-wrap gap-2">
              {sheets.map((sheet) => (
                <button
                  key={sheet.id}
                  type="button"
                  className={`rounded-md border px-2 py-1.5 text-xs ${
                    activeSheet.id === sheet.id
                      ? 'border-slate-900 bg-slate-900 text-white'
                      : 'border-slate-200 bg-white text-slate-600'
                  }`}
                  onClick={() => setActiveSheetId(sheet.id)}
                >
                  {sheet.titleBlock.sheetNumber}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-2 sm:grid-cols-2">
            <label className="text-xs font-medium text-slate-600">
              {t('aurion.sheet_format')}
              <select
                className="mt-1 h-9 w-full rounded-md border border-slate-200 bg-white px-2 text-sm"
                value={paperSize}
                data-testid="sprint121-paper-size"
                onChange={(event) => setPaperSize(event.target.value as AurionPaperSize)}
              >
                {PAPER_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs font-medium text-slate-600">
              {t('aurion.scale')}
              <select
                className="mt-1 h-9 w-full rounded-md border border-slate-200 bg-white px-2 text-sm"
                value={scale}
                data-testid="sprint121-viewport-scale"
                onChange={(event) => setScale(event.target.value)}
              >
                {SCALE_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs font-medium text-slate-600">
              {t('aurion.sheet_orientation_plain')}
              <select
                className="mt-1 h-9 w-full rounded-md border border-slate-200 bg-white px-2 text-sm"
                value={orientation}
                onChange={(event) => setOrientation(event.target.value as AurionSheetOrientation)}
              >
                <option value="landscape">{t('aurion.sheet_landscape')}</option>
                <option value="portrait">{t('aurion.sheet_portrait')}</option>
              </select>
            </label>
            <label className="text-xs font-medium text-slate-600">
              {t('aurion.sheet_view')}
              <select
                className="mt-1 h-9 w-full rounded-md border border-slate-200 bg-white px-2 text-sm"
                value={selectedViewId}
                data-testid="sprint121-view-select"
                onChange={(event) => setSelectedViewId(event.target.value)}
              >
                {documentation.views.map((view) => (
                  <option key={view.id} value={view.id}>
                    {view.name}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button type="button" size="sm" variant="outline" onClick={handleCreateSheet} data-testid="sprint121-new-sheet">
              {t('aurion.sheet_new_sheet')}
            </Button>
            <Button type="button" size="sm" onClick={handleAddView} data-testid="sprint121-add-view">
              {t('aurion.sheet_add_view')}
            </Button>
          </div>
        </div>

        <div>
          <div
            className="relative mx-auto w-full max-w-[560px] border border-slate-300 bg-white shadow-sm"
            style={{ aspectRatio: `${renderedSheet.paper.widthMm} / ${renderedSheet.paper.heightMm}` }}
            data-testid="sprint121-sheet-preview"
          >
            <div className="absolute inset-[3%] border border-slate-300" />
            {viewports.map((viewport) => {
              const preview = renderedSheet.primitives.find((primitive) => primitive.id === `${viewport.id}_preview`)
              return (
                <div
                  key={viewport.id}
                  className="absolute overflow-hidden border border-slate-400 bg-slate-50"
                  style={primitiveStyle(viewport, renderedSheet.paper)}
                  data-testid="sprint121-sheet-viewport"
                >
                  <div className="flex h-full flex-col justify-between p-2 text-[10px] text-slate-600">
                    <div>
                      <div className="font-semibold text-slate-900">{viewport.text}</div>
                      <div>{viewport.viewType ? viewTypeLabel(viewport.viewType) : t('aurion.sheet_view')}</div>
                    </div>
                    {preview?.summary ? (
                      <div className="rounded border border-slate-200 bg-white/90 px-2 py-1">
                        {Object.entries(preview.summary)
                          .slice(0, 3)
                          .map(([key, value]) => `${key}: ${value}`)
                          .join(' | ')}
                      </div>
                    ) : null}
                  </div>
                </div>
              )
            })}
            {titleBlock ? (
              <div
                className="absolute border border-slate-500 bg-white p-2 text-[9px] leading-tight text-slate-700"
                style={primitiveStyle(titleBlock, renderedSheet.paper)}
              >
                <div className="font-semibold text-slate-900">{activeSheet.titleBlock.projectName}</div>
                <div>{activeSheet.titleBlock.sheetName}</div>
                <div>
                  {activeSheet.titleBlock.sheetNumber} | {activeSheet.titleBlock.scale} | {activeSheet.titleBlock.revision}
                </div>
                <div>{activeSheet.titleBlock.date}</div>
              </div>
            ) : null}
          </div>
          <div className="mt-2 text-xs text-slate-500">
            {t('aurion.sheet_footer_template', undefined, { paper: activeSheet.paperSize, orientation: activeSheet.orientation, viewports: activeSheet.viewports.length, revision: modelRevision })}
          </div>
        </div>
      </div>
    </section>
  )
}
