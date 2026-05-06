export type WorkspaceActionIntent = 'idle' | 'draw' | 'edit' | 'measure' | 'inspect'

const DRAW_ACTION_MARKERS = [
  'parede',
  'wall',
  'porta',
  'door',
  'janela',
  'window',
  'room',
  'grid',
  'nivel',
  'level',
  'pilar',
  'column',
  'viga',
  'beam',
  'sapata',
  'foundation',
  'fundacao',
  'fundação',
  'tubo',
  'pipe',
  'conduit',
  'eletroduto',
  'cabo',
  'cable',
  'tomada',
  'outlet',
  'luminaria',
  'luminária',
  'painel',
  'panel',
  'spda',
  'reservatorio',
  'reservatório',
  'bomba',
  'pump',
  'movel',
  'móvel',
  'layout',
  'armario',
  'armário',
  'marcenaria',
  'terreno',
  'terrain',
  'patamar',
  'talude',
  'plantio',
  'arvore',
  'árvore',
  'arbusto',
  'forracao',
  'forração',
  'caminho',
  'pergolado',
  'piscina',
  'pool',
  'spa',
  'lago',
  'quadra',
  'court',
  'campo',
  'trave',
  'goal',
  'poste',
  'refletor',
  'sistema',
  'array',
  'string',
  'inversor',
  'roof',
]

const EDIT_ACTION_MARKERS = [
  'move',
  'mover',
  'rotate',
  'rotacionar',
  'rot',
  'scale',
  'align',
  'alinhar',
  'trim',
  'duplicate',
  'duplicar',
  'copiar',
]

const MEASURE_ACTION_MARKERS = ['cota', 'measure', 'ruler']

const INSPECT_ACTION_MARKERS = [
  'inspect',
  'inspec',
  'review',
  'preview',
  'overlay',
  'summary',
  'resumo',
  'budget',
  'estimate',
  'report',
  'import',
  'mapping',
  'sinapi',
  'federation',
  'ifc',
  'glb',
  'publish',
  'closeout',
  'package',
]

export function normalizeWorkspaceActionLabel(value?: string | null): string {
  return String(value || '').trim().toLowerCase()
}

function includesAnyMarker(value: string, markers: string[]): boolean {
  return markers.some((marker) => value.includes(marker))
}

export function isWorkspaceDrawingAction(value?: string | null): boolean {
  const normalized = normalizeWorkspaceActionLabel(value)
  return normalized.length > 0 && includesAnyMarker(normalized, DRAW_ACTION_MARKERS)
}

export function isWorkspaceEditingAction(value?: string | null): boolean {
  const normalized = normalizeWorkspaceActionLabel(value)
  return normalized.length > 0 && includesAnyMarker(normalized, EDIT_ACTION_MARKERS)
}

export function isWorkspaceMeasureAction(value?: string | null): boolean {
  const normalized = normalizeWorkspaceActionLabel(value)
  return normalized.length > 0 && includesAnyMarker(normalized, MEASURE_ACTION_MARKERS)
}

export function isWorkspaceInspectAction(value?: string | null): boolean {
  const normalized = normalizeWorkspaceActionLabel(value)
  return normalized.length > 0 && includesAnyMarker(normalized, INSPECT_ACTION_MARKERS)
}

export function resolveWorkspaceActionIntent(value?: string | null): WorkspaceActionIntent {
  const normalized = normalizeWorkspaceActionLabel(value)
  if (!normalized || normalized === 'select' || normalized === 'selecionar') {
    return 'idle'
  }
  if (isWorkspaceMeasureAction(normalized)) {
    return 'measure'
  }
  if (isWorkspaceEditingAction(normalized)) {
    return 'edit'
  }
  if (isWorkspaceInspectAction(normalized)) {
    return 'inspect'
  }
  if (isWorkspaceDrawingAction(normalized)) {
    return 'draw'
  }
  return 'idle'
}
