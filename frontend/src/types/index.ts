// Core types
export interface Project {
  id: string
  name: string
  description?: string
  createdAt: string
  updatedAt: string
  tenantId: string
  revisionId?: string
  metadata?: Record<string, any>
}

export interface User {
  id: string
  name: string
  email: string
  avatar?: string
  tenantId: string
  role: 'admin' | 'user' | 'viewer'
}

export interface Tenant {
  id: string
  name: string
  domain: string
  logo?: string
}

// BIM Element types
export interface BIMElement {
  id: string
  type: string
  name: string
  discipline?: string
  assetUrl?: string
  geometry: {
    position: [number, number, number]
    rotation: [number, number, number]
    scale: [number, number, number]
  }
  properties: Record<string, any>
  material?: string
  layer?: string
}

export interface WallElement extends BIMElement {
  type: 'wall'
  properties: {
    thickness: number
    height: number
    length: number
    startPoint: [number, number, number]
    endPoint: [number, number, number]
  }
}

// Viewer types
export type ViewMode = '2d' | '3d'
export type EditMode = 'select' | 'wall' | 'floor' | 'slab' | 'ceiling' | 'stair' | 'move' | 'rotate' | 'scale'
export type WorkspaceViewKind = 'floor_plan' | '3d' | 'section' | 'elevation'
export type WorkspaceScaleLabel = '1:25' | '1:50' | '1:75' | '1:100' | '1:200' | 'custom'

export interface WorkspaceViewDescriptor {
  id: string
  name: string
  kind: WorkspaceViewKind
  levelId?: string | null
  source?: 'default' | 'vesta' | 'documentation' | 'module'
  sectionBox?: boolean
  scaleLabel?: string
}

export interface CatalogAuthoringSelection {
  moduleId: ModuleType
  itemId?: string | null
  itemLabel: string
  familyLabel: string
  typeLabel: string
  categoryLabel?: string | null
  sourceLabel?: string | null
  ifcClass?: string | null
  sinapiCode?: string | null
  lodLabel?: string | null
  materialLabel?: string | null
  heightM?: number | null
  thicknessM?: number | null
  catalogSnapshot?: Record<string, unknown> | null
  placementHint?: string | null
  readyToDraw: boolean
}

export interface CameraState {
  position: [number, number, number]
  target: [number, number, number]
  zoom: number
}

export interface SelectionState {
  selectedElements: string[]
  hoveredElement?: string
}

// API Response types
export interface APIResponse<T = any> {
  data?: T
  error?: string
  message?: string
}

export interface HealthResponse {
  status: 'ok' | 'error'
  engine: string
  version: string
  description: string
  ts: string
}

export interface CapabilitiesResponse {
  service: string
  version: string
  description: string
  ts: string
  routes: string[]
  [key: string]: any
}

// Vesta API types
export interface SceneSummary {
  totalElements: number
  elementTypes: Record<string, number>
  totalVolume: number
  totalArea: number
  boundingBox: {
    min: [number, number, number]
    max: [number, number, number]
  }
}

export interface QuantitiesResponse {
  elements: Array<{
    id: string
    type: string
    quantities: Record<string, number>
  }>
  totals: Record<string, number>
}

// Saturno API types
export interface BudgetItem {
  id: string
  name?: string
  description?: string
  quantity?: number
  qty?: number
  unit: string
  unitPrice?: number
  totalPrice?: number
  price?: number | null
  total?: number
  category?: string
  discipline?: string
  sinapi_code?: string
  source?: string
  composition_code?: string
  composition?: Array<Record<string, any>>
  quantity_method?: string
  abnt_norms_applicable?: string[]
  fallback_reason?: string | null
  regional_context?: Record<string, any>
}

export interface BudgetResponse {
  ok?: boolean
  ts?: string
  month?: string
  uf?: string
  items: BudgetItem[]
  totals?: {
    cost_subtotal: number
    missing_prices_count: number
    currency: string
  }
  breakdown?: {
    by_category?: Record<string, { total_cost: number; items: number }>
    by_discipline?: Record<string, { total_cost: number; items: number }>
  }
  regional_preview?: Record<string, any>
  cost_visual_status?: string
  totalCost?: number
  currency?: string
  generatedAt?: string
  notes?: string[]
  sinapi_available?: boolean
  artifact_path?: string
}

export interface RevisionSummary {
  revision_id: string
  project_id: string
  created_at: string
  created_by?: string | null
  description?: string | null
  parent_revision?: string | null
  discipline?: string | null
  timestamp?: string | null
  delta_payload?: Record<string, any>
  budget_snapshot?: Record<string, any> | null
  quantities?: Record<string, any>
  sinapi_refs?: string[]
  total_cost?: number | null
}

export interface FederationDisciplineState {
  discipline: string
  revision_id: string
  element_count: number
  last_delta?: Record<string, any> | null
  layer_name?: string | null
  shared_coordinates_ready?: boolean
  compliance_status?: string | null
}

export interface ModuleComplianceSummary {
  module_id: string
  compliance_status: string
  abnt_rules_applied: string[]
  iso_rules_applied: string[]
  impact_on_cost: string
  impact_on_documentation: string
  guidance?: string[]
  affected_elements?: string[]
  severity_profile?: string[]
}

export interface FederationLayer {
  discipline: string
  layer_name: string
  element_count: number
  visible_by_default: boolean
  color_token: string
  element_ids: string[]
  compliance_status?: string | null
}

export interface FederationClashSummary {
  revision_id: string
  run_available: boolean
  compared_pairs: string[]
  total_clashes: number
  open_clashes: number
  resolved_clashes: number
  warnings: string[]
  last_run_at?: string | null
}

export interface FederationLinkedModelSummary {
  project_id: string
  revision_id: string
  import_id: string
  filename: string
  model_name?: string | null
  discipline_hint?: string | null
  dominant_discipline?: string | null
  preserve_discipline_separation?: boolean
  coordinate_system?: string
  entity_counts?: Record<string, number>
  discipline_counts?: Record<string, number>
  imported_at?: string
  ifc_path?: string
  manifest_path?: string
}

export interface FederationSurface {
  project_id: string
  revision_id: string
  disciplines: string[]
  merged_elements: number
  central_model: {
    disciplines?: string[]
    elements?: Array<Record<string, any>>
    metadata?: Record<string, any>
  }
  discipline_states: FederationDisciplineState[]
  layers?: FederationLayer[]
  linked_models?: FederationLinkedModelSummary[]
  shared_coordinates?: Record<string, any>
  clash_detection?: FederationClashSummary
  compliance_by_module?: Record<string, ModuleComplianceSummary>
}

// Mercurio API types
export interface IFCEntityCount {
  IfcWall: number
  IfcSlab: number
  IfcDoor: number
  IfcWindow: number
  other: number
}

export interface IFCBoundingBox {
  x_min: number
  y_min: number
  z_min: number
  x_max: number
  y_max: number
  z_max: number
}

export interface IFCImportManifest {
  import_id: string
  filename: string
  bytes: number
  created_at: string
  entities_count: IFCEntityCount
  bbox?: IFCBoundingBox | null
  parser?: string
  notes?: string[]
  ifc_path?: string | null
  source_path?: string | null
  manifest_path?: string | null
  glb_path?: string | null
  glb_filename?: string | null
  glb_public_url?: string | null
  glb_metadata_path?: string | null
  convert_status?: string
  converted_at?: string | null
  conversion_profile?: string
  metadata_preserved?: Record<string, any>
  conversion_notes?: string[]
  source_format?: string
  import_profile?: string
  normalized_pipeline?: string[]
  editable_entities?: Array<Record<string, any>>
  drawing_base_entities?: Array<Record<string, any>>
  readonly_entities?: Array<Record<string, any>>
  catalog_candidates?: string[]
  inheritance_chain?: string[]
  editing_readiness?: Record<string, any>
}

export interface IFCImportResponse {
  ok: boolean
  import_id: string
  filename: string
  bytes: number
  ts: string
  manifest?: IFCImportManifest
  next?: Record<string, any>
  jobId?: string
  status?: 'queued' | 'processing' | 'completed' | 'failed'
  elementsImported?: number
  warnings?: string[]
}

// State types
export interface AppState {
  currentProject?: Project
  currentUser?: User
  currentTenant?: Tenant
  activeModule: ModuleType
  selectedElements: string[]
  viewMode: ViewMode
  editMode: EditMode
  camera: CameraState
  showGrid: boolean
  snapToGrid: boolean
  snapToVertices: boolean
  workspaceViews: WorkspaceViewDescriptor[]
  activeWorkspaceViewId: string
  activeWorkspaceViewKind: WorkspaceViewKind
  activeScaleLabel: string
  activeScaleRatio: number
  catalogAuthoringSelection?: CatalogAuthoringSelection | null
}

export interface CacheState {
  quantities?: QuantitiesResponse
  budget?: BudgetResponse
  sceneSummary?: SceneSummary
}

// Module types
export type ModuleType =
  | 'hub'
  | 'core'
  | 'kernel'
  | 'editor'
  | 'vesta'
  | 'electrical'
  | 'hydraulic'
  | 'structural'
  | 'interior'
  | 'vulcano'
  | 'netuno'
  | 'jupiter'
  | 'naiade'
  | 'lares'
  | 'stadium'
  | 'apolo'
  | 'topos'
  | 'urban'
  | 'flora'
  | 'saturno'
  | 'mercurio'
  | 'catalog'
  | 'plugins'
  | 'ai'
  | 'minerva'
  | 'marketplace'
  | 'onboarding'
  | 'poseidon'
  | 'hephaestus'
  | 'athena'
  | 'apollo'
  | 'chronos'
  | 'atlas'
  | 'hermes'
  | 'gaia'
  | 'admin'

export interface ModuleConfig {
  id: ModuleType
  name: string
  description: string
  icon: string
  color: string
  endpoints: Record<string, string>
}
