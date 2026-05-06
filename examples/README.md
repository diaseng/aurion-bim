# Aurion BIM Release Candidate Examples

These sample projects are static SAFE MODE snapshots prepared for the Aurion BIM v1.0 release candidate.

Each example folder contains:
- `manifest.json`: human-readable metadata and suggested modules.
- `project.json`: canonical project payload that can be copied into `aurion_data/projects/<project_id>/`.
- `latest.json`: pointer to the active revision.
- `revisions/r0001/revision.json`: canonical revision metadata.
- `revisions/r0001/central_model.json`: federated project snapshot for project/review/viewer flows.
- `viewer_scene.json`: direct viewer payload for manual smoke validation.

Suggested copy flow:

```powershell
Copy-Item examples/house_project/* aurion_data/projects/example_house_rc_v1 -Recurse
```

Repeat with the `project_id` declared in each manifest.
