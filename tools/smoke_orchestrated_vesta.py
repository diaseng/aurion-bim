import argparse, json, time
import requests

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orchestrator", default="http://127.0.0.1:7005")
    args = ap.parse_args()

    base = args.orchestrator.rstrip("/")
    checks = []
    def check(name, fn):
        try:
            res = fn()
            checks.append({"ok": True, "msg": name, "extra": res})
        except Exception as e:
            checks.append({"ok": False, "msg": name, "extra": repr(e)})

    check("orchestrator /health", lambda: requests.get(base + "/health", timeout=5).json())
    check("vesta /health via proxy", lambda: requests.get(base + "/vesta/health", timeout=5).json())
    check("submit job via proxy", lambda: requests.post(base + "/vesta/jobs/submit", json={"family":"Door_SingleFlush","overrides":{"width":0.9}}, timeout=10).json())

    print(json.dumps({"orchestrator": base, "checks": checks}, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
