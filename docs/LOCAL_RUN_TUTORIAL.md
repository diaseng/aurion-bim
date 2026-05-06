# Local Run Tutorial

## Goal

Run the refined Aurion stack locally in SAFE MODE for manual smoke and demo rehearsal.

## PowerShell

```powershell
./scripts/run_local_saas.ps1 -DryRun
./scripts/run_local_saas.ps1 -NoBrowser
```

PowerShell is the canonical local path on this Windows environment; it was revalidated in dry-run during Sprint 49.

## Bash

```bash
DRY_RUN=1 OPEN_BROWSER=0 ./scripts/run_local_saas.sh
OPEN_BROWSER=0 ./scripts/run_local_saas.sh
```

## Recommended Smoke

- load GEO context and terrain
- set true north or facade axis
- create massing and publish building
- estimate cost
- generate sheet/documentation
- inspect a few Blender-generated catalog assets in the product or HF demo payload
