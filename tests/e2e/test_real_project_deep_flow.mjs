import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const repoRoot = path.resolve(__dirname, '..', '..')

function parseArgs(argv) {
  const options = {
    baseUrl: 'http://127.0.0.1:3000/?panel=hub',
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint83', 'real_project_deep_flow_report.json'),
    artifactsDir: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint83'),
  }

  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index]
    const next = argv[index + 1]
    if (arg === '--base-url' && next) {
      options.baseUrl = next
      index += 1
    } else if (arg === '--report' && next) {
      options.report = next
      index += 1
    } else if (arg === '--artifacts-dir' && next) {
      options.artifactsDir = next
      index += 1
    }
  }

  return options
}

function ensureDir(dirPath) {
  fs.mkdirSync(dirPath, { recursive: true })
}

async function api(origin, pathname, init = {}) {
  const url = new URL(pathname, origin).toString()
  const headers = { ...(init.headers || {}) }
  let body = init.body
  if (body && typeof body !== 'string') {
    body = JSON.stringify(body)
    headers['Content-Type'] = 'application/json'
  }
  const response = await fetch(url, {
    method: init.method || 'GET',
    headers,
    body,
  })
  const text = await response.text()
  let data
  try {
    data = JSON.parse(text)
  } catch {
    data = text
  }
  return {
    ok: response.ok,
    status: response.status,
    data,
  }
}

function assertOk(response, label) {
  if (!response.ok) {
    throw new Error(`${label} failed: HTTP ${response.status} :: ${JSON.stringify(response.data)}`)
  }
  return response.data
}

async function main() {
  const options = parseArgs(process.argv.slice(2))
  ensureDir(options.artifactsDir)
  ensureDir(path.dirname(options.report))

  const origin = new URL(options.baseUrl).origin
  const scenario = {
    scenario: 'real_project_deep_flow',
    pass: false,
    steps: [],
    failures: [],
  }

  try {
    const createProject = assertOk(
      await api(origin, '/projects', {
        method: 'POST',
        body: { name: 'Sprint 83 Deep Real Project' },
      }),
      'create project'
    )
    const projectId = String(createProject.project_id || createProject.project?.project_id || '')
    if (!projectId) {
      throw new Error('Project id was not returned by backend entrypoint')
    }
    scenario.project_id = projectId
    scenario.steps.push('project_created')

    assertOk(
      await api(origin, '/vesta/scene/default', {
        method: 'POST',
        body: { project_id: projectId, reset_existing: true },
      }),
      'seed vesta scene'
    )
    scenario.steps.push('vesta_seeded')

    for (const level of [
      { id: 'L1', name: 'Nivel 1', elevation_m: 0.0 },
      { id: 'L2', name: 'Nivel 2', elevation_m: 3.0 },
    ]) {
      assertOk(await api(origin, '/vesta/levels', { method: 'POST', body: level }), `create level ${level.id}`)
    }
    scenario.steps.push('levels_created')

    const walls = [
      { id: 'W83_A', level_id: 'L1', x1: 0, y1: 0, x2: 8, y2: 0, height_m: 3, thickness_m: 0.15 },
      { id: 'W83_B', level_id: 'L1', x1: 8, y1: 0, x2: 8, y2: 6, height_m: 3, thickness_m: 0.15 },
      { id: 'W83_C', level_id: 'L1', x1: 8, y1: 6, x2: 0, y2: 6, height_m: 3, thickness_m: 0.15 },
      { id: 'W83_D', level_id: 'L1', x1: 0, y1: 6, x2: 0, y2: 0, height_m: 3, thickness_m: 0.15 },
      { id: 'W83_E', level_id: 'L1', x1: 4.02, y1: 0.04, x2: 4.02, y2: 6, height_m: 3, thickness_m: 0.15 },
    ]
    for (const wall of walls) {
      assertOk(await api(origin, '/vesta/walls', { method: 'POST', body: wall }), `create wall ${wall.id}`)
    }
    scenario.steps.push('multi_room_walls_created')

    assertOk(
      await api(origin, '/vesta/windows', {
        method: 'POST',
        body: {
          id: 'WIN83_A',
          level_id: 'L1',
          wall_id: 'W83_A',
          offset_m: 2.0,
          sill_m: 1.1,
          width_m: 1.5,
          height_m: 1.1,
        },
      }),
      'create window'
    )
    assertOk(
      await api(origin, '/vesta/slabs', {
        method: 'POST',
        body: {
          id: 'SLAB83_A',
          level_id: 'L1',
          polygon: [[0, 0], [8, 0], [8, 6], [0, 6]],
          thickness_m: 0.14,
        },
      }),
      'create slab'
    )
    assertOk(
      await api(origin, '/vesta/roofs', {
        method: 'POST',
        body: {
          id: 'ROOF83_A',
          level_id: 'L1',
          footprint: [[0, 0], [8, 0], [8, 6], [0, 6]],
          height_m: 1.1,
          slope_ratio: 0.18,
          height_offset_m: 0.2,
          ridge_axis: 'x',
          eave_overhang_m: 0.3,
          thickness_m: 0.1,
        },
      }),
      'create roof'
    )
    assertOk(
      await api(origin, '/vesta/ramps', {
        method: 'POST',
        body: {
          id: 'RAMP83_A',
          base_level_id: 'L1',
          top_level_id: 'L2',
          path_start: [0, -2],
          path_end: [30, -2],
          width_m: 1.5,
          run_m: 30,
          slope_ratio: 0.1,
          thickness_m: 0.15,
        },
      }),
      'create ramp'
    )
    scenario.steps.push('vesta_depth_elements_created')

    const vestaSummary = assertOk(await api(origin, '/vesta/scene/summary'), 'vesta summary')
    scenario.steps.push('vesta_summary_loaded')

    const publish = assertOk(await api(origin, `/vesta/projects/${projectId}/publish`, { method: 'POST' }), 'vesta publish')
    const revisionId = String(publish.revision_id || '')
    if (!revisionId) {
      throw new Error('Vesta publish did not return a revision id')
    }
    scenario.revision_id = revisionId
    scenario.steps.push('vesta_published')

    const latest = assertOk(await api(origin, `/projects/${projectId}/latest`), 'resolve latest revision')
    if (String(latest.revision_id || '') !== revisionId) {
      throw new Error(`Latest revision mismatch: expected ${revisionId}, got ${String(latest.revision_id || '')}`)
    }
    scenario.steps.push('latest_route_ok')

    assertOk(
      await api(origin, '/structural/project/from_reference', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, level_id: 'L1', grid_spacing_m: 4.0 },
      }),
      'create structural project'
    )
    for (const position of [
      [0, 0, 0],
      [4, 0, 0],
      [8, 0, 0],
    ]) {
      assertOk(
        await api(origin, '/structural/columns/place', {
          method: 'POST',
          body: { project_id: projectId, revision_id: revisionId, level_id: 'L1', position, width_m: 0.3, depth_m: 0.3, height_m: 3.0 },
        }),
        `place column ${position.join('_')}`
      )
      assertOk(
        await api(origin, '/structural/foundations/place', {
          method: 'POST',
          body: { project_id: projectId, revision_id: revisionId, level_id: 'L1', position: [position[0], position[1], -0.6], width_m: 1.2, depth_m: 1.2, height_m: 0.6 },
        }),
        `place foundation ${position.join('_')}`
      )
    }
    assertOk(
      await api(origin, '/structural/beams/place', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, level_id: 'L1', start: [0, 0, 3], end: [4, 0, 3], width_m: 0.25, height_m: 0.45 },
      }),
      'place beam 1'
    )
    assertOk(
      await api(origin, '/structural/beams/place', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, level_id: 'L1', start: [4, 0, 3], end: [8, 0, 3], width_m: 0.25, height_m: 0.45 },
      }),
      'place beam 2'
    )
    const structuralPrecheck = assertOk(
      await api(origin, '/structural/precheck/run', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, notes: 'deep flow validation' },
      }),
      'structural precheck'
    )
    scenario.steps.push('structural_depth_validated')

    assertOk(
      await api(origin, '/electrical/project/create', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, level_id: 'L1' },
      }),
      'create electrical project'
    )
    for (const point of [
      { id: 'PNT83_A', floor: 'L1', point_type: 'outlet', position: [1.0, 0.0, 0.3], power_w: 180 },
      { id: 'PNT83_B', floor: 'L1', point_type: 'light', position: [6.0, 0.0, 2.6], power_w: 120 },
    ]) {
      assertOk(
        await api(origin, `/projects/${projectId}/revisions/${revisionId}/electrical/points`, { method: 'POST', body: point }),
        `create point ${point.id}`
      )
    }
    assertOk(
      await api(origin, '/electrical/circuits/assign', {
        method: 'POST',
        body: {
          project_id: projectId,
          revision_id: revisionId,
          circuit_id: 'CIR83_A',
          panel_id: 'PANEL_MAIN',
          point_ids: ['PNT83_A', 'PNT83_B'],
          floor: 'L1',
        },
      }),
      'assign electrical circuit'
    )
    assertOk(
      await api(origin, `/projects/${projectId}/revisions/${revisionId}/electrical/condutos`, {
        method: 'POST',
        body: { id: 'CDT83_A', floor: 'L1', start: [0, 0, 2.6], end: [8, 0, 2.6], diameter_mm: 25, circuit_id: 'CIR83_A' },
      }),
      'route conduit'
    )
    const electricalDimension = assertOk(
      await api(origin, '/electrical/circuits/dimension', {
        method: 'POST',
        body: {
          project_id: projectId,
          revision_id: revisionId,
          circuit_id: 'CIR83_A',
          panel_id: 'PANEL_MAIN',
          point_ids: ['PNT83_A', 'PNT83_B'],
          floor: 'L1',
        },
      }),
      'dimension electrical'
    )
    scenario.steps.push('electrical_depth_validated')

    assertOk(
      await api(origin, '/hydraulic/project/create', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, level_id: 'L1' },
      }),
      'create hydraulic project'
    )
    assertOk(
      await api(origin, '/hydraulic/columns/place', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, floor: 'L1', network_type: 'cold_water', start: [0, 0, 0], end: [0, 0, 3], diameter_mm: 40 },
      }),
      'create hydraulic riser'
    )
    assertOk(
      await api(origin, '/hydraulic/pipes/route', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, floor: 'L1', network_type: 'cold_water', start: [0, 0, 3], end: [8, 0, 3], diameter_mm: 32, flow_lpm: 6.0, slope_pct: 1.0 },
      }),
      'route hydraulic pipe'
    )
    assertOk(
      await api(origin, '/hydraulic/fixtures/place', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, floor: 'L1', network_type: 'cold_water', fixture_type: 'tap', position: [8, 0, 3], flow_lpm: 6.0 },
      }),
      'place hydraulic fixture'
    )
    assertOk(
      await api(origin, '/hydraulic/network/assign', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, floor: 'L1', network_type: 'cold_water' },
      }),
      'assign hydraulic network'
    )
    const hydraulicDimension = assertOk(
      await api(origin, '/hydraulic/network/dimension', {
        method: 'POST',
        body: { project_id: projectId, revision_id: revisionId, floor: 'L1', network_type: 'cold_water' },
      }),
      'dimension hydraulic'
    )
    scenario.steps.push('hydraulic_depth_validated')

    const structuralSummary = assertOk(await api(origin, `/structural/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}`), 'structural summary')
    const electricalSummary = assertOk(await api(origin, `/electrical/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}`), 'electrical summary')
    const hydraulicSummary = assertOk(await api(origin, `/hydraulic/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}`), 'hydraulic summary')
    const federation = assertOk(await api(origin, `/projects/${projectId}/federation`), 'federation load')
    const exportIfc = assertOk(
      await api(origin, `/projects/${projectId}/export-ifc`, {
        method: 'POST',
        body: { project_id: projectId, disciplines: ['vesta', 'structural', 'electrical', 'hydraulic'] },
      }),
      'export ifc'
    )
    scenario.steps.push('federation_and_ifc_validated')

    scenario.summary = {
      project_id: projectId,
      revision_id: revisionId,
      wall_count: Number(vestaSummary.counts?.walls ?? 0),
      slab_count: Number(vestaSummary.counts?.slabs ?? 0),
      roof_count: Number(vestaSummary.counts?.roofs ?? 0),
      ramp_count: Number(vestaSummary.counts?.ramps ?? 0),
      structural_grid_status: structuralSummary.summary?.grid_coherence?.status || structuralPrecheck.grid_coherence?.status || 'pending',
      structural_support_status: structuralSummary.summary?.connection_feedback?.status || structuralPrecheck.connection_feedback?.status || 'pending',
      electrical_connection_status: electricalSummary.summary?.connection_feedback?.status || electricalDimension.connection_feedback?.status || 'pending',
      electrical_connected_points: Number(electricalSummary.summary?.connection_feedback?.connected_point_count ?? 0),
      hydraulic_vertical_status: hydraulicSummary.summary?.vertical_logic?.status || hydraulicDimension.vertical_logic?.status || 'pending',
      hydraulic_vertical_segments: Number(hydraulicSummary.summary?.vertical_logic?.vertical_segment_count ?? 0),
      federation_element_count: Array.isArray(federation.central_model?.elements) ? federation.central_model.elements.length : 0,
      ifc_file: String(exportIfc.ifc_path || exportIfc.file || exportIfc.path || exportIfc.dst_path || ''),
    }

    if (scenario.summary.wall_count < 5) {
      throw new Error(`Expected at least 5 walls, got ${scenario.summary.wall_count}`)
    }
    if (scenario.summary.roof_count < 1 || scenario.summary.ramp_count < 1) {
      throw new Error(`Expected roof and ramp counts >= 1, got roof=${scenario.summary.roof_count} ramp=${scenario.summary.ramp_count}`)
    }
    if (scenario.summary.structural_grid_status !== 'stable' || scenario.summary.structural_support_status !== 'stable') {
      throw new Error(`Structural feedback not stable: ${JSON.stringify(scenario.summary)}`)
    }
    if (scenario.summary.electrical_connection_status !== 'stable' || scenario.summary.electrical_connected_points < 2) {
      throw new Error(`Electrical feedback not stable: ${JSON.stringify(scenario.summary)}`)
    }
    if (scenario.summary.hydraulic_vertical_status !== 'stable' || scenario.summary.hydraulic_vertical_segments < 1) {
      throw new Error(`Hydraulic feedback not stable: ${JSON.stringify(scenario.summary)}`)
    }
    if (!scenario.summary.ifc_file) {
      throw new Error('IFC export did not return a file path')
    }

    scenario.pass = true
  } catch (error) {
    scenario.failures.push(error instanceof Error ? error.message : String(error))
    scenario.pass = false
    process.exitCode = 1
  } finally {
    fs.writeFileSync(options.report, `${JSON.stringify(scenario, null, 2)}\n`, 'utf8')
  }
}

void main()
