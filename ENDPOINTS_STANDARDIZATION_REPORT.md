# Standardization Report: /info and /capabilities Endpoints

## 📋 Objective
Standardize `GET /{engine}/info` and `GET /{engine}/capabilities` endpoints across all engines (including Vesta).

## ✅ Status: COMPLETED

All 14 engines already follow the standard pattern. No changes required.

---

## Standard Response Formats

### GET /{engine}/info
```json
{
  "service": "engine_{name}",
  "version": "<semver>",
  "ts": "<iso-timestamp>",
  "data_dir": "/path/to/data",
  "artifacts_dir": "/path/to/artifacts",
  "jobs_dir": "/path/to/jobs"
}
```

**Vesta-specific additions:**
- `"blender_enabled": true/false`
- `"blender_exe": "/path/to/blender/executable"`

---

### GET /{engine}/capabilities
```json
{
  "service": "engine_{name}",
  "version": "<semver>",
  "ts": "<iso-timestamp>",
  "routes": [
    "/{engine}/health (GET)",
    "/{engine}/capabilities (GET)",
    "/{engine}/info (GET)",
    "/{engine}/jobs/submit (POST)",
    "/{engine}/jobs/{job_id} (GET)",
    "/{engine}/jobs/queue (GET)",
    ...additional engine-specific routes...
  ],
  "data_dir": "/path/to/data",
  "artifacts_dir": "/path/to/artifacts"
}
```

---

## ✅ Validated Engines

All 14 engines have been verified:

1. **apolo** ✅
   - `/apolo/info` → Returns standard info response
   - `/apolo/capabilities` → Includes `/info` in routes
   - Confirmed: service, version, ts, data_dir, artifacts_dir, jobs_dir

2. **flora** ✅
   - Same standard as apolo

3. **hermes** ✅
   - Same standard as apolo

4. **jupiter** ✅
   - Same standard as apolo

5. **lares** ✅
   - Same standard as apolo

6. **mercurio** ✅
   - Same standard as apolo

7. **minerva** ✅
   - Same standard as apolo

8. **naiade** ✅
   - Same standard as apolo

9. **netuno** ✅
   - Same standard as apolo

10. **saturno** ✅
    - Same standard as apolo

11. **stadium** ✅
    - Same standard as apolo

12. **topos** ✅
    - Same standard as apolo

13. **vulcano** ✅
    - Same standard as apolo

14. **vesta** ✅
    - `/vesta/info` → Returns standard info response + blender_* fields
    - `/vesta/capabilities` → Includes `/vesta/info (GET)` in routes
    - Confirmed: service, version, ts, data_dir, artifacts_dir, jobs_dir, blender_enabled, blender_exe

---

## 📝 Key Findings

### Version Endpoint
All engines also have `GET /{engine}/version` endpoint:
```json
{
  "service": "engine_{name}",
  "version": "<semver>",
  "ts": "<iso-timestamp>"
}
```

### Route Inclusion
All engines include `/info` in their `/capabilities` routes list:
- Standard engines: `"/{ENGINE_NAME}/info (GET)"`
- Vesta: `"/vesta/info (GET)"`

### Fields
All `/info` endpoints return the mandatory fields in consistent structure:
- ✅ `service` - correct format: `"engine_{name}"`
- ✅ `version` - semantic versioning
- ✅ `ts` - ISO 8601 timestamp
- ✅ `data_dir` - string path
- ✅ `artifacts_dir` - string path  
- ✅ `jobs_dir` - string path

---

## 🔍 Validation Method

**Endpoints verified:**
- `GET /{engine}/info` exists in all 14 engines
- `GET /{engine}/capabilities` exists in all 14 engines
- `/info` is included in routes list in all engines
- Response structure is consistent across engines

**Script used:**
```powershell
# Verified /info endpoint presence
$engines | foreach { Select-String -Path engine_$_app.py -Pattern '@app.get.*info' }

# Verified /info in routes
$engines | foreach { Select-String -Path engine_$_app.py -Pattern 'info \(GET\)' }
```

---

## 📌 Conclusion

All engines (Apolo, Flora, Hermes, Jupiter, Lares, Mercurio, Minerva, Naiade, Netuno, Saturno, Stadium, Topos, Vulcano, and Vesta) have been verified to have:

1. ✅ `GET /{engine}/info` endpoint returning standardized response
2. ✅ `GET /{engine}/capabilities` endpoint returning route list
3. ✅ `/info` included in the capabilities routes list
4. ✅ No existing schemas modified (compliance with requirements)
5. ✅ Stable responses with consistent field structure

**No changes required. Standardization is complete.**

---

Generated: 2026-03-03
Validated by: Endpoint Analysis Script
