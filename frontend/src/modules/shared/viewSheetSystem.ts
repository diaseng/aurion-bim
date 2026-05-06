export type AurionViewType = 'plan' | 'section' | 'elevation' | '3d' | 'schedule' | 'quantity'
export type AurionDetailLevel = 'coarse' | 'medium' | 'fine'
export type AurionPaperSize = 'A4' | 'A3' | 'A2' | 'A1'
export type AurionSheetOrientation = 'portrait' | 'landscape'

type SourceModel = Record<string, any>
type DocumentationSource = {
  floor_plans?: Array<Record<string, any>>
  sections?: Array<Record<string, any>>
  elevations?: Array<Record<string, any>>
  quantities?: Record<string, any>
}

export interface AurionCropRegion {
  minX: number
  minY: number
  maxX: number
  maxY: number
}

export interface AurionVisibilitySettings {
  walls: boolean
  openings: boolean
  furniture: boolean
  terrain: boolean
  annotations: boolean
  dimensions: boolean
  grids: boolean
  levels: boolean
}

export interface AurionDocumentationView {
  id: string
  name: string
  type: AurionViewType
  levelId: string | null
  scale: string
  cropRegion: AurionCropRegion | null
  visibility: AurionVisibilitySettings
  detailLevel: AurionDetailLevel
  style: string
  sourceModelRevision: number
  derivedFrom: {
    engine: 'vesta_documentation_engine'
    documentType: string
    documentId: string | null
  }
}

export interface AurionTitleBlock {
  projectName: string
  sheetName: string
  sheetNumber: string
  scale: string
  date: string
  revision: string
  author: string
  module: string
  notes: string
}

export interface AurionSheetViewport {
  id: string
  viewId: string
  x: number
  y: number
  width: number
  height: number
  scale: string
  title: string
  showTitle: boolean
  crop: AurionCropRegion | null
  locked: boolean
}

export interface AurionSheet {
  id: string
  name: string
  paperSize: AurionPaperSize
  orientation: AurionSheetOrientation
  titleBlock: AurionTitleBlock
  viewports: AurionSheetViewport[]
  notes: string[]
  revision: string
  createdAt: string
  updatedAt: string
}

export interface AurionPaperDefinition {
  size: AurionPaperSize
  orientation: AurionSheetOrientation
  widthMm: number
  heightMm: number
}

export interface AurionSheetConsistencyResult {
  valid: boolean
  errors: string[]
  warnings: string[]
  checked: {
    views: number
    sheets: number
    viewports: number
  }
}

export interface AurionSheetRenderPrimitive {
  id: string
  kind: 'paper' | 'margin' | 'title_block' | 'viewport' | 'view_preview' | 'label'
  x: number
  y: number
  width: number
  height: number
  text?: string
  viewId?: string
  viewType?: AurionViewType
  previewMode?: 'linework' | 'table' | 'image'
  summary?: Record<string, number | string>
}

export interface AurionRenderedSheet {
  sheetId: string
  paper: AurionPaperDefinition
  primitives: AurionSheetRenderPrimitive[]
  warnings: string[]
}

export const AURION_PAPER_SIZES: Record<AurionPaperSize, { widthMm: number; heightMm: number }> = {
  A4: { widthMm: 210, heightMm: 297 },
  A3: { widthMm: 297, heightMm: 420 },
  A2: { widthMm: 420, heightMm: 594 },
  A1: { widthMm: 594, heightMm: 841 },
}

export const AURION_DEFAULT_VISIBILITY: AurionVisibilitySettings = {
  walls: true,
  openings: true,
  furniture: true,
  terrain: true,
  annotations: true,
  dimensions: true,
  grids: true,
  levels: true,
}

export const AURION_DEFAULT_TITLE_BLOCK: AurionTitleBlock = {
  projectName: 'Aurion BIM',
  sheetName: 'Prancha principal',
  sheetNumber: 'A-001',
  scale: '1:50',
  date: '',
  revision: 'R0',
  author: 'Aurion',
  module: 'Vesta',
  notes: 'Views derivadas do modelo central; a prancha armazena apenas referencias.',
}

const GEOMETRY_KEYS = new Set([
  'walls',
  'doors',
  'windows',
  'openings',
  'furniture',
  'terrain',
  'geometry',
  'elements',
  'bimModel',
  'ifcModel',
  'floor_plans',
  'sections',
  'elevations',
])

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function round(value: number, digits = 3): number {
  const factor = 10 ** digits
  return Math.round(value * factor) / factor
}

function isoDate(value: string | Date = new Date()): string {
  if (typeof value === 'string') return value.slice(0, 10)
  return value.toISOString().slice(0, 10)
}

function isoDateTime(value: string | Date = new Date()): string {
  if (typeof value === 'string') return value
  return value.toISOString()
}

function sourceRevisionOf(model: SourceModel, fallback = 0): number {
  return Math.max(
    0,
    Math.trunc(
      safeNumber(
        model?.revision ??
          model?.sourceModelRevision ??
          model?.bimModel?.revision ??
          model?.ifcModel?.revision,
        fallback
      )
    )
  )
}

function scaleRatio(scale: string): number {
  const match = String(scale || '').match(/1\s*:\s*(\d+)/)
  return match ? Math.max(1, Number(match[1])) : 0
}

function isValidScale(scale: string): boolean {
  return scaleRatio(scale) > 0
}

function wallItems(model: SourceModel): Array<Record<string, any>> {
  if (Array.isArray(model?.walls)) return model.walls
  if (Array.isArray(model?.bimModel?.walls)) return model.bimModel.walls.map((item: any) => item.geometry ?? item)
  return []
}

function levelItems(model: SourceModel): Array<Record<string, any>> {
  if (Array.isArray(model?.levels)) return model.levels
  if (Array.isArray(model?.bimModel?.levels)) return model.bimModel.levels
  return []
}

function levelExists(model: SourceModel, levelId: string | null): boolean {
  if (!levelId) return true
  const levels = levelItems(model)
  if (!levels.length) return true
  return levels.some((level) => String(level?.id ?? level?.level_id ?? '') === levelId)
}

function cropRegionForModel(model: SourceModel): AurionCropRegion | null {
  const walls = wallItems(model)
  const points = walls.flatMap((wall) => [
    [safeNumber(wall.x1), safeNumber(wall.y1)],
    [safeNumber(wall.x2), safeNumber(wall.y2)],
  ])
  if (!points.length) return null
  const xs = points.map((point) => point[0])
  const ys = points.map((point) => point[1])
  const padding = 0.5
  return {
    minX: round(Math.min(...xs) - padding),
    minY: round(Math.min(...ys) - padding),
    maxX: round(Math.max(...xs) + padding),
    maxY: round(Math.max(...ys) + padding),
  }
}

function visibility(overrides: Partial<AurionVisibilitySettings> = {}): AurionVisibilitySettings {
  return { ...AURION_DEFAULT_VISIBILITY, ...overrides }
}

function sectionViewId(section: Record<string, any>, index: number): string {
  const label = String(section?.section_line?.label || section?.name || index + 1).replace(/[^a-z0-9]/gi, '')
  return `view_section_${label || index + 1}`
}

function elevationViewId(elevation: Record<string, any>, index: number): string {
  const direction = String(elevation?.direction || index + 1).toLowerCase()
  return `view_elevation_${direction}`
}

function documentName(item: Record<string, any>, fallback: string): string {
  return String(item?.name || item?.label || fallback)
}

function makeView(
  input: Omit<AurionDocumentationView, 'visibility' | 'detailLevel' | 'style'> & {
    visibility?: Partial<AurionVisibilitySettings>
    detailLevel?: AurionDetailLevel
    style?: string
  }
): AurionDocumentationView {
  return {
    ...input,
    visibility: visibility(input.visibility),
    detailLevel: input.detailLevel ?? 'medium',
    style: input.style ?? 'technical-linework',
  }
}

export function paperDefinition(
  paperSize: AurionPaperSize,
  orientation: AurionSheetOrientation
): AurionPaperDefinition {
  const base = AURION_PAPER_SIZES[paperSize]
  const widthMm = orientation === 'landscape' ? Math.max(base.widthMm, base.heightMm) : Math.min(base.widthMm, base.heightMm)
  const heightMm = orientation === 'landscape' ? Math.min(base.widthMm, base.heightMm) : Math.max(base.widthMm, base.heightMm)
  return { size: paperSize, orientation, widthMm, heightMm }
}

export function createProfessionalViews(
  model: SourceModel,
  documentation: DocumentationSource,
  options: {
    sourceModelRevision?: number
    defaultScale?: string
    detailLevel?: AurionDetailLevel
  } = {}
): AurionDocumentationView[] {
  const sourceModelRevision = sourceRevisionOf(model, options.sourceModelRevision ?? 0)
  const defaultScale = options.defaultScale ?? '1:50'
  const cropRegion = cropRegionForModel(model)
  const levelId =
    String(documentation.floor_plans?.[0]?.level_id || levelItems(model)[0]?.id || levelItems(model)[0]?.level_id || 'level_0') ||
    'level_0'
  const plan = documentation.floor_plans?.[0] ?? {}
  const views: AurionDocumentationView[] = [
    makeView({
      id: `view_plan_${levelId}`,
      name: documentName(plan, `Planta baixa ${levelId}`),
      type: 'plan',
      levelId,
      scale: String(plan.scale || defaultScale),
      cropRegion,
      sourceModelRevision,
      detailLevel: options.detailLevel,
      derivedFrom: {
        engine: 'vesta_documentation_engine',
        documentType: 'floor_plan',
        documentId: String(plan.id || `doc_plan_${levelId}`),
      },
    }),
    ...((documentation.sections ?? []) as Array<Record<string, any>>).map((section, index) =>
      makeView({
        id: sectionViewId(section, index),
        name: documentName(section, `Corte ${index + 1}`),
        type: 'section',
        levelId: String(section.level_id || levelId),
        scale: String(section.scale || defaultScale),
        cropRegion,
        sourceModelRevision,
        detailLevel: options.detailLevel,
        derivedFrom: {
          engine: 'vesta_documentation_engine',
          documentType: 'section',
          documentId: String(section.id || sectionViewId(section, index).replace('view_', 'doc_')),
        },
      })
    ),
    ...((documentation.elevations ?? []) as Array<Record<string, any>>).map((elevation, index) =>
      makeView({
        id: elevationViewId(elevation, index),
        name: documentName(elevation, `Fachada ${index + 1}`),
        type: 'elevation',
        levelId: String(elevation.level_id || levelId),
        scale: String(elevation.scale || defaultScale),
        cropRegion,
        sourceModelRevision,
        detailLevel: options.detailLevel,
        derivedFrom: {
          engine: 'vesta_documentation_engine',
          documentType: 'elevation',
          documentId: String(elevation.id || elevationViewId(elevation, index).replace('view_', 'doc_')),
        },
      })
    ),
    makeView({
      id: 'view_3d_iso',
      name: 'Vista 3D',
      type: '3d',
      levelId: null,
      scale: '1:100',
      cropRegion,
      visibility: { dimensions: false, annotations: false },
      sourceModelRevision,
      detailLevel: 'medium',
      style: 'derived-preview-image',
      derivedFrom: {
        engine: 'vesta_documentation_engine',
        documentType: '3d_preview',
        documentId: null,
      },
    }),
    makeView({
      id: 'view_schedule_openings',
      name: 'Tabela de aberturas',
      type: 'schedule',
      levelId: levelId || null,
      scale: '1:1',
      cropRegion: null,
      visibility: {
        walls: false,
        openings: true,
        furniture: false,
        terrain: false,
        annotations: true,
        dimensions: false,
        grids: false,
        levels: false,
      },
      sourceModelRevision,
      detailLevel: 'fine',
      style: 'tabular-schedule',
      derivedFrom: {
        engine: 'vesta_documentation_engine',
        documentType: 'schedule',
        documentId: 'schedule_openings',
      },
    }),
    makeView({
      id: 'view_quantity_summary',
      name: 'Resumo de quantitativos',
      type: 'quantity',
      levelId: levelId || null,
      scale: '1:1',
      cropRegion: null,
      visibility: {
        walls: false,
        openings: false,
        furniture: false,
        terrain: false,
        annotations: true,
        dimensions: false,
        grids: false,
        levels: false,
      },
      sourceModelRevision,
      detailLevel: 'fine',
      style: 'quantity-summary',
      derivedFrom: {
        engine: 'vesta_documentation_engine',
        documentType: 'quantity',
        documentId: 'quantity_summary',
      },
    }),
  ]
  const seen = new Set<string>()
  return views.filter((view) => {
    if (seen.has(view.id)) return false
    seen.add(view.id)
    return true
  })
}

export function createDefaultSheet(
  views: AurionDocumentationView[],
  options: {
    id?: string
    name?: string
    paperSize?: AurionPaperSize
    orientation?: AurionSheetOrientation
    sourceModelRevision?: number
    projectName?: string
    sheetNumber?: string
    generatedAt?: string | Date
  } = {}
): AurionSheet {
  const paperSize = options.paperSize ?? 'A3'
  const orientation = options.orientation ?? 'landscape'
  const paper = paperDefinition(paperSize, orientation)
  const generatedAt = options.generatedAt ?? new Date()
  const margin = paperSize === 'A4' ? 8 : 10
  const titleBlockHeight = paperSize === 'A4' ? 34 : 40
  const primaryView = views.find((view) => view.type === 'plan') ?? views[0]
  const revision = `R${sourceRevisionOf({ revision: options.sourceModelRevision ?? primaryView?.sourceModelRevision ?? 0 })}`
  const sheetNumber = options.sheetNumber ?? (paperSize === 'A4' ? 'A-001' : 'A-101')
  const titleBlock: AurionTitleBlock = {
    ...AURION_DEFAULT_TITLE_BLOCK,
    projectName: options.projectName ?? AURION_DEFAULT_TITLE_BLOCK.projectName,
    sheetName: options.name ?? (paperSize === 'A4' ? 'Prancha A4' : 'Prancha A3'),
    sheetNumber,
    scale: primaryView?.scale ?? AURION_DEFAULT_TITLE_BLOCK.scale,
    date: isoDate(generatedAt),
    revision,
  }

  const viewport: AurionSheetViewport | null = primaryView
    ? {
        id: `vp_${paperSize.toLowerCase()}_${primaryView.id}`,
        viewId: primaryView.id,
        x: margin,
        y: margin,
        width: round(paper.widthMm - margin * 2),
        height: round(paper.heightMm - margin * 2 - titleBlockHeight - 8),
        scale: primaryView.scale,
        title: primaryView.name,
        showTitle: true,
        crop: primaryView.cropRegion,
        locked: false,
      }
    : null

  return {
    id:
      options.id ??
      `sheet_${paperSize.toLowerCase()}_${orientation}_${String(sheetNumber).toLowerCase().replace(/[^a-z0-9]+/g, '_')}`,
    name: titleBlock.sheetName,
    paperSize,
    orientation,
    titleBlock,
    viewports: viewport ? [viewport] : [],
    notes: ['Sheet viewports reference documentation views by id only.'],
    revision,
    createdAt: isoDateTime(generatedAt),
    updatedAt: isoDateTime(generatedAt),
  }
}

export function addViewToSheet(
  sheet: AurionSheet,
  view: AurionDocumentationView,
  options: {
    scale?: string
    title?: string
    generatedAt?: string | Date
  } = {}
): AurionSheet {
  const paper = paperDefinition(sheet.paperSize, sheet.orientation)
  const index = sheet.viewports.length
  const margin = sheet.paperSize === 'A4' ? 8 : 10
  const width = round(Math.max(42, (paper.widthMm - margin * 2 - 6) / 2))
  const height = round(Math.max(32, Math.min(80, paper.heightMm * 0.28)))
  const x = margin + (index % 2) * (width + 6)
  const y = margin + Math.floor(index / 2) * (height + 14)
  const nextViewport: AurionSheetViewport = {
    id: `vp_${sheet.id}_${view.id}_${index + 1}`,
    viewId: view.id,
    x: round(x),
    y: round(y),
    width,
    height,
    scale: options.scale ?? view.scale,
    title: options.title ?? view.name,
    showTitle: true,
    crop: view.cropRegion,
    locked: false,
  }
  return {
    ...sheet,
    viewports: [...sheet.viewports, nextViewport],
    updatedAt: isoDateTime(options.generatedAt ?? new Date()),
  }
}

function findGeometryKeys(value: unknown, path = 'sheet'): string[] {
  if (!value || typeof value !== 'object') return []
  if (Array.isArray(value)) {
    return value.flatMap((item, index) => findGeometryKeys(item, `${path}[${index}]`))
  }
  return Object.entries(value as Record<string, unknown>).flatMap(([key, child]) => {
    const nextPath = `${path}.${key}`
    const visibilitySetting = path.endsWith('.visibility') || path.includes('.visibility.')
    if (GEOMETRY_KEYS.has(key) && !visibilitySetting) return [nextPath]
    return findGeometryKeys(child, nextPath)
  })
}

function viewCanRegenerate(model: SourceModel, view: AurionDocumentationView): boolean {
  if (!['plan', 'section', 'elevation', '3d', 'schedule', 'quantity'].includes(view.type)) return false
  if (!levelExists(model, view.levelId)) return false
  if (view.type === 'plan' || view.type === 'section' || view.type === 'elevation') {
    return Boolean(view.derivedFrom?.engine === 'vesta_documentation_engine')
  }
  return true
}

export function validateSheetConsistency(
  model: SourceModel,
  views: AurionDocumentationView[],
  sheets: AurionSheet[]
): AurionSheetConsistencyResult {
  const errors: string[] = []
  const warnings: string[] = []
  const sourceModelRevision = sourceRevisionOf(model)
  const viewsById = new Map(views.map((view) => [view.id, view]))
  const validPaperSizes = new Set(Object.keys(AURION_PAPER_SIZES))
  const validOrientations = new Set(['portrait', 'landscape'])
  let viewportCount = 0

  views.forEach((view) => {
    if (!view.id) errors.push('view without id')
    if (!isValidScale(view.scale)) errors.push(`view ${view.id} has invalid scale ${view.scale}`)
    if (view.sourceModelRevision !== sourceModelRevision) {
      errors.push(`view ${view.id} sourceModelRevision ${view.sourceModelRevision} != model ${sourceModelRevision}`)
    }
    if (!viewCanRegenerate(model, view)) errors.push(`view ${view.id} cannot be regenerated from the central model`)
    const geometryKeys = findGeometryKeys(view, `view:${view.id}`)
    if (geometryKeys.length) errors.push(`view ${view.id} stores duplicated geometry at ${geometryKeys.join(', ')}`)
  })

  sheets.forEach((sheet) => {
    if (!validPaperSizes.has(sheet.paperSize)) errors.push(`sheet ${sheet.id} has invalid paperSize ${sheet.paperSize}`)
    if (!validOrientations.has(sheet.orientation)) errors.push(`sheet ${sheet.id} has invalid orientation ${sheet.orientation}`)
    if (!sheet.viewports.length) warnings.push(`sheet ${sheet.id} has no viewports`)
    const geometryKeys = findGeometryKeys(sheet, `sheet:${sheet.id}`)
    if (geometryKeys.length) errors.push(`sheet ${sheet.id} stores duplicated geometry at ${geometryKeys.join(', ')}`)
    sheet.viewports.forEach((viewport) => {
      viewportCount += 1
      const view = viewsById.get(viewport.viewId)
      if (!view) {
        errors.push(`viewport ${viewport.id} references missing viewId ${viewport.viewId}`)
        return
      }
      if (!isValidScale(viewport.scale)) errors.push(`viewport ${viewport.id} has invalid scale ${viewport.scale}`)
    })
  })

  const result: AurionSheetConsistencyResult = {
    valid: errors.length === 0,
    errors,
    warnings,
    checked: {
      views: views.length,
      sheets: sheets.length,
      viewports: viewportCount,
    },
  }
  if (!result.valid) {
    console.error('SHEET INCONSISTENCY', result)
  }
  return result
}

function previewSummaryFor(view: AurionDocumentationView, documentation: DocumentationSource): Record<string, number | string> {
  if (view.type === 'plan') {
    const plan = documentation.floor_plans?.find((item) => String(item.id || '') === view.derivedFrom.documentId) ?? documentation.floor_plans?.[0]
    return {
      walls: Array.isArray(plan?.walls) ? plan.walls.length : 0,
      openings: (Array.isArray(plan?.doors) ? plan.doors.length : 0) + (Array.isArray(plan?.windows) ? plan.windows.length : 0),
      dimensions: Array.isArray(plan?.dimensions) ? plan.dimensions.length : 0,
    }
  }
  if (view.type === 'section') {
    const section = documentation.sections?.find((item) => String(item.id || '') === view.derivedFrom.documentId)
    return {
      cutWalls: Array.isArray(section?.cut_walls) ? section.cut_walls.length : 0,
      openings: Array.isArray(section?.openings) ? section.openings.length : 0,
      levels: Array.isArray(section?.levels) ? section.levels.length : 0,
    }
  }
  if (view.type === 'elevation') {
    const elevation = documentation.elevations?.find((item) => String(item.id || '') === view.derivedFrom.documentId)
    return {
      walls: Array.isArray(elevation?.walls) ? elevation.walls.length : 0,
      openings: Array.isArray(elevation?.openings) ? elevation.openings.length : 0,
      direction: String(elevation?.direction || ''),
    }
  }
  if (view.type === 'schedule' || view.type === 'quantity') {
    return {
      builtAreaM2: safeNumber(documentation.quantities?.built_area_m2),
      perimeterM: safeNumber(documentation.quantities?.perimeter_m),
      openings: safeNumber(documentation.quantities?.door_count) + safeNumber(documentation.quantities?.window_count),
    }
  }
  return {
    preview: 'derived image',
  }
}

function previewModeFor(view: AurionDocumentationView): 'linework' | 'table' | 'image' {
  if (view.type === 'schedule' || view.type === 'quantity') return 'table'
  if (view.type === '3d') return 'image'
  return 'linework'
}

export function renderSheet2D(
  sheet: AurionSheet,
  views: AurionDocumentationView[],
  documentation: DocumentationSource
): AurionRenderedSheet {
  const paper = paperDefinition(sheet.paperSize, sheet.orientation)
  const viewsById = new Map(views.map((view) => [view.id, view]))
  const warnings: string[] = []
  const primitives: AurionSheetRenderPrimitive[] = [
    {
      id: `${sheet.id}_paper`,
      kind: 'paper',
      x: 0,
      y: 0,
      width: paper.widthMm,
      height: paper.heightMm,
    },
    {
      id: `${sheet.id}_margin`,
      kind: 'margin',
      x: sheet.paperSize === 'A4' ? 8 : 10,
      y: sheet.paperSize === 'A4' ? 8 : 10,
      width: paper.widthMm - (sheet.paperSize === 'A4' ? 16 : 20),
      height: paper.heightMm - (sheet.paperSize === 'A4' ? 16 : 20),
    },
  ]

  sheet.viewports.forEach((viewport) => {
    const view = viewsById.get(viewport.viewId)
    primitives.push({
      id: viewport.id,
      kind: 'viewport',
      x: viewport.x,
      y: viewport.y,
      width: viewport.width,
      height: viewport.height,
      text: viewport.showTitle ? viewport.title : undefined,
      viewId: viewport.viewId,
      viewType: view?.type,
    })
    if (!view) {
      warnings.push(`Viewport ${viewport.id} references missing view ${viewport.viewId}`)
      return
    }
    primitives.push({
      id: `${viewport.id}_preview`,
      kind: 'view_preview',
      x: viewport.x + 2,
      y: viewport.y + 2,
      width: Math.max(0, viewport.width - 4),
      height: Math.max(0, viewport.height - 8),
      text: view.type === '3d' ? '3D preview image' : view.name,
      viewId: view.id,
      viewType: view.type,
      previewMode: previewModeFor(view),
      summary: previewSummaryFor(view, documentation),
    })
    if (viewport.showTitle) {
      primitives.push({
        id: `${viewport.id}_title`,
        kind: 'label',
        x: viewport.x,
        y: viewport.y + viewport.height + 1,
        width: viewport.width,
        height: 5,
        text: `${viewport.title} | ${viewport.scale}`,
        viewId: viewport.viewId,
        viewType: view.type,
      })
    }
  })

  const titleBlockWidth = sheet.paperSize === 'A4' ? 98 : 132
  const titleBlockHeight = sheet.paperSize === 'A4' ? 34 : 40
  primitives.push({
    id: `${sheet.id}_title_block`,
    kind: 'title_block',
    x: paper.widthMm - titleBlockWidth - (sheet.paperSize === 'A4' ? 8 : 10),
    y: paper.heightMm - titleBlockHeight - (sheet.paperSize === 'A4' ? 8 : 10),
    width: titleBlockWidth,
    height: titleBlockHeight,
    text: `${sheet.titleBlock.projectName} | ${sheet.titleBlock.sheetNumber} | ${sheet.titleBlock.scale}`,
  })

  return {
    sheetId: sheet.id,
    paper,
    primitives,
    warnings,
  }
}
