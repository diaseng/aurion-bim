import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

import type { ViewerMetricsSnapshot } from './viewerMetrics'

export interface ViewerMetricsOverlayProps {
  snapshot: ViewerMetricsSnapshot
}

export const ViewerMetricsOverlay: React.FC<ViewerMetricsOverlayProps> = ({ snapshot }) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <div
      data-testid="viewer-metrics-overlay"
      className="absolute top-2 left-2 z-20 pointer-events-none rounded border border-white/20 bg-black/70 px-2 py-1 text-[10px] text-white shadow"
    >
      <div>{t('aurion.metrics_quality_template', undefined, { value: snapshot.qualityLevel })}</div>
      <div>{t('aurion.metrics_fps_template', undefined, { value: snapshot.fpsAverage.toFixed(1) })}</div>
      <div>{t('aurion.metrics_frame_template', undefined, { value: snapshot.frameTimeMs.toFixed(2) })}</div>
      <div>{t('aurion.metrics_draw_calls_template', undefined, { value: snapshot.drawCalls })}</div>
      <div>{t('aurion.metrics_objects_template', undefined, { value: snapshot.objectCount })}</div>
      <div>
        {t('aurion.metrics_meshes_template', undefined, { meshes: snapshot.meshCount, instanced: snapshot.instancedMeshCount })}
      </div>
    </div>
  )
}
