import React from 'react'

import type { ViewerMetricsSnapshot } from './viewerMetrics'

export interface ViewerMetricsOverlayProps {
  snapshot: ViewerMetricsSnapshot
}

export const ViewerMetricsOverlay: React.FC<ViewerMetricsOverlayProps> = ({ snapshot }) => {
  return (
    <div
      data-testid="viewer-metrics-overlay"
      className="absolute top-2 left-2 z-20 pointer-events-none rounded border border-white/20 bg-black/70 px-2 py-1 text-[10px] text-white shadow"
    >
      <div>quality: {snapshot.qualityLevel}</div>
      <div>fps(avg): {snapshot.fpsAverage.toFixed(1)}</div>
      <div>frame(ms): {snapshot.frameTimeMs.toFixed(2)}</div>
      <div>drawCalls: {snapshot.drawCalls}</div>
      <div>objects: {snapshot.objectCount}</div>
      <div>
        meshes: {snapshot.meshCount} / instanced: {snapshot.instancedMeshCount}
      </div>
    </div>
  )
}
