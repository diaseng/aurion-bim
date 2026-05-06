# Aurion BIM - Getting Started

## 1. Install dependencies

- Backend: `pip install -r requirements.txt`
- Frontend: `cd frontend && npm install`

## 2. Validate the frontend build

```bash
cd frontend
npx tsc --noEmit
npm run build
```

On PowerShell you can also use:

```powershell
cd frontend
.\node_modules\.bin\tsc.cmd --noEmit
npm.cmd run build
```

## 3. Start Aurion locally

Backend:

```bash
python scripts/start_backend.py
```

Frontend:

```bash
bash scripts/start_frontend.sh
```

## 4. Load a release candidate example

Choose one folder from `examples/`:

- `house_project`
- `small_building`
- `urban_block`

Copy the files into `aurion_data/projects/<project_id>/` using the `project_id` declared in the example manifest.

## 5. Open the first workflows

- `house_project`: open `Vesta`, inspect the viewer, then review `Lares` and `Saturno`
- `small_building`: inspect `Vesta`, `Netuno`, `Jupiter` and `Apolo`
- `urban_block`: inspect `Topos`, `Urban` and `Flora`

## 6. Suggested next checks

- Open the shared workspace and confirm collaboration/review surfaces load
- Open `Mercurio` and validate IFC import to viewer flow
- Run the RC validation commands from [INSTALL.md](./INSTALL.md)
