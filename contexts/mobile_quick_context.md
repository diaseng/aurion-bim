# Aurion BIM Mobile Quick Context

Status: preparing READY FOR CLOUD-FIRST SPRINT 121.

Source of truth: GitHub repository `https://github.com/engcleber10-del/aurion-bim.git`, branch `main`.

Runtime: Google Colab. Android/mobile is only a command surface.

Main commands:

- `git clone https://github.com/engcleber10-del/aurion-bim.git`
- `cd aurion-bim`
- `bash scripts/colab/setup_colab.sh`
- `bash scripts/colab/run_full_validation.sh`
- `bash scripts/colab/package_hf.sh`

Main links:

- GitHub: `https://github.com/engcleber10-del/aurion-bim.git`
- HF public demo target: `cadeng/aurion-bim-demo`
- Memory: `contexts/aurion_master_context.md`
- Rules: `contexts/aurion_rules.json`
- Sprint 121 prompt: `prompts/sprint121_view_sheet_system.md`

Rules:

- GitHub is the source of truth.
- Colab is the runner.
- HF is a public showcase derived from the real product.
- Do not create a parallel demo.
- Keep prompts small, task-scoped, and versioned in GitHub.
