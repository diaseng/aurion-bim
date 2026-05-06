SPRINT: SAAS FOUNDATION + MULTI-TENANT + OBSERVABILITY + PIPELINE HARDENING

GOAL: Transform Aurion into a structured SaaS with authentication, tenants, observability, audit, and pipeline stability.

DELIVERABLES:
1. Authentication system (API key → tenant mapping)
2. Tenant isolation middleware
3. Audit logging system
4. Observability endpoints (/system/health, /system/metrics)
5. Standardized engine template
6. Comprehensive test suite
7. Quality gate automation
8. Documentation

ARCHITECTURE:
- apps/core/ (auth.py, tenants.py, audit.py, config.py)
- apps/middleware/ (tenant_middleware.py, request_context.py)
- Multi-tenant data layout: AURION_DATA_DIR/tenants/{tenant_id}/
- Backward compatibility maintained

VALIDATION:
- python -m compileall apps tools -q
- pytest -q
- No breaking changes to existing functionality