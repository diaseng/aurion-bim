# Family System & Parametric Editor

## Overview

The Aurion BIM parametric editor provides a Revit-like family system with real-time editing capabilities, handle-based manipulation, and live synchronization with the central BIM model.

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Frontend UI   │────│  Editor Commands │────│  Kernel Engine  │
│   (WebGL)       │    │  (Undo/Redo)     │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌────────────────────┐
                    │ Federation System  │
                    │ (Central Model)    │
                    └────────────────────┘
```

## Family System

### Family Definition

Families are reusable parametric templates that define element types:

```python
from apps.kernel.families import FamilyDefinition, FamilyParameter

# Create a custom family
family = FamilyDefinition(
    family_id="custom_wall",
    category="walls",
    name="Custom Wall",
    discipline="jupiter",
    element_type="wall",
    parameters={
        "length": FamilyParameter(
            name="length",
            type="float",
            default_value=5.0,
            min_value=1.0,
            # Family System Documentation

            ## Families
            Families are templates for parametric elements. Each family defines a category, parameter schema, and default values.

            Example:
            ```
            {
                "family_id": "basic_wall",
                "category": "walls",
                "params_schema": {
                    "height": "float",
                    "thickness": "float",
                    "material": "string"
                },
                "default_values": {
                    "height": 3.0,
                    "thickness": 0.15
                }
            }
            ```

            ## Instances
            Instances are placed elements based on families, with specific parameters and placement.

            Example:
            ```
            {
                "id": "W1",
                "family_id": "basic_wall",
                "params": {"height": 3.0, "thickness": 0.15},
                "placement": {"start": {"x": 0, "y": 0}, "end": {"x": 5, "y": 0}}
            }
            ```

            ## Editor Commands
            Commands allow creation, modification, and deletion of elements. Each command supports execute, undo, and redo.
            - CreateElementCommand
            - MoveElementCommand
            - DeleteElementCommand
            - UpdateElementCommand
            - ApplyConstraintCommand

            ## Handle Editing
            Handles are interactive points for editing geometry:
            - endpoint_handle
            - midpoint_handle
            - rotation_handle

            Functions:
            - get_element_handles()
            - move_handle()

            ## Live Sync
            Edits generate deltas, which are applied to the central_model and trigger quantity/cost updates.

            Functions:
            - sync_element_to_central_model()
            - sync_delta()
            - update_revision()

            ## Quantity & Cost Update
            After edits, quantities are recomputed and cost updates are triggered via Saturno endpoint.

            Functions:
            - update_quantities_after_edit()
            - trigger_cost_update()

            ## Workflow
            1. Create project & revision
            2. Create element instance
            3. Move handle
            4. Apply constraint
            5. Recompute quantities
            6. Publish delta

            ## SAFE MODE
            - No contract changes
            - No absolute paths
            - Use os.path.join
            - Create directories with os.makedirs(..., exist_ok=True)
            - No server start during pytest
            - Tests run offline

# Get handles for an element
handles = get_element_handles(element_id)

# Move a handle
success = move_handle(handle_id, new_position)
```

#### Handle Types

- **Endpoint Handles**: Move element endpoints (walls, beams)
- **Midpoint Handles**: Move entire elements
- **Rotation Handles**: Rotate elements
- **Parameter Handles**: Direct parameter editing
- **Scale Handles**: Resize elements

### Handle Movement Flow

```
User drags handle → Update element parameters → Solve constraints → Recompute geometry → Update central model
```

## Live Synchronization

### Delta System

Changes are tracked as deltas for synchronization:

```python
from apps.kernel.sync import sync_manager

# Sync element change
sync_manager.sync_element_to_central_model(
    element_id="wall_1",
    operation="update",
    old_state={"length": 5.0},
    new_state={"length": 10.0}
)

# Publish revision
revision = sync_manager.update_revision("Updated wall dimensions")
```

### Revision Management

Changes are grouped into revisions:

```
Project
├── Revision 1
│   ├── Delta A (create wall)
│   └── Delta B (create column)
├── Revision 2
│   ├── Delta C (move wall)
│   └── Delta D (apply constraint)
└── Revision 3 (current)
    └── Delta E (update quantities)
```

## Live Quantities & Cost

### Automatic Quantity Updates

Element changes automatically trigger quantity recalculation:

```python
from apps.kernel.live_quantities import update_quantities_after_edit

# Update quantities after element edit
success = update_quantities_after_edit(element_id)
```

### Cost Integration

Quantities are sent to Saturno for cost calculation:

```python
from apps.kernel.live_quantities import trigger_cost_update

# Trigger cost update
success = trigger_cost_update(element_id)
```

## Frontend Integration

### REST API Endpoints

The editor provides REST endpoints for frontend integration:

```http
# Create element
POST /editor/element/create
{
  "family_id": "basic_wall",
  "name": "New Wall",
  "placement": {"position": [0, 0, 0]}
}

# Update element
POST /editor/element/update
{
  "instance_id": "wall_1",
  "parameter_updates": {"length": 10.0}
}

# Move handle
POST /editor/handle/move
{
  "handle_id": "wall_1_endpoint",
  "new_position": [10.0, 3.0, 0.0]
}

# Undo/Redo
POST /editor/undo
POST /editor/redo
```

### WebGL Integration

Frontend handles:
- 3D visualization of parametric elements
- Interactive handle rendering
- Real-time geometry updates
- Constraint visualization

## Constraint System

### Geometric Constraints

Elements can be constrained to maintain relationships:

```python
from apps.kernel.editor_commands import ApplyConstraintCommand

constraint_cmd = ApplyConstraintCommand({
    "type": "parallel",
    "elements": ["wall_1", "wall_2"],
    "tolerance": 0.01
})
command_history.execute_command(constraint_cmd)
```

### Constraint Types

- **Parallel**: Elements maintain parallel orientation
- **Perpendicular**: Elements maintain 90-degree angles
- **Distance**: Maintain fixed distances between elements
- **Equal**: Elements maintain equal dimensions

## File Structure

```
apps/kernel/
├── families.py           # Family system
├── editor_commands.py    # Command pattern
├── handles.py           # Handle-based editing
├── sync.py              # Live synchronization
├── live_quantities.py   # Quantity/cost updates
└── endpoints_parametric.py # REST API

tests/
├── test_family_system.py
├── test_editor_commands.py
├── test_handles.py
├── test_live_sync.py
└── test_live_quantities.py

tools/
└── smoke_editor_workflow.py

docs/
└── FAMILY_SYSTEM.md
```

## Development Guidelines

### Safe Mode Rules

- ✅ No absolute paths - use `os.path.join`
- ✅ Create directories with `os.makedirs(..., exist_ok=True)`
- ✅ No server startup during pytest
- ✅ Tests run offline
- ✅ No changes to existing contracts
- ✅ No breaking central model

### Testing

Run the complete test suite:

```bash
python -m pytest tests/test_family_system.py tests/test_editor_commands.py tests/test_handles.py tests/test_live_sync.py tests/test_live_quantities.py -v
```

### Smoke Test

Run end-to-end workflow test:

```bash
python tools/smoke_editor_workflow.py
```

### Compilation Check

Verify all modules compile:

```bash
python -m compileall apps tools -q
```