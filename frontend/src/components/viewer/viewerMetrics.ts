import * as THREE from 'three'

export type ViewerQuality = 'high' | 'balanced' | 'low'

export interface ViewerMetricsSnapshot {
  timestampMs: number
  frameTimeMs: number
  fpsAverage: number
  drawCalls: number
  objectCount: number
  meshCount: number
  instancedMeshCount: number
  qualityLevel: ViewerQuality
}

export interface ViewerMetricsCollectorOptions {
  sampleEveryFrames?: number
  maxFrameSamples?: number
  logToConsole?: boolean
}

const DEFAULT_OPTIONS: Required<ViewerMetricsCollectorOptions> = {
  sampleEveryFrames: 20,
  maxFrameSamples: 120,
  logToConsole: false,
}

function average(values: number[]): number {
  if (!values.length) return 0
  return values.reduce((acc, item) => acc + item, 0) / values.length
}

function toFps(frameTimeMs: number): number {
  if (frameTimeMs <= 0) return 0
  return 1000 / frameTimeMs
}

export function estimateDrawCallsApprox(meshCount: number, instancedMeshCount: number): number {
  const regularMeshes = Math.max(0, meshCount - instancedMeshCount)
  return 3 + regularMeshes + instancedMeshCount
}

export function normalizeQualityLevel(value: unknown): ViewerQuality {
  const normalized = String(value || '').toLowerCase()
  if (normalized === 'low' || normalized === 'balanced' || normalized === 'high') {
    return normalized
  }
  return 'high'
}

export function shouldEnableViewerMetricsOverlay(): boolean {
  const isDev = Boolean(import.meta.env.DEV)
  if (!isDev) return false
  const rawFlag = String(import.meta.env.VITE_VIEWER_METRICS || '').trim().toLowerCase()
  return rawFlag === '1' || rawFlag === 'true' || rawFlag === 'on'
}

export function shouldLogViewerMetrics(): boolean {
  const isDev = Boolean(import.meta.env.DEV)
  if (!isDev) return false
  const rawFlag = String(import.meta.env.VITE_VIEWER_METRICS_LOG || '').trim().toLowerCase()
  return rawFlag === '1' || rawFlag === 'true' || rawFlag === 'on'
}

export function createViewerMetricsCollector(inputOptions?: ViewerMetricsCollectorOptions) {
  const options = { ...DEFAULT_OPTIONS, ...(inputOptions || {}) }
  const frameTimes: number[] = []
  let frameCounter = 0
  let lastFrameTimestamp: number | null = null
  let lastLogTimestamp = 0

  const capture = ({
    renderer,
    scene,
    qualityLevel,
  }: {
    renderer: THREE.WebGLRenderer
    scene: THREE.Scene
    qualityLevel: ViewerQuality
  }): ViewerMetricsSnapshot | null => {
    const now = performance.now()
    if (lastFrameTimestamp === null) {
      lastFrameTimestamp = now
      return null
    }

    const frameTimeMs = now - lastFrameTimestamp
    lastFrameTimestamp = now
    frameCounter += 1

    frameTimes.push(frameTimeMs)
    if (frameTimes.length > options.maxFrameSamples) {
      frameTimes.shift()
    }

    if (frameCounter % options.sampleEveryFrames !== 0) {
      return null
    }

    let objectCount = 0
    let meshCount = 0
    let instancedMeshCount = 0
    scene.traverse((obj) => {
      objectCount += 1
      const candidate = obj as THREE.Mesh & { isInstancedMesh?: boolean }
      if (candidate.isMesh) {
        meshCount += 1
      }
      if (candidate.isInstancedMesh) {
        instancedMeshCount += 1
      }
    })

    const avgFrameTime = average(frameTimes)
    const snapshot: ViewerMetricsSnapshot = {
      timestampMs: now,
      frameTimeMs: Number(avgFrameTime.toFixed(3)),
      fpsAverage: Number(toFps(avgFrameTime).toFixed(2)),
      drawCalls: renderer.info.render.calls || estimateDrawCallsApprox(meshCount, instancedMeshCount),
      objectCount,
      meshCount,
      instancedMeshCount,
      qualityLevel: normalizeQualityLevel(qualityLevel),
    }

    if (options.logToConsole && now - lastLogTimestamp >= 1000) {
      lastLogTimestamp = now
      // Keep console logs light and deterministic in dev diagnostics.
      console.debug('[viewer.metrics]', snapshot)
    }

    return snapshot
  }

  const reset = () => {
    frameTimes.length = 0
    frameCounter = 0
    lastFrameTimestamp = null
    lastLogTimestamp = 0
  }

  return {
    capture,
    reset,
  }
}
