import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const repoRoot = path.resolve(__dirname, '..', '..')

function parseArgs(argv) {
  const options = {
    baseUrl: 'http://127.0.0.1:3000/?panel=hub',
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint82', 'revision_cross_module_flow_report.json'),
    artifactsDir: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint82'),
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
    scenario: 'revision_cross_module_flow',
    pass: false,
    steps: [],
    failures: [],
  }

  try {
    const createProject = assertOk(
      await api(origin, '/projects', {
        method: 'POST',
        body: { name: 'Sprint 82 Revision Cross Module Flow' },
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

    const wallId = `W_S82_${Date.now()}`
    assertOk(
      await api(origin, '/vesta/walls', {
        method: 'POST',
        body: {
          id: wallId,
          level_id: 'L1',
          x1: 0,
          y1: 0,
          x2: 6,
          y2: 0,
          height_m: 3,
          thickness_m: 0.15,
        },
      }),
      'create vesta wall'
    )
    scenario.steps.push('vesta_authoring_seeded')

    const vestaPublish = assertOk(
      await api(origin, `/vesta/projects/${projectId}/publish`, { method: 'POST' }),
      'vesta publish'
    )
    const firstRevisionId = String(vestaPublish.revision_id || '')
    if (!firstRevisionId) {
      throw new Error('Vesta publish did not return a revision id')
    }
    scenario.vesta_revision_id = firstRevisionId
    scenario.steps.push('vesta_published')

    const latest = assertOk(await api(origin, `/projects/${projectId}/latest`), 'resolve latest revision')
    if (String(latest.revision_id || '') !== firstRevisionId) {
      throw new Error(`Latest revision mismatch: expected ${firstRevisionId}, got ${String(latest.revision_id || '')}`)
    }
    scenario.steps.push('latest_route_resolved')

    const structural = assertOk(
      await api(origin, `/projects/${projectId}/revisions/${firstRevisionId}/structural/analysis`, {
        method: 'POST',
        body: {
          id: 'STR_S82_001',
          floor: 'L1',
          columns: [{ id: 'COL_S82_001', position: [0.0, 0.0, 0.0], width_m: 0.3, depth_m: 0.3, height_m: 3.0 }],
          beams: [{ id: 'BEAM_S82_001', start: [0.0, 0.0, 3.0], end: [4.0, 0.0, 3.0], width_m: 0.25, height_m: 0.45 }],
          foundations: [{ id: 'FND_S82_001', position: [0.0, 0.0, -0.6], width_m: 1.2, depth_m: 1.2, height_m: 0.6 }],
          affected_element_ids: [wallId],
        },
      }),
      'structural snapshot'
    )
    scenario.steps.push('structural_revision_route_ok')

    const electrical = assertOk(
      await api(origin, `/projects/${projectId}/revisions/${firstRevisionId}/electrical/circuits`, {
        method: 'POST',
        body: {
          id: 'ELE_S82_001',
          floor: 'L1',
          panel_id: 'PANEL_MAIN',
          path_start: [0.0, 0.0, 2.6],
          path_end: [4.0, 0.0, 2.6],
          architecture_element_id: wallId,
        },
      }),
      'electrical snapshot'
    )
    scenario.steps.push('electrical_revision_route_ok')

    const hydraulic = assertOk(
      await api(origin, `/projects/${projectId}/revisions/${firstRevisionId}/hydraulic/network`, {
        method: 'POST',
        body: {
          id: 'HYD_S82_001',
          floor: 'L1',
          network_type: 'cold_water',
          segments: [{ id: 'PIPE_S82_001', start: [0.0, 0.0, 0.0], end: [4.0, 0.0, 0.0], diameter_mm: 32 }],
          fixtures: [{ id: 'FXT_S82_001', fixture_type: 'tap', position: [4.0, 0.0, 0.0], flow_lpm: 6.0 }],
        },
      }),
      'hydraulic snapshot'
    )
    scenario.steps.push('hydraulic_revision_route_ok')

    const interior = assertOk(
      await api(origin, `/projects/${projectId}/revisions/${firstRevisionId}/interior/layout`, {
        method: 'POST',
        body: {
          id: 'INT_S82_001',
          space_id: 'ROOM_S82_001',
          layout_type: 'furniture_layout',
          furniture: [{ id: 'FURN_S82_001', type: 'cabinet', position: [1.0, 1.0, 0.0], dimensions: [1.2, 0.6, 0.9] }],
          recommendations: ['Validar faixa livre junto a parede publicada do Vesta.'],
        },
      }),
      'interior snapshot'
    )
    scenario.steps.push('interior_revision_route_ok')

    const coordinationRun = assertOk(
      await api(origin, `/projects/${projectId}/revisions/${firstRevisionId}/coordination/run`, {
        method: 'POST',
        body: { requested_by: 'sprint82-e2e' },
      }),
      'coordination run'
    )
    scenario.steps.push('coordination_route_ok')

    const coordinationClashes = assertOk(
      await api(origin, `/projects/${projectId}/revisions/${firstRevisionId}/coordination/clashes`),
      'coordination clashes'
    )
    scenario.steps.push('coordination_clashes_loaded')

    const reviews = assertOk(await api(origin, `/projects/${projectId}/reviews`), 'review summary')
    scenario.steps.push('review_route_ok')

    const saturnoPublish = assertOk(
      await api(origin, `/saturno/projects/${projectId}/publish`, { method: 'POST' }),
      'saturno publish'
    )
    scenario.saturno_revision_id = String(saturnoPublish.revision_id || '')
    scenario.steps.push('saturno_publish_proxy_ok')

    const mercurioPublish = assertOk(
      await api(origin, `/mercurio/projects/${projectId}/publish`, { method: 'POST' }),
      'mercurio publish'
    )
    scenario.mercurio_revision_id = String(mercurioPublish.revision_id || '')
    scenario.steps.push('mercurio_publish_proxy_ok')

    const federation = assertOk(await api(origin, `/projects/${projectId}/federation`), 'federation load')
    scenario.steps.push('federation_loaded')

    const exportIfc = assertOk(
      await api(origin, `/projects/${projectId}/export-ifc`, {
        method: 'POST',
        body: { project_id: projectId, disciplines: ['vesta', 'structural', 'electrical', 'hydraulic', 'interior', 'saturno', 'mercurio'] },
      }),
      'export ifc'
    )
    scenario.steps.push('ifc_export_ok')

    const centralElements = Array.isArray(federation.central_model?.elements) ? federation.central_model.elements : []
    const sharedIds = centralElements
      .map((element) => String(element?.shared_element_id || ''))
      .filter(Boolean)
    scenario.summary = {
      project_id: projectId,
      initial_revision_id: firstRevisionId,
      structural_analysis_count: Array.isArray(structural.analyses) ? structural.analyses.length : 0,
      electrical_circuit_count: Array.isArray(electrical.circuits) ? electrical.circuits.length : 0,
      hydraulic_network_count: Array.isArray(hydraulic.networks) ? hydraulic.networks.length : 0,
      interior_layout_count: Array.isArray(interior.layouts) ? interior.layouts.length : 0,
      review_count: Number(reviews.review_count || 0),
      clash_count: Number(coordinationClashes.clash_count || coordinationRun.clash_count || 0),
      federation_revision_id: String(federation.revision_id || ''),
      federation_disciplines: federation.disciplines || [],
      shared_element_ids: sharedIds.slice(0, 10),
      exported_ifc_path: exportIfc.ifc_path || null,
    }

    scenario.pass = true
  } catch (error) {
    scenario.failures.push(String(error?.stack || error))
  }

  const payload = {
    generated_at: new Date().toISOString(),
    base_url: options.baseUrl,
    scenarios: [scenario],
    passed: scenario.pass,
  }

  fs.writeFileSync(options.report, `${JSON.stringify(payload, null, 2)}\n`, 'utf-8')
  process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`)
  process.exitCode = scenario.pass ? 0 : 1
}

main().catch((error) => {
  process.stderr.write(`${String(error?.stack || error)}\n`)
  process.exitCode = 1
})
