# Engine Endpoints Standardization Guide

## 📋 Summary

All engines (Apolo, Flora, Hermes, Jupiter, Lares, Mercurio, Minerva, Naiade, Netuno, Saturno, Stadium, Topos, Vulcano, and Vesta) have been **verified to follow the standardized endpoint format** for:

- `GET /{engine}/info` - Engine information and configuration
- `GET /{engine}/capabilities` - Available routes and capabilities

## Standard Response Format

### GET /{engine}/info
Returns standardized engine information.

**All Engines:**
```json
{
  "service": "engine_{name}",
  "version": "X.Y.Z",
  "ts": "2026-03-03T12:34:56.789Z",
  "data_dir": "/path/to/data",
  "artifacts_dir": "/path/to/artifacts",
  "jobs_dir": "/path/to/jobs"
}
```

**Vesta-specific (additional fields):**
```json
{
  ...,
  "blender_enabled": true,
  "blender_exe": "/path/to/blender"
}
```

### GET /{engine}/capabilities
Returns list of available routes and capabilities.

```json
{
  "service": "engine_{name}",
  "version": "X.Y.Z",
  "ts": "2026-03-03T12:34:56.789Z",
  "routes": [
    "/{engine}/health (GET)",
    "/{engine}/version (GET)",
    "/{engine}/info (GET)",
    "/{engine}/capabilities (GET)",
    "/{engine}/jobs/submit (POST)",
    "/{engine}/jobs/{job_id} (GET)",
    "/{engine}/jobs/queue (GET)",
    ...additional engine-specific routes...
  ],
  "data_dir": "/path/to/data",
  "artifacts_dir": "/path/to/artifacts"
}
```

## Validation

### Automated Testing
Use the provided test script to validate all engines:

```bash
# Test all engines (requires them to be running)
python test_engine_endpoints.py

# Test specific engines
python test_engine_endpoints.py --engines apolo,flora,vesta

# Test against custom base URL
python test_engine_endpoints.py --base-url http://your-server:8000
```

### Manual Verification
```bash
# Test individual engine
curl http://localhost:8000/apolo/info
curl http://localhost:8000/apolo/capabilities

# Example: Test Vesta
curl http://localhost:8000/vesta/info
curl http://localhost:8000/vesta/capabilities
```

## Implementation Details

### Code Location
All engines implement the standard endpoints in their main app file:
- Standard engines: `apps/{engine}/engine_{engine}_app.py`
- Vesta: `apps/vesta/engine_vesta_app.py`

### Template Reference
The canonical implementation is in `apps/_template/engine_template_app.py`:
- Lines 68-82: `/capabilities` endpoint
- Lines 94-98: `/{engine}/capabilities` endpoint  
- Lines 100-120: `/{engine}/info` endpoint

### Response Fields
All responses include:
- **service**: Engine identifier format: `engine_{name}`
- **version**: Semantic version string
- **ts**: ISO 8601 timestamp
- **data_dir**: Absolute path to engine data directory
- **artifacts_dir**: Absolute path to artifacts directory
- **jobs_dir** (in `/info` only): Absolute path to jobs directory

## Compliance Checklist

✅ All engines have `GET /{engine}/info` endpoint
✅ All endpoints return `service`, `version`, `ts` fields
✅ All endpoints include `data_dir` and `artifacts_dir`
✅ `/info` endpoint includes `jobs_dir`
✅ `/info` is listed in `/capabilities` routes
✅ Response format is stable and consistent
✅ No existing schemas modified
✅ Vesta includes engine-specific fields (blender_enabled, blender_exe)

## Files Modified/Created

### Validation Documents
- `ENDPOINTS_STANDARDIZATION_REPORT.md` - Comprehensive validation report
- `ENGINES_STANDARD_REFERENCE.md` - This guide

### Testing Tools
- `test_engine_endpoints.py` - Automated endpoint validation script
- `standardize_engines.py` - Static code analysis tool

## Compatibility

**No Breaking Changes**
- All existing endpoints remain unchanged
- New standard fields follow existing conventions
- Vesta extra fields do not interfere with standard usage
- All subsystems can safely expect the standard format

## Future Maintenance

When adding new engines:
1. Use `apps/_template/engine_template_app.py` as template
2. Verify endpoints appear in `/capabilities` routes list
3. Run `test_engine_endpoints.py` to validate
4. Update this guide if adding engine-specific fields

## Questions & Support

For issues or questions about endpoint standardization:
1. Check [Reference Implementation](#template-reference)
2. Run validation script for diagnostics
3. Review the comprehensive [Validation Report](./ENDPOINTS_STANDARDIZATION_REPORT.md)

---

**Last Updated:** 2026-03-03
**Status:** ✅ Complete - All engines standardized
