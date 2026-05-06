import React, { useCallback } from 'react'
import * as THREE from 'three'

export interface SnappingSystemProps {
  scene?: THREE.Scene
  snapDistance?: number
  gridSize?: number
  enabled?: boolean
}

export const SnappingSystem: React.FC<SnappingSystemProps> = ({
  scene,
  snapDistance = 0.5,
  gridSize = 1,
  enabled = true,
}) => {
  const snapToGrid = useCallback((point: THREE.Vector3): THREE.Vector3 => {
    if (!enabled) return point

    return new THREE.Vector3(
      Math.round(point.x / gridSize) * gridSize,
      point.y,
      Math.round(point.z / gridSize) * gridSize
    )
  }, [enabled, gridSize])

  const snapToObjects = useCallback((point: THREE.Vector3, objects: THREE.Object3D[]): THREE.Vector3 => {
    if (!enabled) return point

    let closestPoint = point.clone()
    let minDistance = snapDistance

    objects.forEach(obj => {
      if (obj instanceof THREE.Mesh) {
        const geometry = obj.geometry
        const position = obj.position

        // Simple snapping to object corners (this is a basic implementation)
        const corners = [
          new THREE.Vector3(-0.5, -0.5, -0.5),
          new THREE.Vector3(0.5, -0.5, -0.5),
          new THREE.Vector3(-0.5, 0.5, -0.5),
          new THREE.Vector3(0.5, 0.5, -0.5),
          new THREE.Vector3(-0.5, -0.5, 0.5),
          new THREE.Vector3(0.5, -0.5, 0.5),
          new THREE.Vector3(-0.5, 0.5, 0.5),
          new THREE.Vector3(0.5, 0.5, 0.5),
        ]

        corners.forEach(corner => {
          const worldCorner = corner.clone()
            .multiplyScalar(obj.scale.x) // Assuming uniform scale
            .add(position)

          const distance = point.distanceTo(worldCorner)
          if (distance < minDistance) {
            minDistance = distance
            closestPoint = worldCorner
          }
        })
      }
    })

    return closestPoint
  }, [enabled, snapDistance])

  const snapPoint = useCallback((point: THREE.Vector3, objects: THREE.Object3D[] = []): THREE.Vector3 => {
    if (!enabled) return point

    const gridSnapped = snapToGrid(point)
    const objectSnapped = snapToObjects(point, objects)

    // Choose the closest snap point
    const gridDistance = point.distanceTo(gridSnapped)
    const objectDistance = point.distanceTo(objectSnapped)

    return gridDistance < objectDistance ? gridSnapped : objectSnapped
  }, [enabled, snapToGrid, snapToObjects])

  return null // This component doesn't render anything visible
}
