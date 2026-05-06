// Geometry utilities
export const geometry = {
  // Calculate distance between two 3D points
  distance: (a: [number, number, number], b: [number, number, number]): number => {
    const [x1, y1, z1] = a
    const [x2, y2, z2] = b
    return Math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2 + (z2 - z1) ** 2)
  },

  // Calculate midpoint between two 3D points
  midpoint: (a: [number, number, number], b: [number, number, number]): [number, number, number] => {
    return [
      (a[0] + b[0]) / 2,
      (a[1] + b[1]) / 2,
      (a[2] + b[2]) / 2
    ]
  },

  // Calculate vector length
  vectorLength: (v: [number, number, number]): number => {
    return Math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
  },

  // Normalize vector
  normalize: (v: [number, number, number]): [number, number, number] => {
    const length = geometry.vectorLength(v)
    if (length === 0) return [0, 0, 0]
    return [v[0] / length, v[1] / length, v[2] / length]
  },

  // Cross product
  cross: (a: [number, number, number], b: [number, number, number]): [number, number, number] => {
    return [
      a[1] * b[2] - a[2] * b[1],
      a[2] * b[0] - a[0] * b[2],
      a[0] * b[1] - a[1] * b[0]
    ]
  },

  // Snap point to grid
  snapToGrid: (point: [number, number, number], gridSize: number): [number, number, number] => {
    return [
      Math.round(point[0] / gridSize) * gridSize,
      Math.round(point[1] / gridSize) * gridSize,
      Math.round(point[2] / gridSize) * gridSize
    ]
  }
}

// BIM utilities
export const bim = {
  // Generate unique ID for BIM elements
  generateId: (type: string): string => {
    const timestamp = Date.now()
    const random = Math.random().toString(36).substr(2, 9)
    return `${type}_${timestamp}_${random}`
  },

  // Calculate wall length from start and end points
  calculateWallLength: (start: [number, number, number], end: [number, number, number]): number => {
    return geometry.distance(start, end)
  },

  // Calculate wall area (length * height)
  calculateWallArea: (length: number, height: number): number => {
    return length * height
  },

  // Calculate wall volume (area * thickness)
  calculateWallVolume: (area: number, thickness: number): number => {
    return area * thickness
  }
}

// Format utilities
export const format = {
  // Format currency
  currency: (value: number, currency = 'BRL'): string => {
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency
    }).format(value)
  },

  // Format area
  area: (value: number): string => {
    return `${value.toFixed(2)} m²`
  },

  // Format volume
  volume: (value: number): string => {
    return `${value.toFixed(2)} m³`
  },

  // Format number with unit
  number: (value: number, unit: string, decimals = 2): string => {
    return `${value.toFixed(decimals)} ${unit}`
  }
}

// Debounce utility
export const debounce = <T extends (...args: any[]) => any>(
  func: T,
  wait: number
): ((...args: Parameters<T>) => void) => {
  let timeout: ReturnType<typeof setTimeout>

  return (...args: Parameters<T>) => {
    clearTimeout(timeout)
    timeout = setTimeout(() => func(...args), wait)
  }
}

// Throttle utility
export const throttle = <T extends (...args: any[]) => any>(
  func: T,
  limit: number
): ((...args: Parameters<T>) => void) => {
  let inThrottle: boolean

  return (...args: Parameters<T>) => {
    if (!inThrottle) {
      func(...args)
      inThrottle = true
      setTimeout(() => inThrottle = false, limit)
    }
  }
}
