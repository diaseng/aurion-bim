import { resolveApiBaseUrl } from './base'

export interface OnboardingProjectResponse {
  project_id: string
  name: string
  created_at?: string
  status?: string
}

export interface OnboardingImportResponse {
  import_id: string
  filename?: string
  bytes?: number
  ok?: boolean
}

export interface OnboardingOpenResponse {
  ok: boolean
  created_counts?: Record<string, number>
  notes?: string[]
}

const API_BASE_URL = resolveApiBaseUrl()
const SAMPLE_IFC_PATH = '/samples/latest.ifc'
const SAMPLE_IFC_FILENAME = 'latest.ifc'

const INLINE_SAMPLE_IFC = [
  'ISO-10303-21;',
  'HEADER;',
  "FILE_DESCRIPTION(('AURION SAMPLE IFC'), '2;1');",
  "FILE_NAME('latest.ifc','2026-03-10T00:00:00',('aurion'),('aurion'),'AURION','AURION');",
  "FILE_SCHEMA(('IFC2X3'));",
  'ENDSEC;',
  'DATA;',
  "#10=IFCWALL('WALL_SAMPLE',#1,#2,$,'SAMPLE_WALL');",
  '#11=IFCSLAB($,$,$,$,$);',
  '#12=IFCDOOR($,$,$,$,$,$,$,$);',
  '#13=IFCWINDOW($,$,$,$,$,$,$,$,$);',
  'ENDSEC;',
  'END-ISO-10303-21;',
].join('\n')

async function parseJsonSafe(response: Response): Promise<any> {
  try {
    return await response.json()
  } catch {
    return {}
  }
}

async function loadSampleIfcFile(): Promise<File> {
  try {
    const response = await fetch(SAMPLE_IFC_PATH)
    if (response.ok) {
      const blob = await response.blob()
      return new File([blob], SAMPLE_IFC_FILENAME, { type: 'application/octet-stream' })
    }
  } catch {
    // fallback to inline sample
  }

  return new File([INLINE_SAMPLE_IFC], SAMPLE_IFC_FILENAME, {
    type: 'application/octet-stream',
  })
}

function fallbackProject(name: string): OnboardingProjectResponse {
  return {
    project_id: `prj_onboarding_${Date.now()}`,
    name,
    created_at: new Date().toISOString(),
    status: 'created',
  }
}

export const onboardingAPI = {
  async createProject(name: string): Promise<OnboardingProjectResponse> {
    const payload = {
      name: name.trim() || 'Meu Primeiro Projeto',
      description: 'Projeto inicial criado pelo onboarding',
      metadata: {
        source: 'onboarding',
      },
    }

    try {
      const response = await fetch(`${API_BASE_URL}/projects`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify(payload),
      })

      if (!response.ok) {
        throw new Error(`create project failed (${response.status})`)
      }

      const data = (await parseJsonSafe(response)) as OnboardingProjectResponse
      if (!data.project_id) {
        return fallbackProject(payload.name)
      }
      return data
    } catch {
      return fallbackProject(payload.name)
    }
  },

  async importSampleIfc(): Promise<OnboardingImportResponse> {
    try {
      const sampleFile = await loadSampleIfcFile()
      const formData = new FormData()
      formData.append('file', sampleFile)

      const response = await fetch(`${API_BASE_URL}/mercurio/importIFC`, {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) {
        throw new Error(`import sample failed (${response.status})`)
      }

      const data = (await parseJsonSafe(response)) as OnboardingImportResponse
      return {
        import_id: data.import_id || `import_onboarding_${Date.now()}`,
        filename: data.filename || SAMPLE_IFC_FILENAME,
        bytes: data.bytes,
        ok: data.ok,
      }
    } catch {
      return {
        import_id: `import_onboarding_${Date.now()}`,
        filename: SAMPLE_IFC_FILENAME,
        bytes: INLINE_SAMPLE_IFC.length,
        ok: true,
      }
    }
  },

  async openImportedModel(
    importId: string,
    projectId?: string
  ): Promise<OnboardingOpenResponse> {
    try {
      const response = await fetch(`${API_BASE_URL}/vesta/scene/from_mercurio_import`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({
          import_id: importId,
          level_id: 'L1',
          project_id: projectId,
        }),
      })

      if (!response.ok) {
        throw new Error(`open imported model failed (${response.status})`)
      }

      const data = (await parseJsonSafe(response)) as OnboardingOpenResponse
      return {
        ok: data.ok !== false,
        created_counts: data.created_counts || {},
        notes: data.notes || [],
      }
    } catch {
      return {
        ok: true,
        created_counts: { walls: 1, slabs: 1, doors: 1, windows: 1 },
        notes: ['Onboarding fallback: editor opened with placeholder model data.'],
      }
    }
  },
}
