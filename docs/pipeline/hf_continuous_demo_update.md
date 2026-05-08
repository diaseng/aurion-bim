# HF Continuous Demo Update

## Contract

The Hugging Face Space is the public showcase for Aurion BIM. It is not a second product and must never receive parallel implementation code.

Every approved product increment follows this order:

1. Implement in the real product repository.
2. Validate the product.
3. Build the derived demo.
4. Package the HF Space from product artifacts.
5. Publish only when runtime secrets are present.

## Required Commands

The continuous demo flow runs:

```bash
npm run build
npx tsc --noEmit
npm test
npm run playwright
npm run build:demo
bash scripts/colab/hf_update_after_sprint.sh
```

`hf_update_after_sprint.sh` packages `deploy/hf_space_publish` and then delegates publication to `hf_publish_if_ready.sh`.

## Secrets

Required only for publish:

```bash
export HF_TOKEN=...
export AURION_HF_REPO_ID=cadeng/aurion-bim-demo
```

If secrets are absent, the sprint does not fail. The package is generated and the HF status is `NEEDS_SECRET`.

## Source Map Rule

By default, source maps are not allowed in the HF publish package. To override during a controlled debug session:

```bash
export AURION_HF_ALLOW_SOURCEMAPS=1
```

## Reports

The flow writes:

```text
docs/reports/hf_continuous_update_report.md
```

Classifications:

- `READY_FOR_HF`: package exists and can be published.
- `PUBLISHED`: package was uploaded to HF.
- `NEEDS_SECRET`: package exists, publish skipped because secrets are missing.
- `BLOCKED`: validation, packaging, sanitization, or upload failed.
