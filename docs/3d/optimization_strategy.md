# 3D Optimization Strategy

## Proxies

Viewport uses lightweight proxy geometry. Full geometry is loaded only for detailed preview, render, export, or editing workflows that need it.

This is mandatory for trees, furniture, vegetation, imported warehouse objects, and repeated catalog elements.

## Polygon Reduction

Use decimation first, retopology later when quality requires it.

LOD levels:

- `LOD0`: full asset
- `LOD1`: medium asset
- `LOD2`: viewport proxy

Preserve UVs where possible and record every reduction in the asset manifest.

## Instances And References

Never duplicate heavy geometry for repeated objects. Catalog items reference one asset, and project Instances reference catalog Types.

## Texture Optimization

Reduce textures by use and distance:

- 4K to 2K for close hero objects
- 4K/2K to 1K for normal catalog objects
- 512 for distant or proxy objects

Generate mipmaps or compressed variants where the runtime supports them.

## Scene Cleanup

Remove:

- hidden objects
- unused materials
- useless internal geometry
- import helper nodes
- duplicate meshes

## Runtime Goal

Keep viewport fluid by loading bounding boxes and proxies first, then loading full assets on demand.
