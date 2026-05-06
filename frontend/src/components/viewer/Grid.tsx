import React, { useEffect } from 'react'
import * as THREE from 'three'

export interface GridProps {
  scene?: THREE.Scene
  size?: number
  divisions?: number
  colorCenterLine?: string
  colorGrid?: string
  visible?: boolean
}

export const Grid: React.FC<GridProps> = ({
  scene,
  size = 20,
  divisions = 20,
  colorCenterLine = '#444444',
  colorGrid = '#888888',
  visible = true,
}) => {
  useEffect(() => {
    if (!scene) return

    const gridHelper = new THREE.GridHelper(size, divisions, colorCenterLine, colorGrid)
    gridHelper.name = 'grid'
    gridHelper.visible = visible
    scene.add(gridHelper)

    return () => {
      scene.remove(gridHelper)
      gridHelper.geometry.dispose()
      const materials = Array.isArray(gridHelper.material) ? gridHelper.material : [gridHelper.material]
      materials.forEach((mat) => mat.dispose())
    }
  }, [scene, size, divisions, colorCenterLine, colorGrid, visible])

  return null // This component doesn't render anything visible
}
