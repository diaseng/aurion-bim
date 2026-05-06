import { apiClient } from '@/api/client'
import type { APIResponse, IFCImportManifest, IFCImportResponse } from '@/types'

export interface MercurioImportEnvelope {
  ok: boolean
  ts: string
  import: IFCImportManifest
}

export interface MercurioManifestEnvelope {
  ok: boolean
  ts: string
  manifest: IFCImportManifest
}

export interface MercurioImportSummary {
  ok: boolean
  ts: string
  import_id: string
  filename: string
  source_format: string
  import_profile?: string
  source_path?: string | null
  editing_readiness?: Record<string, unknown>
  normalized_pipeline?: string[]
  editable_entities?: Array<Record<string, unknown>>
  drawing_base_entities?: Array<Record<string, unknown>>
  readonly_entities?: Array<Record<string, unknown>>
  catalog_candidates?: string[]
  next?: Record<string, unknown>
}

export interface MercurioConvertResponse {
  ok: boolean
  ts: string
  import_id: string
  src_path: string
  dst_path: string
  bytes_written: number
  manifest: IFCImportManifest
}

export interface MercurioConvertStatusResponse {
  ok: boolean
  ts: string
  converter_available: boolean
  count: number
  imports: Array<{
    import_id: string
    filename: string
    convert_status: string
    converted_at?: string | null
    glb_path?: string | null
    glb_filename?: string | null
  }>
}

export interface MercurioDisciplinePublishResult {
  success: boolean
  project_id: string
  revision_id: string
  discipline: string
  merged_elements: number
  errors: string[]
}

export interface MercurioDisciplineLoadResult {
  project_id: string
  revision_id: string
  discipline: string
  central_model: Record<string, unknown>
  discipline_elements: Array<Record<string, unknown>>
  last_delta?: Record<string, unknown> | null
}

export interface RevisionResponse {
  project_id: string
  revision_id: string
  description?: string | null
  created_by?: string | null
  created_at?: string
}

export interface IFCExportResult {
  success: boolean
  project_id: string
  revision_id: string
  ifc_path?: string | null
  elements_exported: number
  errors: string[]
}

export const mercurioAPI = {
  async health(): Promise<APIResponse<any>> {
    return apiClient.get('/mercurio/health')
  },

  async capabilities(): Promise<APIResponse<any>> {
    return apiClient.get('/mercurio/capabilities')
  },

  async importIFC(file: File): Promise<APIResponse<IFCImportResponse>> {
    const formData = new FormData()
    formData.append('file', file)
    return apiClient.post<IFCImportResponse>('/mercurio/import/ifc', formData)
  },

  async importFile(file: File): Promise<APIResponse<IFCImportResponse>> {
    const extension = String(file.name.split('.').pop() || '').toLowerCase()
    const endpoint =
      extension === 'ifc'
        ? '/mercurio/import/ifc'
        : extension === 'dwg'
        ? '/mercurio/import/dwg'
        : extension === 'dxf'
        ? '/mercurio/import/dxf'
        : extension === 'dwf'
        ? '/mercurio/import/dwf'
        : extension === 'skp'
        ? '/mercurio/import/skp'
        : extension === 'rvt'
        ? '/mercurio/import/rvt'
        : ''

    if (!endpoint) {
      return { error: `Formato nao suportado para importacao: .${extension || 'desconhecido'}` }
    }

    const formData = new FormData()
    formData.append('file', file)
    return apiClient.post<IFCImportResponse>(endpoint, formData)
  },

  async getImport(importId: string): Promise<APIResponse<MercurioImportEnvelope>> {
    return apiClient.get<MercurioImportEnvelope>(`/mercurio/imports/${importId}`)
  },

  async getManifest(importId: string): Promise<APIResponse<MercurioManifestEnvelope>> {
    return apiClient.get<MercurioManifestEnvelope>(`/mercurio/imports/${importId}/manifest`)
  },

  async getImportSummary(importId: string): Promise<APIResponse<MercurioImportSummary>> {
    return apiClient.get<MercurioImportSummary>(`/mercurio/imports/${importId}/summary`)
  },

  async convertToGLB(
    srcPath: string,
    dstPath: string,
    options: Record<string, unknown> = {}
  ): Promise<APIResponse<MercurioConvertResponse>> {
    return apiClient.post<MercurioConvertResponse>('/tools/mercurio/convert', {
      src_path: srcPath,
      dst_path: dstPath,
      fmt: 'glb',
      options,
    })
  },

  async getConverterStatus(): Promise<APIResponse<MercurioConvertStatusResponse>> {
    return apiClient.get<MercurioConvertStatusResponse>('/tools/mercurio/status')
  },

  async openImportedModel(importId: string, projectId?: string, levelId = 'L1'): Promise<APIResponse<any>> {
    return apiClient.post('/vesta/scene/from_mercurio_import', {
      import_id: importId,
      level_id: levelId,
      project_id: projectId || undefined,
    })
  },

  async openReferenceImport(importId: string, projectId?: string, levelId = 'L1'): Promise<APIResponse<any>> {
    return apiClient.post('/vesta/scene/from_reference_import', {
      import_id: importId,
      level_id: levelId,
      project_id: projectId || undefined,
    })
  },

  async createRevision(
    projectId: string,
    description = 'Mercurio product flow revision',
    createdBy = 'mercurio-module'
  ): Promise<APIResponse<RevisionResponse>> {
    return apiClient.post<RevisionResponse>(`/projects/${projectId}/revisions/create`, {
      description,
      created_by: createdBy,
    })
  },

  async publishProject(projectId: string): Promise<APIResponse<MercurioDisciplinePublishResult>> {
    return apiClient.post<MercurioDisciplinePublishResult>(`/mercurio/projects/${projectId}/publish`)
  },

  async loadProject(projectId: string): Promise<APIResponse<MercurioDisciplineLoadResult>> {
    return apiClient.post<MercurioDisciplineLoadResult>(`/mercurio/projects/${projectId}/load`)
  },

  async exportProjectIFC(projectId: string, disciplines = ['vesta', 'mercurio']): Promise<APIResponse<IFCExportResult>> {
    return apiClient.post<IFCExportResult>(`/projects/${projectId}/export-ifc`, {
      project_id: projectId,
      disciplines,
      include_geometry: true,
      schema_version: 'IFC4',
    })
  },
}

export const mercurioAPIMock = mercurioAPI
