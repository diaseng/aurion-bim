# Colab Remote Development

Colab is the temporary remote runner while GitHub Actions is blocked by billing or spending-limit constraints. GitHub remains the source of truth.

Canonical guide: `docs/pipeline/colab_first_development.md`.

## Notebook Flow

Use these notebooks:

- `notebooks/aurion_colab_bootstrap.ipynb`
- `notebooks/aurion_colab_validation.ipynb`
- `notebooks/aurion_colab_hf_package.ipynb`
- `notebooks/aurion_colab_blender_headless.ipynb`
- `notebooks/aurion_colab_sprint121.ipynb`

They clone:

```text
https://github.com/engcleber10-del/aurion-bim.git
```

Tokens are requested with `getpass` and are not printed.

## Commands Used

```bash
bash scripts/colab/setup_colab.sh
bash scripts/colab/run_full_validation.sh
bash scripts/colab/package_hf.sh
```

Generated evidence goes to ignored runtime folders:

- `docs/reports/` for intentionally versioned reports only
- `artifacts/colab/`
