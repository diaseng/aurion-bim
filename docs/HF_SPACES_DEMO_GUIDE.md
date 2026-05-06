# Aurion BIM - Hugging Face Spaces Demo Guide

## Goal

Provide a public-safe Aurion demo on Hugging Face Spaces without exposing production backend, billing, webhooks, or secrets.

## Runtime truth

- Primary demo app: `deploy/huggingface/app.py`
- Recommended SDK: `Docker`
- Public flow: geo context -> orientation -> massing -> cost -> documentation
- Branding assets: `frontend/public/branding/`
- Documentation artifacts: `apps/vesta/artifacts/documentation/`

## Included in the runtime demo

- branded landing page
- GEO context and site orientation preview
- catalog showcase with Blender-generated assets when available
- fixed public demo project
- Vesta massing generation
- Saturno budget estimation with safe local fallback prices
- documentation PDF generation with technical-sheet MVP styling

## Not included

- login
- heavy editing
- private project data
- billing and webhook mutations
- private keys or secrets

## Local validation

From repository root:

```bash
uvicorn deploy.huggingface.app:app --host 127.0.0.1 --port 7860
```

Open `http://127.0.0.1:7860` and trigger the demo flow from the landing page.

## Publish to Hugging Face Space

1. Create a new Space with SDK `docker`.
2. Upload the staged bundle rooted at `deploy/huggingface/` plus `apps/`, `libs/`, `aurion_data/`, `catalog/`, and `frontend/public/branding/`.
3. Ensure `AURION_DATA_DIR` points to the bundled `aurion_data/`.
4. Use the included `deploy/huggingface/Dockerfile`.
5. Expose the app with `uvicorn app:app --host 0.0.0.0 --port 7860`.
6. Validate `/api/demo/project` and `/api/demo/run` after upload and confirm the catalog showcase payload is populated.

## Fallback marketing shell

- The older static preview remains available under `demo/hf_space/`.
- Use the static shell only as a no-backend fallback; it is no longer the primary source of truth for the demo.

## Operational notes

- Keep the runtime demo deterministic and project-scoped.
- Treat external calls as optional; the public demo should degrade, not break.
- Do not add runtime secrets to the Space.
- Prefer packaged local artifacts over live dependencies whenever possible.
