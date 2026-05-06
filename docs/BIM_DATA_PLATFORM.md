# BIM Data Platform Architecture

## Data Store
Centralizes project, revision, element, quantity, cost, and clash metrics. Enables storage, retrieval, and comparison of project analytics.

## Digital Twin
Represents the live state of a project/revision, including elements and metrics. Supports creation, update, and state retrieval for digital twin instances.

## Analytics Engine
Computes project and revision metrics (area, volume, wall density, door ratio, clash count) for real-time insights.

## Cost Analytics
Estimates project costs and compares budget between revisions, integrating with Saturno.

## Clash Analytics
Counts and groups clashes by discipline for coordination and risk analysis.

## Dashboard Data
Aggregates metrics, cost, and clash data for project dashboards.

## Workflow
1. Store and load metrics per revision
2. Create and update digital twin
3. Compute analytics and cost
4. Generate dashboard for project insights

## SAFE MODE
- No contract changes
- No absolute paths
- Use os.path.join
- Create directories with os.makedirs(..., exist_ok=True)
- No server start during pytest
- Tests run offline
