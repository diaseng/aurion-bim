# GitHub Publish Guide

This guide prepares Aurion BIM for GitHub-first publishing without committing secrets.

## Remote Setup

Confirm the local branch and status:

```bash
git branch --show-current
git status
git log --oneline -5
```

Add the official GitHub repository only after the final URL is known:

```bash
git remote add origin <GITHUB_REPO_URL>
```

Verify the configured remote:

```bash
git remote -v
```

Push `main`:

```bash
git push -u origin main
```

Confirm the remote head:

```bash
git ls-remote origin refs/heads/main
```

The expected first migration commit is:

```text
68a39313dff1ffe76264f84db3d90e8096edacf1
```

## GitHub Actions Configuration

Open:

GitHub -> Settings -> Secrets and variables -> Actions

Configure:

| Name | Type | Used By |
| --- | --- | --- |
| `HF_TOKEN` | Repository Secret | `secrets.HF_TOKEN` in `.github/workflows/hf_deploy.yml` |
| `AURION_HF_REPO_ID` | Repository Variable | `vars.AURION_HF_REPO_ID` in `.github/workflows/hf_deploy.yml` |

Do not commit real values to `.env`, docs, notebooks, workflow files, or deploy folders.

## Verify Actions

After pushing `main`, open the repository Actions tab and validate:

| Workflow | Expected Result |
| --- | --- |
| `build.yml` | PASS |
| `test.yml` | PASS |
| `playwright.yml` | PASS |
| `hf_deploy.yml` | PASS, or package-only when HF settings are not configured |

For any failed run:

- Open the failed job.
- Capture the failing step name.
- Record the first relevant error block.
- Apply the smallest repo or workflow fix.
- Re-run the workflow from GitHub.

## Validate HF Deploy

`hf_deploy.yml` is the only supported publication path for the Hugging Face demo. The HF demo is a derived build from GitHub and must not become a parallel source tree.

Expected behavior:

- `scripts/ci/package_hf.sh` creates the demo package.
- The workflow uploads the `hf-demo-dist` artifact.
- `scripts/deploy/publish_hf.sh` publishes only when `HF_TOKEN` and `AURION_HF_REPO_ID` are both configured.
- If either value is missing, publication is skipped without exposing secrets.

After a successful deploy:

1. Open the `hf_deploy.yml` run.
2. Confirm the package step completed.
3. Confirm the artifact was uploaded.
4. Confirm the publish step ran only when the secret and variable were present.
5. Open the configured Hugging Face Space URL from `AURION_HF_REPO_ID`.

## Remote-First Rule

- GitHub is the source of truth.
- Hugging Face is a derived deployment target.
- Local workspaces are auxiliary and must not publish parallel demos.
