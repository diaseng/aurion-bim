# GitHub Remote Development

GitHub is the source of truth for Aurion BIM. Local folders are disposable editing and execution environments.

## Clone

```bash
git clone <repo>
cd aurion_bim
npm install
```

## Run Local

Linux, macOS, Colab shell, or GitHub runner:

```bash
bash scripts/dev/start_local.sh
bash scripts/dev/stop_local.sh
```

Windows:

```cmd
scripts\dev\start_local.cmd
scripts\dev\stop_local.cmd
```

## Validate Before Merge

```bash
npm run build
npx tsc --noEmit
npm test
npx playwright test
```

The same checks run in `.github/workflows/build.yml`.

## Path Rule

Do not commit paths from a specific workstation. Scripts must derive the root from their own location, for example `scripts/ci/build.sh` resolves `../..` from the script directory.
