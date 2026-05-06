# Full Catalog by Module

## Catalog pipeline

Current safe pipeline for Sprint 76:

1. Source
   - native authoring primitives from each module
   - catalog presets already consumed by `CatalogPanel`
   - imported assets with provenance via Mercurio when available
   - Blender headless remains the safe generation lane for future asset batches, never a parallel runtime
2. Geometry contract
   - proxy / authoring geometry is placed in the viewer with provenance fields
   - module forms own editable parameters
   - placement remains connected to real module endpoints
3. LOD
   - `LOD-0`: proxy / lightweight placement for catalog browsing and coordination
   - `LOD-1`: authoring-ready element with editable parameters
   - `LOD-2`: documentation/cost-ready element with provenance, material and handoff metadata
4. Cost and compliance
   - Saturno binds cost when `sinapi_code`, `cost_link`, `budget_group` or equivalent metadata is present
   - compliance remains module-specific and should not be faked by catalog entries

## Module matrix

### Vesta

- walls
- doors
- windows
- floors
- roofs
- levels and grids
- material presets

### Vulcano

- grids
- columns
- beams
- slabs
- foundations
- concrete / pre-molded families

### Jupiter

- outlets
- switches
- light points
- panels
- conduits / circuits
- SPDA support objects

### Netuno

- columns
- ramais
- fixtures
- reservoirs
- pumps
- network-specific segments

### Lares

- furniture
- cabinetry
- kitchen modules
- bathroom modules
- materials
- finishes
- room-context presets

### Flora

- planting assets
- canteiros
- paths
- decks
- playground and urban support items

### Naiade

- pools
- spas
- lakes
- fountains
- coatings
- pumps and deck-support items

### Stadium

- courts
- bleachers
- support elements
- sports equipment
- circulation support assets

### Apolo

- solar systems
- panels
- strings
- inverters
- supports and roof attachment metadata

### Catalog / Saturno / Mercurio

- cross-module presets
- provenance-bearing imported items
- SINAPI-ready families and bindings
- package-ready items for documentation and federation handoff

## SINAPI integration rules

- do not invent `sinapi_code`
- cost binding should only appear when the module or catalog item carries a real reference
- fallback cost grouping stays explicit as fallback

## Current operating rule

Every catalog item shown in the UI must remain connected to a real placement or authoring path. Catalog breadth is less important than trusted insertion, provenance and handoff.
