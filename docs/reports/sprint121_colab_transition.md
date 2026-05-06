# Sprint 121 Colab Transition

Date: 2026-05-06

## Status

Sprint 121 was executed locally by operational decision, with GitHub kept as the source of truth.

All Sprint 121 source changes are sent to `origin/main` by the closing push for this sprint.

## Source of truth

- Repository: `https://github.com/engcleber10-del/aurion-bim.git`
- Branch: `main`
- Local execution used only versioned repo scripts and source files.

## Sprint 122 default runner

Starting with Sprint 122, regular execution should happen in Colab.

## Colab commands for next sprint

```bash
git clone https://github.com/engcleber10-del/aurion-bim.git
cd aurion-bim
bash scripts/colab/setup_colab.sh
bash scripts/colab/run_full_validation.sh
```

## Push status

Closing push to `origin/main` is required for completion and is confirmed in the Sprint 121 final response.
