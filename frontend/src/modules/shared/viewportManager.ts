import React from 'react'

export interface ViewportBounds {
  minX: number
  minY: number
  maxX: number
  maxY: number
}

export interface ViewportPoint {
  x: number
  y: number
}

export interface ViewportSize {
  width: number
  height: number
}

export interface ViewportTransform {
  scale: number
  translateX: number
  translateY: number
}

export interface ViewportFitOptions {
  minScale: number
  maxScale: number
  paddingPx: number
  minWorldWidth: number
  minWorldHeight: number
  minVisiblePx: number
}

export interface ViewportManager {
  containerRef: React.RefObject<HTMLDivElement>
  viewportSize: ViewportSize
  transform: ViewportTransform
  fitToViewport: (bounds?: ViewportBounds | null) => void
  centerCanvas: (bounds?: ViewportBounds | null) => void
  resetView: () => void
  ensureVisible: (bounds: ViewportBounds) => void
  focusSelection: (id: string | null, resolveBounds: (id: string) => ViewportBounds | null) => void
  panBy: (deltaX: number, deltaY: number) => void
  zoomAt: (nextScale: number, anchor: ViewportPoint) => void
  worldToScreen: (x: number, y: number) => ViewportPoint
  screenToWorld: (x: number, y: number) => ViewportPoint
}

const DEFAULT_VIEWPORT_SIZE: ViewportSize = {
  width: 1080,
  height: 720,
}

const DEFAULT_VIEWPORT_BOUNDS: ViewportBounds = {
  minX: -6,
  minY: -4,
  maxX: 6,
  maxY: 4,
}

function clamp(value: number, min: number, max: number): number {
  if (min > max) {
    return value
  }
  return Math.min(max, Math.max(min, value))
}

export function normalizeViewportBounds(
  bounds: ViewportBounds | null | undefined,
  options: Pick<ViewportFitOptions, 'minWorldWidth' | 'minWorldHeight'>
): ViewportBounds {
  const source = bounds ?? DEFAULT_VIEWPORT_BOUNDS
  const centerX = (source.minX + source.maxX) * 0.5
  const centerY = (source.minY + source.maxY) * 0.5
  const width = Math.max(source.maxX - source.minX, options.minWorldWidth)
  const height = Math.max(source.maxY - source.minY, options.minWorldHeight)
  return {
    minX: centerX - width * 0.5,
    maxX: centerX + width * 0.5,
    minY: centerY - height * 0.5,
    maxY: centerY + height * 0.5,
  }
}

export function expandViewportBounds(bounds: ViewportBounds, paddingWorld: number): ViewportBounds {
  return {
    minX: bounds.minX - paddingWorld,
    maxX: bounds.maxX + paddingWorld,
    minY: bounds.minY - paddingWorld,
    maxY: bounds.maxY + paddingWorld,
  }
}

export function projectViewportPoint(transform: ViewportTransform, point: ViewportPoint): ViewportPoint {
  return {
    x: point.x * transform.scale + transform.translateX,
    y: transform.translateY - point.y * transform.scale,
  }
}

export function unprojectViewportPoint(transform: ViewportTransform, point: ViewportPoint): ViewportPoint {
  return {
    x: (point.x - transform.translateX) / transform.scale,
    y: (transform.translateY - point.y) / transform.scale,
  }
}

export function projectViewportBounds(transform: ViewportTransform, bounds: ViewportBounds) {
  const topLeft = projectViewportPoint(transform, { x: bounds.minX, y: bounds.maxY })
  const bottomRight = projectViewportPoint(transform, { x: bounds.maxX, y: bounds.minY })
  return {
    left: topLeft.x,
    right: bottomRight.x,
    top: topLeft.y,
    bottom: bottomRight.y,
  }
}

export function fitBoundsToViewport(
  bounds: ViewportBounds | null | undefined,
  viewportSize: ViewportSize,
  options: ViewportFitOptions
): ViewportTransform {
  const normalizedBounds = normalizeViewportBounds(bounds, options)
  const availableWidth = Math.max(160, viewportSize.width - options.paddingPx * 2)
  const availableHeight = Math.max(120, viewportSize.height - options.paddingPx * 2)
  const width = Math.max(normalizedBounds.maxX - normalizedBounds.minX, options.minWorldWidth)
  const height = Math.max(normalizedBounds.maxY - normalizedBounds.minY, options.minWorldHeight)
  const scale = clamp(
    Math.min(availableWidth / width, availableHeight / height),
    options.minScale,
    options.maxScale
  )
  const centerX = (normalizedBounds.minX + normalizedBounds.maxX) * 0.5
  const centerY = (normalizedBounds.minY + normalizedBounds.maxY) * 0.5
  return {
    scale,
    translateX: viewportSize.width * 0.5 - centerX * scale,
    translateY: viewportSize.height * 0.5 + centerY * scale,
  }
}

export function clampViewportTransform(
  transform: ViewportTransform,
  contentBounds: ViewportBounds | null | undefined,
  viewportSize: ViewportSize,
  options: ViewportFitOptions
): ViewportTransform {
  const normalizedBounds = normalizeViewportBounds(contentBounds, options)
  const scale = clamp(transform.scale, options.minScale, options.maxScale)
  const minVisibleX = Math.min(Math.max(options.minVisiblePx, viewportSize.width * 0.18), viewportSize.width * 0.5)
  const minVisibleY = Math.min(Math.max(options.minVisiblePx, viewportSize.height * 0.18), viewportSize.height * 0.5)

  const minTranslateX = minVisibleX - normalizedBounds.maxX * scale
  const maxTranslateX = viewportSize.width - minVisibleX - normalizedBounds.minX * scale
  const minTranslateY = minVisibleY + normalizedBounds.minY * scale
  const maxTranslateY = viewportSize.height - minVisibleY + normalizedBounds.maxY * scale

  return {
    scale,
    translateX: clamp(transform.translateX, minTranslateX, maxTranslateX),
    translateY: clamp(transform.translateY, minTranslateY, maxTranslateY),
  }
}

export function ensureBoundsVisible(
  transform: ViewportTransform,
  targetBounds: ViewportBounds,
  contentBounds: ViewportBounds | null | undefined,
  viewportSize: ViewportSize,
  options: ViewportFitOptions
): ViewportTransform {
  const normalizedTarget = normalizeViewportBounds(targetBounds, {
    minWorldWidth: Math.min(1.2, options.minWorldWidth),
    minWorldHeight: Math.min(1.2, options.minWorldHeight),
  })
  const projectedBounds = projectViewportBounds(transform, normalizedTarget)
  const safePadding = Math.min(Math.max(options.paddingPx * 0.75, 56), Math.min(viewportSize.width, viewportSize.height) * 0.32)

  let translateX = transform.translateX
  let translateY = transform.translateY

  if (projectedBounds.left < safePadding) {
    translateX += safePadding - projectedBounds.left
  }
  if (projectedBounds.right > viewportSize.width - safePadding) {
    translateX -= projectedBounds.right - (viewportSize.width - safePadding)
  }
  if (projectedBounds.top < safePadding) {
    translateY += safePadding - projectedBounds.top
  }
  if (projectedBounds.bottom > viewportSize.height - safePadding) {
    translateY -= projectedBounds.bottom - (viewportSize.height - safePadding)
  }

  return clampViewportTransform(
    {
      ...transform,
      translateX,
      translateY,
    },
    contentBounds,
    viewportSize,
    options
  )
}

export function focusBoundsInViewport(
  transform: ViewportTransform,
  targetBounds: ViewportBounds,
  contentBounds: ViewportBounds | null | undefined,
  viewportSize: ViewportSize,
  options: ViewportFitOptions
): ViewportTransform {
  const paddedBounds = expandViewportBounds(targetBounds, 0.8)
  const fitted = fitBoundsToViewport(paddedBounds, viewportSize, {
    ...options,
    maxScale: Math.min(options.maxScale, Math.max(transform.scale * 1.5, options.minScale)),
  })
  const currentProjection = projectViewportBounds(transform, paddedBounds)
  const alreadyVisible =
    currentProjection.left >= options.paddingPx * 0.6 &&
    currentProjection.right <= viewportSize.width - options.paddingPx * 0.6 &&
    currentProjection.top >= options.paddingPx * 0.6 &&
    currentProjection.bottom <= viewportSize.height - options.paddingPx * 0.6

  if (alreadyVisible) {
    return ensureBoundsVisible(transform, paddedBounds, contentBounds, viewportSize, options)
  }

  return clampViewportTransform(fitted, contentBounds, viewportSize, options)
}

export function viewportBoundsFromCorners(transform: ViewportTransform, viewportSize: ViewportSize): ViewportBounds {
  const topLeft = unprojectViewportPoint(transform, { x: 0, y: 0 })
  const bottomRight = unprojectViewportPoint(transform, { x: viewportSize.width, y: viewportSize.height })
  return {
    minX: Math.min(topLeft.x, bottomRight.x),
    maxX: Math.max(topLeft.x, bottomRight.x),
    minY: Math.min(topLeft.y, bottomRight.y),
    maxY: Math.max(topLeft.y, bottomRight.y),
  }
}

export function useViewportManager(params: {
  contentBounds?: ViewportBounds | null
  minScale?: number
  maxScale?: number
  paddingPx?: number
  minWorldWidth?: number
  minWorldHeight?: number
  minVisiblePx?: number
  initialTransform?: ViewportTransform | null
  onTransformChange?: (transform: ViewportTransform) => void
}): ViewportManager {
  const initialTransform = params.initialTransform
  const onTransformChange = params.onTransformChange
  const options = React.useMemo<ViewportFitOptions>(
    () => ({
      minScale: params.minScale ?? 18,
      maxScale: params.maxScale ?? 144,
      paddingPx: params.paddingPx ?? 88,
      minWorldWidth: params.minWorldWidth ?? 8,
      minWorldHeight: params.minWorldHeight ?? 6,
      minVisiblePx: params.minVisiblePx ?? 96,
    }),
    [
      params.maxScale,
      params.minScale,
      params.minVisiblePx,
      params.minWorldHeight,
      params.minWorldWidth,
      params.paddingPx,
    ]
  )
  const containerRef = React.useRef<HTMLDivElement>(null)
  const [viewportSize, setViewportSize] = React.useState<ViewportSize>(DEFAULT_VIEWPORT_SIZE)
  const normalizedContentBounds = React.useMemo(
    () => normalizeViewportBounds(params.contentBounds, options),
    [options, params.contentBounds]
  )
  const [transform, setTransform] = React.useState<ViewportTransform>(() =>
    initialTransform
      ? clampViewportTransform(initialTransform, normalizedContentBounds, DEFAULT_VIEWPORT_SIZE, options)
      : fitBoundsToViewport(normalizedContentBounds, DEFAULT_VIEWPORT_SIZE, options)
  )
  const initializedRef = React.useRef(false)

  React.useLayoutEffect(() => {
    const node = containerRef.current
    if (!node || typeof ResizeObserver === 'undefined') {
      return
    }

    const observer = new ResizeObserver((entries) => {
      const rect = entries[0]?.contentRect
      if (!rect) {
        return
      }
      setViewportSize((current) => {
        const next = {
          width: Math.max(320, Math.round(rect.width) || current.width),
          height: Math.max(260, Math.round(rect.height) || current.height),
        }
        if (next.width === current.width && next.height === current.height) {
          return current
        }
        return next
      })
    })

    observer.observe(node)
    return () => observer.disconnect()
  }, [])

  React.useEffect(() => {
    setTransform((current) => {
      if (!initializedRef.current) {
        initializedRef.current = true
        if (initialTransform) {
          return clampViewportTransform(initialTransform, normalizedContentBounds, viewportSize, options)
        }
        return fitBoundsToViewport(normalizedContentBounds, viewportSize, options)
      }
      return clampViewportTransform(current, normalizedContentBounds, viewportSize, options)
    })
  }, [initialTransform, normalizedContentBounds, options, viewportSize])

  React.useEffect(() => {
    onTransformChange?.(transform)
  }, [onTransformChange, transform])

  const fitToViewport = React.useCallback(
    (bounds?: ViewportBounds | null) => {
      setTransform(fitBoundsToViewport(bounds ?? normalizedContentBounds, viewportSize, options))
    },
    [normalizedContentBounds, options, viewportSize]
  )

  const centerCanvas = React.useCallback(
    (bounds?: ViewportBounds | null) => {
      const targetBounds = normalizeViewportBounds(bounds ?? normalizedContentBounds, options)
      const centerX = (targetBounds.minX + targetBounds.maxX) * 0.5
      const centerY = (targetBounds.minY + targetBounds.maxY) * 0.5
      setTransform((current) =>
        clampViewportTransform(
          {
            ...current,
            translateX: viewportSize.width * 0.5 - centerX * current.scale,
            translateY: viewportSize.height * 0.5 + centerY * current.scale,
          },
          normalizedContentBounds,
          viewportSize,
          options
        )
      )
    },
    [normalizedContentBounds, options, viewportSize]
  )

  const resetView = React.useCallback(() => {
    setTransform(fitBoundsToViewport(normalizedContentBounds, viewportSize, options))
  }, [normalizedContentBounds, options, viewportSize])

  const ensureVisible = React.useCallback(
    (bounds: ViewportBounds) => {
      setTransform((current) =>
        ensureBoundsVisible(current, bounds, normalizedContentBounds, viewportSize, options)
      )
    },
    [normalizedContentBounds, options, viewportSize]
  )

  const focusSelection = React.useCallback(
    (id: string | null, resolveBounds: (id: string) => ViewportBounds | null) => {
      if (!id) {
        return
      }
      const bounds = resolveBounds(id)
      if (!bounds) {
        return
      }
      setTransform((current) =>
        focusBoundsInViewport(current, bounds, normalizedContentBounds, viewportSize, options)
      )
    },
    [normalizedContentBounds, options, viewportSize]
  )

  const panBy = React.useCallback(
    (deltaX: number, deltaY: number) => {
      setTransform((current) =>
        clampViewportTransform(
          {
            ...current,
            translateX: current.translateX + deltaX,
            translateY: current.translateY + deltaY,
          },
          normalizedContentBounds,
          viewportSize,
          options
        )
      )
    },
    [normalizedContentBounds, options, viewportSize]
  )

  const zoomAt = React.useCallback(
    (nextScale: number, anchor: ViewportPoint) => {
      setTransform((current) => {
        const world = unprojectViewportPoint(current, anchor)
        const scale = clamp(nextScale, options.minScale, options.maxScale)
        return clampViewportTransform(
          {
            scale,
            translateX: anchor.x - world.x * scale,
            translateY: anchor.y + world.y * scale,
          },
          normalizedContentBounds,
          viewportSize,
          options
        )
      })
    },
    [normalizedContentBounds, options, viewportSize]
  )

  const worldToScreen = React.useCallback(
    (x: number, y: number) => projectViewportPoint(transform, { x, y }),
    [transform]
  )

  const screenToWorld = React.useCallback(
    (x: number, y: number) => unprojectViewportPoint(transform, { x, y }),
    [transform]
  )

  return React.useMemo(
    () => ({
      containerRef,
      viewportSize,
      transform,
      fitToViewport,
      centerCanvas,
      resetView,
      ensureVisible,
      focusSelection,
      panBy,
      zoomAt,
      worldToScreen,
      screenToWorld,
    }),
    [
      centerCanvas,
      ensureVisible,
      fitToViewport,
      focusSelection,
      panBy,
      resetView,
      screenToWorld,
      transform,
      viewportSize,
      worldToScreen,
      zoomAt,
    ]
  )
}
