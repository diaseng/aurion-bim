export interface SiteOrientationState {
  project_id: string
  project_north: number
  true_north: number
  facade_axis?: number | null
  facade_axis_relative_to_true_north_deg?: number | null
  orientation_story?: string | null
  orientation_matrix: number[][]
  shadow_context_summary?: {
    hemisphere?: string | null
    preferred_sun_face?: string | null
    recommended_primary_facade?: string | null
    recommended_service_face?: string | null
    facade_cardinal?: string | null
    back_cardinal?: string | null
    true_north_cardinal?: string | null
    solar_strategy?: string | null
    alignment_note?: string | null
    implantation_note?: string | null
    shadow_note?: string | null
  } | null
}

export function cardinalLabel(angleDeg: number | null | undefined): string {
  if (angleDeg === null || angleDeg === undefined || Number.isNaN(angleDeg)) {
    return 'unknown'
  }
  const normalized = ((angleDeg % 360) + 360) % 360
  if (normalized >= 315 || normalized < 45) return 'north'
  if (normalized >= 45 && normalized < 135) return 'east'
  if (normalized >= 135 && normalized < 225) return 'south'
  return 'west'
}

export function summarizeSiteOrientation(state: SiteOrientationState | null | undefined): string {
  if (!state) {
    return 'Orientation pending.'
  }
  const facade = cardinalLabel(state.facade_axis ?? null)
  const north = cardinalLabel(state.true_north)
  const preferred =
    state.shadow_context_summary?.recommended_primary_facade ??
    state.shadow_context_summary?.preferred_sun_face ??
    'north'
  const service =
    state.shadow_context_summary?.recommended_service_face ??
    state.shadow_context_summary?.back_cardinal ??
    'south'
  const alignment = state.shadow_context_summary?.alignment_note || state.orientation_story
  const relationship =
    state.facade_axis_relative_to_true_north_deg === null || state.facade_axis_relative_to_true_north_deg === undefined
      ? null
      : `${Math.round(state.facade_axis_relative_to_true_north_deg)}deg from true north`

  const base = `Facade ${facade} | true north ${north} | prefer ${preferred}-facing primary facade and ${service} service face`
  if (alignment && relationship) {
    return `${base} | ${relationship} | ${alignment}`
  }
  if (alignment) {
    return `${base} | ${alignment}`
  }
  if (relationship) {
    return `${base} | ${relationship}`
  }
  return `${base}.`
}
