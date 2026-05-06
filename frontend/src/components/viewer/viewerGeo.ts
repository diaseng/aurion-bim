import * as THREE from 'three'
import type { GeoViewerLayerKey, ViewerGeoContext } from '@/modules/shared/environmentScene'

export type ViewerTerrainMode = 'solid' | 'wireframe' | 'both'

export interface ViewerGeoState {
  visibility: Record<GeoViewerLayerKey, boolean>
  terrainOpacity: number
  terrainMode: ViewerTerrainMode
}

function defaultVisibility(viewerGeo?: ViewerGeoContext | null): Record<GeoViewerLayerKey, boolean> {
  return {
    osm: Boolean(viewerGeo?.initialVisibility?.osm),
    satellite: Boolean(viewerGeo?.initialVisibility?.satellite),
    terrain: Boolean(viewerGeo?.initialVisibility?.terrain),
    trees: Boolean(viewerGeo?.initialVisibility?.trees),
    water: Boolean(viewerGeo?.initialVisibility?.water),
  }
}

export function buildInitialViewerGeoState(viewerGeo?: ViewerGeoContext | null): ViewerGeoState {
  return {
    visibility: defaultVisibility(viewerGeo),
    terrainOpacity: Math.min(1, Math.max(0.15, Number(viewerGeo?.terrain?.opacity ?? 0.78))),
    terrainMode: 'both',
  }
}

export function syncViewerGeoState(current: ViewerGeoState, viewerGeo?: ViewerGeoContext | null): ViewerGeoState {
  const fallback = defaultVisibility(viewerGeo)
  return {
    ...current,
    visibility: {
      osm: current.visibility.osm || fallback.osm,
      satellite: current.visibility.satellite || fallback.satellite,
      terrain: current.visibility.terrain || fallback.terrain,
      trees: current.visibility.trees || fallback.trees,
      water: current.visibility.water || fallback.water,
    },
    terrainOpacity: Math.min(1, Math.max(0.15, current.terrainOpacity || Number(viewerGeo?.terrain?.opacity ?? 0.78))),
  }
}

export function filterElementsForViewer(
  elements: any[],
  geoState: ViewerGeoState,
  elementLayerVisibility: Record<string, boolean> = {}
): any[] {
  return elements.filter((element) => {
    const layer = String(element?.layer || element?.properties?.layer || '').toLowerCase()
    if (!layer) {
      return true
    }
    if (layer === 'osm') {
      return geoState.visibility.osm
    }
    if (layer === 'trees') {
      return geoState.visibility.trees
    }
    if (layer === 'water') {
      return geoState.visibility.water
    }
    if (Object.prototype.hasOwnProperty.call(elementLayerVisibility, layer)) {
      return Boolean(elementLayerVisibility[layer])
    }
    return true
  })
}

function createSatellitePlane(viewerGeo: ViewerGeoContext, geoState: ViewerGeoState): THREE.Object3D | null {
  if (!viewerGeo.satellite || !geoState.visibility.satellite) {
    return null
  }
  const texture = new THREE.TextureLoader().load(viewerGeo.satellite.url)
  texture.colorSpace = THREE.SRGBColorSpace
  texture.generateMipmaps = false
  texture.minFilter = THREE.LinearFilter
  texture.magFilter = THREE.LinearFilter
  const geometry = new THREE.PlaneGeometry(viewerGeo.satellite.width, viewerGeo.satellite.height)
  const material = new THREE.MeshBasicMaterial({
    map: texture,
    transparent: true,
    opacity: Math.max(0.1, Math.min(1, viewerGeo.satellite.opacity ?? 0.95)),
    depthWrite: false,
    side: THREE.DoubleSide,
  })
  const mesh = new THREE.Mesh(geometry, material)
  mesh.rotation.x = -Math.PI / 2
  mesh.position.set(...viewerGeo.satellite.center)
  mesh.name = `GeoSatellite_${viewerGeo.satellite.id}`
  return mesh
}

function createTerrainObjects(viewerGeo: ViewerGeoContext, geoState: ViewerGeoState): THREE.Object3D[] {
  if (!viewerGeo.terrain || !geoState.visibility.terrain) {
    return []
  }
  const points = viewerGeo.terrain.mesh.points ?? []
  const triangles = viewerGeo.terrain.mesh.triangles ?? []
  if (!points.length || !triangles.length) {
    return []
  }

  const geometry = new THREE.BufferGeometry()
  geometry.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(points.flatMap((point) => point.position), 3)
  )
  geometry.setIndex(triangles.flat())
  geometry.computeVertexNormals()

  const objects: THREE.Object3D[] = []
  if (geoState.terrainMode === 'solid' || geoState.terrainMode === 'both') {
    const solid = new THREE.Mesh(
      geometry.clone(),
      new THREE.MeshStandardMaterial({
        color: 0x8c7a55,
        transparent: true,
        opacity: geoState.terrainOpacity,
        side: THREE.DoubleSide,
      })
    )
    solid.name = `GeoTerrainSolid_${viewerGeo.terrain.id}`
    objects.push(solid)
  }
  if (geoState.terrainMode === 'wireframe' || geoState.terrainMode === 'both') {
    const wire = new THREE.Mesh(
      geometry.clone(),
      new THREE.MeshBasicMaterial({
        color: 0x4f5b3c,
        wireframe: true,
        transparent: true,
        opacity: Math.max(0.2, geoState.terrainOpacity - 0.1),
      })
    )
    wire.name = `GeoTerrainWire_${viewerGeo.terrain.id}`
    objects.push(wire)
  }
  return objects
}

export function buildViewerGeoObjects(viewerGeo: ViewerGeoContext | null | undefined, geoState: ViewerGeoState): THREE.Object3D[] {
  if (!viewerGeo) {
    return []
  }
  const objects: THREE.Object3D[] = []
  const satellite = createSatellitePlane(viewerGeo, geoState)
  if (satellite) {
    objects.push(satellite)
  }
  objects.push(...createTerrainObjects(viewerGeo, geoState))
  return objects
}
