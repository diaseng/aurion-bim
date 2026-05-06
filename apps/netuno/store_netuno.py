import os
from pathlib import Path
import json

def _base_dir() -> Path:
    aurion = os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data"))
    return Path(aurion) / "netuno"


def jobs_dir():
    return _base_dir() / "jobs"


def queued_dir():
    return jobs_dir() / "queued"


def done_dir():
    return jobs_dir() / "done"


def failed_dir():
    return jobs_dir() / "failed"


def artifacts_dir():
    return _base_dir() / "artifacts"


def init_storage():
    d = _base_dir()
    for p in [queued_dir(), done_dir(), failed_dir(), artifacts_dir()]:
        p.mkdir(parents=True, exist_ok=True)


def write_job(job_id: str, job: dict, status: str = "queued") -> None:
    target = {
        "queued": queued_dir(),
        "done": done_dir(),
        "failed": failed_dir()
    }.get(status, queued_dir())
    path = target / f"{job_id}.json"
    path.write_text(json.dumps(job, indent=2), encoding="utf-8")


def read_job(job_id: str):
    for d, status in [(queued_dir(), "queued"), (done_dir(), "done"), (failed_dir(), "failed")]:
        p = d / f"{job_id}.json"
        if p.exists():
            return status, json.loads(p.read_text(encoding="utf-8"))
    return None
