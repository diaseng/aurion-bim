# Colab Remote Development

Colab is an auxiliary remote runtime. It clones GitHub, installs dependencies, executes repo scripts, and writes reports back under `docs/reports`.

## Notebook Flow

Use these notebooks:

- `notebooks/aurion_remote_setup.ipynb`
- `notebooks/aurion_qa_remote.ipynb`
- `notebooks/aurion_blender_headless.ipynb`

Each notebook starts with:

```python
GITHUB_REPO_URL = "https://github.com/<org>/aurion_bim.git"
```

Replace the placeholder with the real repository URL, then run the cells.

## Commands Used

```bash
git clone <repo>
cd aurion_bim
npm install
bash scripts/ci/build.sh
bash scripts/ci/test.sh
bash scripts/ci/package_hf.sh
```

Generated evidence goes to:

- `docs/reports/`
- `artifacts/`

`artifacts/` is intentionally ignored by Git.
