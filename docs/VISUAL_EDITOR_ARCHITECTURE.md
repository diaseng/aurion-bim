# Visual Editor Architecture

## Gizmos
Gizmos are interactive handles for manipulating elements (translate, rotate, scale). They update element parameters and trigger geometry/constraint updates.

## Visual Snapping
Snapping engine supports grid, vertex, edge, midpoint, and intersection snaps for precise placement.

## Discipline Graph
Represents dependencies between disciplines (e.g., wall supports slab, pipe penetrates wall). Enables coordination and impact analysis.

## Real-Time View Sync
Edits trigger geometry recomputation, viewer update, and quantities/cost update. Changes are broadcast to all users.

## Discipline Visibility
Allows toggling visibility of disciplines (e.g., show/hide MEP, structure, architecture).

## Performance Cache
Caches geometry to avoid unnecessary recomputation. Invalidation occurs on element edit.

## Workflow
1. User manipulates gizmo
2. Snapping engine adjusts position
3. Discipline graph updates dependencies
4. View sync updates all clients
5. Quantities and costs are recalculated

## SAFE MODE
- No contract changes
- No absolute paths
- Use os.path.join
- Create directories with os.makedirs(..., exist_ok=True)
- No server start during pytest
- Tests run offline
