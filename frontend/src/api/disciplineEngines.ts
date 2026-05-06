import { apiClient } from './client'
import type { APIResponse } from '@/types'

export interface RevisionDisciplineSnapshot {
  project_id: string
  revision_id: string
  discipline: string
  summary?: Record<string, unknown>
  materials?: Record<string, unknown>
}

export interface RevisionElementUpdatePayload {
  element_id: string
  discipline?: string
  position?: number[]
  dimensions?: number[]
  start?: number[]
  end?: number[]
  parameters?: Record<string, unknown>
}

export interface RevisionElementUpdateResponse {
  project_id: string
  revision_id: string
  discipline: string
  element: Record<string, unknown>
  snapshot: RevisionDisciplineSnapshot & Record<string, unknown>
}

export interface EngineAnalysisHighlight {
  element_id: string
  status: string
  badge: string
  message: string
  discipline?: string
  severity?: string
}

export interface EngineAnalysisIssueGroup {
  group: string
  label: string
  discipline: string
  severity: string
  status: string
  count: number
  issue_ids: string[]
  element_ids: string[]
  messages: string[]
  knowledge_refs?: string[]
  next_actions?: string[]
}

export interface EngineAnalysisResponse {
  project_id: string
  revision_id: string
  discipline: string
  metrics: Record<string, number | string>
  warnings: string[]
  highlighted_elements: EngineAnalysisHighlight[]
  issue_groups?: EngineAnalysisIssueGroup[]
  severity_counts?: Record<string, number>
  updated_at?: string
  circuit_loads?: Array<Record<string, unknown>>
  networks?: Array<Record<string, unknown>>
}

export const disciplineEnginesAPI = {
  getElectricalSnapshot(projectId: string, revisionId: string): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/electrical/circuits`)
  },

  upsertElectricalCircuit(projectId: string, revisionId: string, payload: Record<string, unknown>): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.post(`/projects/${projectId}/revisions/${revisionId}/electrical/circuits`, payload)
  },

  upsertElectricalPoint(projectId: string, revisionId: string, payload: Record<string, unknown>): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.post(`/projects/${projectId}/revisions/${revisionId}/electrical/points`, payload)
  },

  upsertElectricalConduit(projectId: string, revisionId: string, payload: Record<string, unknown>): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.post(`/projects/${projectId}/revisions/${revisionId}/electrical/condutos`, payload)
  },

  runElectricalDimensioning(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.post(`/projects/${projectId}/revisions/${revisionId}/electrical/dimensioning`, payload)
  },

  getElectricalMaterials(projectId: string, revisionId: string): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/electrical/materials`)
  },

  getHydraulicSnapshot(projectId: string, revisionId: string): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/hydraulic/network`)
  },

  upsertHydraulicNetwork(projectId: string, revisionId: string, payload: Record<string, unknown>): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.post(`/projects/${projectId}/revisions/${revisionId}/hydraulic/network`, payload)
  },

  getStructuralSnapshot(projectId: string, revisionId: string): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/structural/analysis`)
  },

  upsertStructuralAnalysis(projectId: string, revisionId: string, payload: Record<string, unknown>): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.post(`/projects/${projectId}/revisions/${revisionId}/structural/analysis`, payload)
  },

  getInteriorSnapshot(projectId: string, revisionId: string): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/interior/layout`)
  },

  upsertInteriorLayout(projectId: string, revisionId: string, payload: Record<string, unknown>): Promise<APIResponse<RevisionDisciplineSnapshot>> {
    return apiClient.post(`/projects/${projectId}/revisions/${revisionId}/interior/layout`, payload)
  },

  updateRevisionElement(
    projectId: string,
    revisionId: string,
    payload: RevisionElementUpdatePayload
  ): Promise<APIResponse<RevisionElementUpdateResponse>> {
    return apiClient.post(`/projects/${projectId}/revisions/${revisionId}/elements/update`, payload)
  },

  getElectricalAnalysis(projectId: string, revisionId: string): Promise<APIResponse<EngineAnalysisResponse>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/analysis/electrical`)
  },

  getHydraulicAnalysis(projectId: string, revisionId: string): Promise<APIResponse<EngineAnalysisResponse>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/analysis/hydraulic`)
  },

  getStructuralAnalysis(projectId: string, revisionId: string): Promise<APIResponse<EngineAnalysisResponse>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/analysis/structural`)
  },

  getInteriorAnalysis(projectId: string, revisionId: string): Promise<APIResponse<EngineAnalysisResponse>> {
    return apiClient.get(`/projects/${projectId}/revisions/${revisionId}/analysis/interior`)
  },

  createStructuralProjectFromReference(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/structural/project/from_reference', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  runStructuralPrecheck(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/structural/precheck/run', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  getStructuralProjectSummary(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/structural/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}`)
  },

  createElectricalProject(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/electrical/project/create', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  dimensionElectricalProject(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/electrical/circuits/dimension', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  getElectricalProjectSummary(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/electrical/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}`)
  },

  getElectricalPanelSchedule(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/electrical/project/${projectId}/panel-schedule?revision_id=${encodeURIComponent(revisionId)}`)
  },

  createHydraulicProject(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/hydraulic/project/create', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  dimensionHydraulicProject(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/hydraulic/network/dimension', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  getHydraulicProjectSummary(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/hydraulic/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}`)
  },

  getHydraulicMaterialList(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/hydraulic/project/${projectId}/material-list?revision_id=${encodeURIComponent(revisionId)}`)
  },

  getHydraulicSchemes(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/hydraulic/project/${projectId}/schemes?revision_id=${encodeURIComponent(revisionId)}`)
  },

  createInteriorRoomsFromVesta(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/interior/rooms/from_vesta', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  createInteriorCabinetry(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/interior/cabinetry/create', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  checkInteriorCollisions(projectId: string, revisionId: string, payload: Record<string, unknown> = {}): Promise<APIResponse<any>> {
    return apiClient.post('/interior/collision/check', { project_id: projectId, revision_id: revisionId, ...payload })
  },

  getInteriorProjectSummary(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/interior/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}`)
  },

  getInteriorLayoutContext(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/interior/project/${projectId}/layout-context?revision_id=${encodeURIComponent(revisionId)}`)
  },

  getDocumentationPackage(projectId: string, revisionId: string): Promise<APIResponse<any>> {
    return apiClient.get(`/docs/project/${projectId}/package?revision_id=${encodeURIComponent(revisionId)}`)
  },
}
