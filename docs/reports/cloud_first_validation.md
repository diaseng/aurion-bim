# Cloud First Validation

Date: 2026-05-06

Status: passed locally for supported commands.

Local validation:

- `python -m py_compile scripts/colab/write_pipeline_report.py tools/blender_headless/render_thumbnail.py tools/blender_headless/generate_furniture.py tools/blender_headless/generate_pool.py tools/blender_headless/export_gltf.py`: passed
- notebook JSON validation: passed
- required file presence check: passed
- `npm run build`: passed
- `npx tsc --noEmit`: passed
- `npm test`: passed, 31 files and 124 tests passed
- `npx playwright install chromium`: passed
- `npx playwright test --project=chromium`: passed, 2 tests passed
- `npm run build:demo`: passed
- `bash -n scripts/colab/*.sh` via Git Bash absolute path: passed
- `bash scripts/colab/run_full_validation.sh` via Git Bash absolute path: passed
- `bash scripts/colab/package_hf.sh` via Git Bash absolute path: passed
- `bash scripts/colab/publish_hf_from_colab.sh` without secrets: passed and reported `NEEDS_SECRET`

Notes:

- `bash` is not on the default Windows PATH, but Git Bash exists at `C:\Program Files\Git\bin\bash.exe`.
- `npm install` reports existing audit warnings. They did not block build or tests and should be triaged separately.

Colab validation command:

```bash
bash scripts/colab/run_full_validation.sh
```

Classification: READY_FOR_CLOUD_FIRST_SPRINT_121.
