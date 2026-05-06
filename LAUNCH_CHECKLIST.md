# Aurion BIM v1.0.0 Launch Checklist

- [x] Canonical source chain reviewed before changes
- [x] Frontend dependencies installed and validated
- [x] `npx tsc --noEmit` passes
- [x] `npm run build` passes in `frontend/`
- [x] Backend startup script added
- [x] Frontend startup script added
- [x] Combined local run script added
- [x] Example projects added under `examples/`
- [x] Installation docs updated
- [x] Release notes added
- [x] Version file aligned to `Aurion BIM v1.0.0`
- [x] `python -m compileall apps tests tools -q`
- [x] `python tools/extract_fastapi_endpoints.py`
- [x] `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`
- [ ] Final manual smoke test with backend + frontend running together
- [ ] Packaging/distribution decision for RC handoff
