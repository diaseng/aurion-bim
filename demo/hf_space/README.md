---
title: Aurion BIM Public Demo
colorFrom: blue
colorTo: green
sdk: static
app_file: index.html
pinned: false
---

# Aurion BIM - Hugging Face Spaces Demo (Static)

Public-safe demo for Hugging Face Spaces Free.

This package is intentionally isolated from the production runtime and does not require backend services.

## What this demo includes

- official branding assets (logo, icon, hero)
- discipline hub cards
- plan/commercial cards
- guided mock flow (discipline -> plan -> onboarding preview -> CTA)
- legal/commercial footer with official contact and links

## What this demo does not include

- real backend calls
- real billing/checkout
- real webhooks
- real BIM engines
- secret handling

## Local preview

Use any static server from `demo/hf_space/`.

Example:

```bash
python -m http.server 7860
```

Then open `http://localhost:7860`.

## Publish to Hugging Face Spaces (Free)

1. Create a new Space with `Static` SDK.
2. Upload the contents of this folder (`demo/hf_space`) to the Space repository root.
3. Keep `README.md` metadata and `app_file: index.html`.
4. Push changes.

This sprint keeps the public demo lightweight and controlled.
