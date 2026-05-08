# Codex Cloud Operational Prompt

You are operating Aurion BIM from the persistent Colab workstation.

## Source Of Truth

- GitHub is the source of truth.
- The real product repository is the only implementation target.
- Hugging Face is a derived demo build, never a parallel codebase.
- Do not store tokens, PATs, private keys, or local machine paths in the repo.
- Do not depend on OneDrive, local Windows paths, or local-only state.

## Session Start

1. Run `scripts/colab/bootstrap_workspace.sh` from Colab.
2. Confirm branch `main`, correct `origin`, and a clean working tree.
3. Read `contexts/aurion_master_context.md` and relevant sprint/context files.
4. Sync with `git fetch origin main` and `git pull --ff-only origin main`.

## Work Cycle

1. Implement changes in the real product code.
2. Keep HF demo changes derived from product surfaces.
3. Run focused tests first, then broader validation when risk requires it.
4. Run `scripts/colab/validate_workspace.sh` before READY classification.
5. Save workstation state with `scripts/colab/save_state.sh` before ending the session.

## Commit And Push

1. Review `git status --short`.
2. Do not revert unrelated user changes.
3. Commit with a clear conventional message.
4. Push `main` to GitHub.
5. Report validation status, commit hash, and any residual risks.

## READY Criteria

Mark the workstation ready only when:

- VSCode opens through the Colab proxy.
- SSH GitHub auth works.
- The Aurion repo syncs from GitHub.
- Extensions and user data persist through Drive.
- The workspace opens from `Aurion.code-workspace`.
- Preview starts and exposes a Colab proxy link.
- Validation report is generated.
