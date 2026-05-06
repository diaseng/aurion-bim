# Local Installer And Update Flow

Updated at: 2026-04-10

## Install

1. Run `installer/aurion_setup.exe` or execute `python -m tools.desktop_runtime.setup_app`.
2. Confirm that `install_manifest.json` exists in the installation root.
3. Verify that `aurion_desktop.exe`, `run_aurion_desktop.cmd` and `update_aurion.cmd` were copied to the install folder.

## Configure

1. Ensure `.venv` was created and dependencies were installed.
2. Confirm that `frontend/dist` exists before the first desktop launch.
3. Review `config/dev_license.json` for the local development license created by the installer.

## Launch

1. Use `run_aurion_desktop.cmd` for the commercial desktop flow.
2. Use `run_aurion.cmd` for SAFE mode and `run_aurion_full.cmd` for deeper stack coverage.
3. Open `logs/desktop/desktop_launcher.latest.json` to confirm:
   - version
   - update summary
   - modules available
   - system status
   - first run CTA

## First Run

1. Start from `http://127.0.0.1:3000/?panel=hub`.
2. Follow the Product Hub welcome flow.
3. Use the `Criar primeiro projeto` CTA before opening Vesta, Jupiter or Netuno.

## Update

1. Run `update_aurion.cmd`.
2. Review `logs/updates/update_latest.json`.
3. Relaunch with `run_aurion_desktop.cmd`.

## Recovery

1. If launch readiness looks wrong, inspect:
   - `logs/desktop/desktop_launcher.latest.json`
   - `logs/runtime.*.state.json`
   - `logs/updates/update_latest.json`
2. If frontend assets are missing, run `update_aurion.cmd` or rebuild `frontend`.
3. Use `python -m tools.desktop_runtime.launcher --no-window` for headless validation.
