# Hugging Face Public Demo Layer

The Hugging Face demo is a public showcase for Aurion BIM. It is derived from the real product and must never become a parallel demo.

Rules:

- Build from the real frontend/product source.
- Do not include secrets, tokens, private engines, or local-only files.
- Public mock data is allowed only as demo data.
- Product corrections must happen in the real source first.
- Rebuild the HF package after product corrections.
- Publishing from Colab requires `HF_TOKEN` and `AURION_HF_REPO_ID`.

Expected variables:

```bash
export HF_TOKEN="..."
export AURION_HF_REPO_ID="cadeng/aurion-bim-demo"
```

If variables are absent, Colab should generate the package, skip publishing, and report `NEEDS_SECRET`.
