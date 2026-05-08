# Sprint Documentation Standard

Every sprint must produce reports in `docs/reports/`.

## Required Files

Replace `XXX` with the sprint number:

```text
docs/reports/sprintXXX_initial_audit.md
docs/reports/sprintXXX_implementation.md
docs/reports/sprintXXX_validation.md
docs/reports/sprintXXX_hf_update.md
docs/reports/sprintXXX_final.md
```

For named closure sprints, use a stable slug:

```text
docs/reports/final_local_pipeline_lock_initial_audit.md
docs/reports/final_local_pipeline_lock_implementation.md
docs/reports/final_local_pipeline_lock_validation.md
docs/reports/final_local_pipeline_lock_hf.md
docs/reports/final_local_pipeline_lock_final.md
```

## Classifications

- `READY`
- `READY_FOR_HF`
- `PARTIAL`
- `BLOCKED`
- `NEEDS_SECRET`
- `NEEDS_COLAB_RUNTIME_VALIDATION`
- `READY_TO_LEAVE_LOCAL_DEVELOPMENT`

## Minimum Content

Each final report includes:

- objective
- base commit
- files changed
- features implemented
- features not implemented
- validations
- HF status
- risks
- next steps
- final classification
