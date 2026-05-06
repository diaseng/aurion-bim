# Aurion BIM - First Project

## Goal

Load one ready-made SAFE MODE snapshot, open it in the viewer and validate a first real product workflow.

## 1. Pick an example

- `examples/house_project`
- `examples/small_building`
- `examples/urban_block`

## 2. Copy it into runtime storage

Use the `project_id` declared in `manifest.json`.

PowerShell example:

```powershell
New-Item -ItemType Directory -Force aurion_data/projects/example_house_rc_v1 | Out-Null
Copy-Item examples/house_project/* aurion_data/projects/example_house_rc_v1 -Recurse -Force
```

Resulting structure:

```text
aurion_data/projects/<project_id>/
  project.json
  latest.json
  revisions/r0001/revision.json
  revisions/r0001/central_model.json
```

## 3. Start Aurion

```bash
python scripts/start_backend.py
bash scripts/start_frontend.sh
```

## 4. Open the project

- Use the copied `project_id` anywhere the SaaS surface asks for a project reference
- Open the modules listed in the example manifest
- Use `viewer_scene.json` for manual viewer smoke checks when you want a direct scene payload

## 5. Recommended first walkthroughs

- `house_project`: architecture, interiors and budget history
- `small_building`: architecture, MEP and rooftop solar
- `urban_block`: terrain, city massing and landscape overlays

## 6. What to confirm

- The viewer opens without missing-scene errors
- The project revision `r0001` is visible through project/review surfaces
- The example disciplines listed in the manifest match what you see in the workspace
