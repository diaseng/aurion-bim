# Parametric Family Schema

## Minimum Schema

```json
{
  "familyId": "door-single-basic",
  "category": "DoorFamily",
  "name": "Single Door Basic",
  "parameters": [],
  "types": [],
  "representation2D": {},
  "representation3D": {},
  "proxy": {},
  "constraints": [],
  "costData": {},
  "ifcMapping": {}
}
```

## Field Notes

- `familyId`: stable unique identifier.
- `category`: BIM family category.
- `parameters`: shared and family-specific parameters.
- `types`: reusable variations.
- `representation2D`: plan and sheet symbols.
- `representation3D`: full or medium geometry references.
- `proxy`: lightweight viewport model.
- `constraints`: formulas, host rules, dimensional rules.
- `costData`: Saturno connection, future SINAPI mapping.
- `ifcMapping`: Mercurio export/import mapping.

## Validation Rules

- every Family must have at least one Type before catalog publication
- every Type must declare required parameters
- every Instance must reference a valid Type
- heavy geometry must be referenced, not duplicated
- imported assets require license metadata
