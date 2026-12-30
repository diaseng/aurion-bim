import React, { useState, useCallback } from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import * as THREE from 'three'
import { Button } from '@/components/ui'
import { cn } from '@/utils/cn'

export interface WallToolProps {
  scene?: THREE.Scene
  onWallCreate?: (wall: any) => void
  snapDistance?: number
  gridSize?: number
}

export const WallTool: React.FC<WallToolProps> = ({
  scene,
  onWallCreate,
  snapDistance = 0.5,
  gridSize = 1,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const [isActive, setIsActive] = useState(false)
  const [startPoint, setStartPoint] = useState<THREE.Vector3 | null>(null)
  const [endPoint, setEndPoint] = useState<THREE.Vector3 | null>(null)
  const [previewWall, setPreviewWall] = useState<THREE.Mesh | null>(null)

  const snapToGrid = useCallback((point: THREE.Vector3): THREE.Vector3 => {
    return new THREE.Vector3(
      Math.round(point.x / gridSize) * gridSize,
      point.y,
      Math.round(point.z / gridSize) * gridSize
    )
  }, [gridSize])

  const createWallGeometry = useCallback((start: THREE.Vector3, end: THREE.Vector3) => {
    const direction = end.clone().sub(start)
    const length = direction.length()
    const height = 3 // Standard wall height

    const geometry = new THREE.BoxGeometry(length, height, 0.2)
    const material = new THREE.MeshLambertMaterial({ color: 0xcccccc })

    const wall = new THREE.Mesh(geometry, material)
    wall.position.copy(start.clone().add(direction.multiplyScalar(0.5)))
    wall.position.y = height / 2
    wall.lookAt(end)

    return wall
  }, [])

  const handleCanvasClick = useCallback((event: MouseEvent) => {
    if (!scene || !isActive) return

    // This is a simplified implementation
    // In a real implementation, you'd use raycasting to get the intersection point
    const rect = (event.target as HTMLElement).getBoundingClientRect()
    const x = ((event.clientX - rect.left) / rect.width) * 2 - 1
    const y = -((event.clientY - rect.top) / rect.height) * 2 + 1

    const point = new THREE.Vector3(x * 10, 0, y * 10)
    const snappedPoint = snapToGrid(point)

    if (!startPoint) {
      setStartPoint(snappedPoint)
    } else {
      setEndPoint(snappedPoint)

      // Create wall
      const wall = createWallGeometry(startPoint, snappedPoint)
      scene.add(wall)
      onWallCreate?.({
        start: startPoint,
        end: snappedPoint,
        height: 3,
        thickness: 0.2,
        mesh: wall
      })

      // Reset for next wall
      setStartPoint(null)
      setEndPoint(null)
      if (previewWall) {
        scene.remove(previewWall)
        setPreviewWall(null)
      }
    }
  }, [scene, isActive, startPoint, snapToGrid, createWallGeometry, onWallCreate, previewWall])

  const handleMouseMove = useCallback((event: MouseEvent) => {
    if (!scene || !isActive || !startPoint) return

    // Simplified mouse position calculation
    const rect = (event.target as HTMLElement).getBoundingClientRect()
    const x = ((event.clientX - rect.left) / rect.width) * 2 - 1
    const y = -((event.clientY - rect.top) / rect.height) * 2 + 1

    const currentPoint = new THREE.Vector3(x * 10, 0, y * 10)
    const snappedPoint = snapToGrid(currentPoint)

    // Update preview wall
    if (previewWall) {
      scene.remove(previewWall)
    }

    const preview = createWallGeometry(startPoint, snappedPoint)
    preview.material = new THREE.MeshLambertMaterial({
      color: 0x888888,
      transparent: true,
      opacity: 0.7
    })
    scene.add(preview)
    setPreviewWall(preview)
  }, [scene, isActive, startPoint, snapToGrid, createWallGeometry, previewWall])

  React.useEffect(() => {
    if (isActive) {
      document.addEventListener('click', handleCanvasClick)
      document.addEventListener('mousemove', handleMouseMove)
    } else {
      document.removeEventListener('click', handleCanvasClick)
      document.removeEventListener('mousemove', handleMouseMove)
      if (previewWall && scene) {
        scene.remove(previewWall)
        setPreviewWall(null)
      }
      setStartPoint(null)
      setEndPoint(null)
    }

    return () => {
      document.removeEventListener('click', handleCanvasClick)
      document.removeEventListener('mousemove', handleMouseMove)
    }
  }, [isActive, handleCanvasClick, handleMouseMove, previewWall, scene])

  return (
    <div className="flex items-center gap-2">
      <Button
        variant={isActive ? 'default' : 'outline'}
        size="sm"
        onClick={() => setIsActive(!isActive)}
      >
        {isActive ? t('aurion.walltool_cancel') : t('aurion.walltool_draw')}
      </Button>
      {isActive && (
        <span className="text-sm text-muted-foreground">
          {t('aurion.walltool_hint')}
        </span>
      )}
    </div>
  )
}