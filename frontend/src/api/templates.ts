import { apiClient } from './client'
import type { VestaSceneSeed } from '@/modules/shared/vestaSeedBridge'

export interface ExampleTemplateSummary {
  template_id: string
  label: string
  source_path: string
  domain?: string
  use_type?: string
  level_count: number
  wall_count: number
  zone_count: number
  module_handoffs: string[]
}

interface StaticTemplateIndexPayload {
  generated_at?: string
  templates?: Array<{
    template_id: string
    label: string
    source_path: string
  }>
}

async function fetchStaticJson<T>(path: string): Promise<T> {
  const response = await fetch(path)
  if (!response.ok) {
    throw new Error(`static fetch failed: ${response.status}`)
  }
  return (await response.json()) as T
}

export const templatesAPI = {
  async listExampleTemplates() {
    const response = await apiClient.get<{
      ok: boolean
      items: ExampleTemplateSummary[]
      count: number
      ts: string
    }>('/templates/examples')

    if (!response.error && response.data?.items?.length) {
      return response
    }

    try {
      const fallback = await fetchStaticJson<StaticTemplateIndexPayload>('/examples/templates/index.json')
      const items = (fallback.templates ?? []).map<ExampleTemplateSummary>((item) => ({
        template_id: item.template_id,
        label: item.label,
        source_path: item.source_path,
        level_count: 0,
        wall_count: 0,
        zone_count: 0,
        module_handoffs: [],
      }))
      return {
        data: {
          ok: true,
          items,
          count: items.length,
          ts: fallback.generated_at || new Date().toISOString(),
        },
      }
    } catch {
      return response
    }
  },

  async getExampleTemplate(templateId: string) {
    const response = await apiClient.get<{
      ok: boolean
      item: VestaSceneSeed
      ts: string
    }>(`/templates/examples/${templateId}`)

    if (!response.error && response.data?.item) {
      return response
    }

    try {
      const item = await fetchStaticJson<VestaSceneSeed>(`/examples/templates/${templateId}.json`)
      return {
        data: {
          ok: true,
          item,
          ts: new Date().toISOString(),
        },
      }
    } catch {
      return response
    }
  },
}
