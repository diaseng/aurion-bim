import React, { useRef, useEffect } from 'react'
import * as THREE from 'three'
import { cn } from '@/utils/cn'

export interface Scene3DProps extends React.HTMLAttributes<HTMLDivElement> {
  width?: number
  height?: number
  backgroundColor?: string
  showGrid?: boolean
  showAxes?: boolean
}

export const Scene3D: React.FC<Scene3DProps> = ({
  className,
  width = 800,
  height = 600,
  backgroundColor = '#f0f0f0',
  showGrid = true,
  showAxes = true,
  children,
  ...props
}) => {
  const mountRef = useRef<HTMLDivElement>(null)
  const sceneRef = useRef<THREE.Scene>()
  const rendererRef = useRef<THREE.WebGLRenderer>()
  const cameraRef = useRef<THREE.PerspectiveCamera>()
  const animationFrameRef = useRef<number | null>(null)
  const resizeObserverRef = useRef<ResizeObserver | null>(null)

  const disposeScene = React.useCallback((scene?: THREE.Scene) => {
    if (!scene) return
    scene.traverse((obj) => {
      const meshLike = obj as THREE.Mesh
      if (meshLike.geometry) {
        meshLike.geometry.dispose()
      }
      const material = meshLike.material
      if (material) {
        const mats = Array.isArray(material) ? material : [material]
        mats.forEach((mat) => mat.dispose())
      }
    })
  }, [])

  useEffect(() => {
    if (!mountRef.current) return

    // Scene setup
    const scene = new THREE.Scene()
    scene.background = new THREE.Color(backgroundColor)
    sceneRef.current = scene

    // Renderer setup
    const renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
      preserveDrawingBuffer: false,
    })
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5))
    renderer.setSize(width, height)
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    mountRef.current.appendChild(renderer.domElement)
    rendererRef.current = renderer

    // Camera setup
    const camera = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000)
    camera.position.set(10, 10, 10)
    camera.lookAt(0, 0, 0)
    cameraRef.current = camera
    scene.add(camera)
    scene.userData.rendererDomElement = renderer.domElement

    // Lighting setup
    const ambientLight = new THREE.AmbientLight(0x404040, 0.4)
    scene.add(ambientLight)

    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8)
    directionalLight.position.set(10, 10, 5)
    directionalLight.castShadow = true
    scene.add(directionalLight)

    // Grid helper
    if (showGrid) {
      const gridHelper = new THREE.GridHelper(20, 20)
      scene.add(gridHelper)
    }

    // Axes helper
    if (showAxes) {
      const axesHelper = new THREE.AxesHelper(5)
      scene.add(axesHelper)
    }

    // Animation loop
    const animate = () => {
      animationFrameRef.current = requestAnimationFrame(animate)
      if (document.visibilityState === 'hidden') {
        return
      }
      renderer.render(scene, camera)
    }
    animate()

    const handleResize = () => {
      if (!mountRef.current || !cameraRef.current) return
      const nextWidth = mountRef.current.clientWidth || width
      const nextHeight = mountRef.current.clientHeight || height
      cameraRef.current.aspect = nextWidth / Math.max(nextHeight, 1)
      cameraRef.current.updateProjectionMatrix()
      renderer.setSize(nextWidth, nextHeight)
    }

    window.addEventListener('resize', handleResize, { passive: true })
    if (typeof ResizeObserver !== 'undefined') {
      resizeObserverRef.current = new ResizeObserver(() => handleResize())
      resizeObserverRef.current.observe(mountRef.current)
    }

    return () => {
      if (animationFrameRef.current !== null) {
        cancelAnimationFrame(animationFrameRef.current)
      }
      window.removeEventListener('resize', handleResize)
      if (resizeObserverRef.current) {
        resizeObserverRef.current.disconnect()
        resizeObserverRef.current = null
      }
      disposeScene(scene)
      if (mountRef.current && renderer.domElement) {
        mountRef.current.removeChild(renderer.domElement)
      }
      renderer.renderLists.dispose()
      renderer.forceContextLoss()
      renderer.dispose()
    }
  }, [backgroundColor, disposeScene, height, showAxes, showGrid, width])

  // Clone children and add scene context
  const childrenWithScene = React.Children.map(children, (child) =>
    React.isValidElement(child)
      ? React.cloneElement(child, { scene: sceneRef.current })
      : child
  )

  return (
    <div
      ref={mountRef}
      className={cn('relative', className)}
      style={{ width, height }}
      {...props}
    >
      {childrenWithScene}
    </div>
  )
}
