from __future__ import annotations

import argparse
import datetime as dt
import os
import subprocess
from pathlib import Path


def _git(args: list[str]) -> str:
    try:
        return subprocess.check_output(["git", *args], text=True).strip()
    except Exception:
        return "unknown"


def _write_report(
    report: Path,
    environment: str,
    command: str,
    result: str,
    classification: str,
    next_step: str,
) -> None:
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    commit_sha = _git(["rev-parse", "HEAD"])
    branch = _git(["branch", "--show-current"])
    runner = os.environ.get("COLAB_GPU") or os.environ.get("CI") or "local_or_colab"

    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        "\n".join(
            [
                "# Aurion BIM Pipeline Report",
                "",
                f"- Data UTC: {now}",
                f"- Commit SHA: `{commit_sha}`",
                f"- Branch: `{branch}`",
                f"- Ambiente: {environment}",
                f"- Runner: {runner}",
                f"- Comando executado: `{command}`",
                f"- Resultado: {result}",
                f"- Classificacao: {classification}",
                f"- Proximos passos: {next_step}",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Write an Aurion BIM Markdown pipeline report.")
    parser.add_argument("--report", required=True)
    parser.add_argument("--environment", required=True)
    parser.add_argument("--command", required=True)
    parser.add_argument("--result", required=True)
    parser.add_argument("--classification", required=True)
    parser.add_argument("--next-step", required=True)
    args = parser.parse_args()

    _write_report(
        report=Path(args.report),
        environment=args.environment,
        command=args.command,
        result=args.result,
        classification=args.classification,
        next_step=args.next_step,
    )


if __name__ == "__main__":
    main()
