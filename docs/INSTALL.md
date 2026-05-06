# Aurion BIM - Install Guide

## 1. Prerequisites

- Python 3.10+
- `pip`
- Node.js 18+
- `npm`
- Optional on Windows: Git Bash or WSL if you want to use the `.sh` startup scripts directly

## 2. Backend setup

```bash
pip install -r requirements.txt
```

Optional Windows activation:

```bat
call aurion_env_activate.cmd
```

## 3. Frontend setup

```bash
cd frontend
npm install
cd ..
```

## 4. Frontend validation

Generic:

```bash
cd frontend
npx tsc --noEmit
npm run build
cd ..
```

PowerShell-friendly compiler call:

```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run build
cd ..
```

## 5. Local startup

Backend:

```bash
python scripts/start_backend.py
```

Frontend with Bash:

```bash
bash scripts/start_frontend.sh
```

Frontend from PowerShell without Bash:

```powershell
cd frontend
npm.cmd run dev -- --host 0.0.0.0 --port 3000
```

Combined local run:

```bash
bash scripts/run_aurion_local.sh
```

The startup scripts do not install dependencies automatically. They stop early and print the next action if `uvicorn` or frontend packages are missing.

## 6. Example projects

Release candidate example snapshots live under:

- `examples/house_project`
- `examples/small_building`
- `examples/urban_block`

Each example includes:

- `manifest.json`
- `project.json`
- `latest.json`
- `revisions/r0001/revision.json`
- `revisions/r0001/central_model.json`
- `viewer_scene.json`

Copy the chosen example into `aurion_data/projects/<project_id>/` using the `project_id` declared in the manifest.

## 7. Release validation

```bash
python -m compileall apps tests tools -q
python tools/extract_fastapi_endpoints.py
python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration
```
