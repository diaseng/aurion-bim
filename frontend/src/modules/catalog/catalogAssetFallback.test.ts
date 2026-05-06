import { describe, expect, it } from 'vitest'
import {
  generateCatalogPlaceholderDataUri,
  isUsableCatalogImageSrc,
  resolveCatalogPreviewImageSrc,
} from './catalogAssetFallback'

describe('catalogAssetFallback', () => {
  it('does not request relative catalog previews that commonly 404 in demo runs', () => {
    const resolved = resolveCatalogPreviewImageSrc({
      name: 'Sofa',
      category: 'furniture',
      preview_asset: 'catalog/previews/sofa.png',
    })

    expect(resolved.startsWith('data:image/svg+xml')).toBe(true)
  })

  it('keeps usable image sources untouched', () => {
    expect(isUsableCatalogImageSrc('/catalog/previews/sofa.png')).toBe(true)
    expect(isUsableCatalogImageSrc('https://example.com/sofa.png')).toBe(true)
    expect(isUsableCatalogImageSrc('catalog/previews/sofa.png')).toBe(false)
  })

  it('generates a stable inline placeholder', () => {
    const placeholder = generateCatalogPlaceholderDataUri({ name: 'Piscina' })
    expect(placeholder).toContain('data:image/svg+xml')
    expect(decodeURIComponent(placeholder)).toContain('Piscina')
  })
})
