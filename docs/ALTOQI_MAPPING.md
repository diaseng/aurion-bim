# AltoQi Mapping

## Sources used

- `Curso-Eberick-e-QiBuilder-Básico.pdf`
- `CURSO-HYDROS-V-4.pdf`
- `tutorial elétrico 270 págs - Lumine - Desbloqueado.pdf`

## Structural: Eberick -> Aurion Structural

### Observed workflow from the manual

- create project
- position columns
- launch beams
- run 3D frame analysis
- launch foundations
- launch slabs
- process structure in rounds
- inspect results
- dimension
- detail
- export/interoperate with BIM references

### Mapping to Aurion

- `Vesta` provides the architectural base.
- `Structural` should own:
  - columns
  - beams
  - slabs
  - foundations
  - structural analysis summary
- Recommended interaction model:
  - generate structural starter package
  - show warnings
  - let the user reprocess after adjustments

### Validation behavior to preserve

- no silent recalculation
- always expose what changed after each processing round
- treat analysis and detailing as consecutive states of the same model

## Hydraulic: Hydros -> Aurion Hydraulic

### Observed workflow from the manual

- use architecture as reference
- work floor by floor
- launch hydraulic/sanitary elements
- connect and size networks
- validate before final documentation

### Mapping to Aurion

- `Hydraulic` should own:
  - cold water
  - sewer
  - fixtures
  - pumps
  - reservoirs
- Recommended interaction model:
  - start from rooms + fixtures
  - generate a starter network
  - allow manual adjustments before cost/publish

### Validation behavior to preserve

- floor-based visualization
- explicit missing connection warnings
- network summary before documentation

## Electrical: Lumine -> Aurion Electrical

### Observed workflow from the manual

- prepare project and floors
- import or reference architecture
- place points
- define circuits
- size conduits/protection
- validate loads and routing
- produce final drawings/reports

### Mapping to Aurion

- `Electrical` should own:
  - outlets
  - luminaires
  - conduits
  - panels
  - circuits
- Recommended interaction model:
  - generate starter points from room intent
  - generate starter circuits from panel template
  - expose warnings and material summary before publish

### Validation behavior to preserve

- calculations must follow point placement, not precede it
- warnings must point to the affected circuit/panel
- documentation should be emitted from the validated network state

## Cross-product behavior learned from AltoQi

- users think in repeated processing rounds, not in one-shot automation
- architecture remains the reference layer for systems and structure
- warnings and result summaries are part of the authoring loop
- detailing/documentation is expected after validation, not as an isolated tool

## Aurion action implications

- `gerar estrutura basica` belongs to the Structural handoff from Vesta.
- `gerar rede hidraulica` belongs to the Hydraulic handoff from rooms + fixtures.
- `gerar circuito automatico` belongs to the Electrical handoff from room intent + panel template.
- all three should be deterministic SAFE MODE generators with editable outputs and explicit warnings
