# Families, Types, And Instances Standard

## Family

A Family defines:

- category
- parametric behavior
- 2D representation
- 3D or proxy representation
- shared parameters
- constraints
- cost mapping
- IFC mapping

Initial categories:

- `WallFamily`
- `DoorFamily`
- `WindowFamily`
- `FloorFamily`
- `RoofFamily`
- `StairFamily`
- `FurnitureFamily`
- `PoolFamily`
- `TerrainObjectFamily`

## Type

A Type is a variation of a Family:

- standard dimensions
- default material
- default cost
- future SINAPI code
- default representation settings

## Instance

An Instance is a placed element:

- project id
- type id
- position
- rotation
- level
- overrides
- host when applicable

Instances should reference Types and shared assets rather than duplicating heavy geometry.
