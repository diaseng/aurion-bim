import React, { useRef, useEffect } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'

export interface CameraProps {
  scene?: THREE.Scene
  position?: [number, number, number]
  target?: [number, number, number]
  enableOrbitControls?: boolean
  fov?: number
  near?: number
  far?: number
}

export const Camera: React.FC<CameraProps> = ({
  scene,
  position = [10, 10, 10],
  target = [0, 0, 0],
  enableOrbitControls = true,
  fov = 75,
  near = 0.1,
  far = 1000,
}) => {
  const cameraRef = useRef<THREE.PerspectiveCamera>()
  const controlsRef = useRef<OrbitControls>()

  useEffect(() => {
    if (!scene) return

    // Camera setup
    const hostElement =
      (scene.userData.rendererDomElement as HTMLElement | undefined) || document.body
    const initialWidth = hostElement.clientWidth || window.innerWidth
    const initialHeight = hostElement.clientHeight || window.innerHeight
    const camera = new THREE.PerspectiveCamera(fov, initialWidth / initialHeight, near, far)
    camera.position.set(...position)
    camera.name = 'camera'
    cameraRef.current = camera

    // Add camera to scene
    scene.add(camera)

    // Orbit controls setup
    if (enableOrbitControls) {
      const controls = new OrbitControls(camera, hostElement)
      controls.enableDamping = true
      controls.dampingFactor = 0.05
      controls.screenSpacePanning = false
      controls.minDistance = 1
      controls.maxDistance = 500
      controls.maxPolarAngle = Math.PI / 2
      controls.target.set(...target)
      controlsRef.current = controls
    }

    // Handle resize
    const handleResize = () => {
      if (camera) {
        const nextWidth = hostElement.clientWidth || window.innerWidth
        const nextHeight = hostElement.clientHeight || window.innerHeight
        camera.aspect = nextWidth / Math.max(nextHeight, 1)
        camera.updateProjectionMatrix()
      }
    }

    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      if (controlsRef.current) {
        controlsRef.current.dispose()
      }
      if (scene && camera) {
        scene.remove(camera)
      }
      camera.clear()
    }
  }, [scene, position, target, enableOrbitControls, fov, near, far])

  // Update camera position when props change
  useEffect(() => {
    if (cameraRef.current) {
      cameraRef.current.position.set(...position)
    }
  }, [position])

  // Update controls target when props change
  useEffect(() => {
    if (controlsRef.current) {
      controlsRef.current.target.set(...target)
    }
  }, [target])

  return null // This component doesn't render anything visible
}
