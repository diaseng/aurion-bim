# Aurion BIM Central Model Architecture

## Overview

The Aurion BIM Federation System implements a centralized model approach that enables seamless collaboration between multiple BIM disciplines (Architecture, Budget, IFC Import) while maintaining independent workflows.

## Core Components

### 1. Data Contracts (`apps/core/contracts.py`)

#### Project Management
- **Project**: Core project entity with metadata
- **Revision**: Version control for project changes
- **ProjectStatus**: Enum for project lifecycle states

#### Federation Model
- **CentralModel**: Unified model containing elements from all disciplines
- **Element**: Individual BIM element with discipline-specific data
- **DisciplineDelta**: Change set from a discipline
- **DeltaOperation**: Individual operation (upsert/delete) within a delta

#### API Contracts
- **FederationResult**: Response from federation operations
- **PublishRequest/LoadRequest**: Engine communication contracts

### 2. Project Management (`apps/core/project_model.py`)

#### ProjectManager Class
- `create_project()`: Initialize new project with metadata
- `get_project()`: Retrieve project by ID
- `list_projects()`: Get all projects
- `update_project()`: Modify project metadata
- `delete_project()`: Remove project

#### Data Persistence
- JSON-based storage in `AURION_DATA_DIR/projects/`
- Hierarchical structure: `projects/{project_id}/project.json`

### 3. Revision Control (`apps/core/revisions.py`)

#### RevisionManager Class
- `create_revision()`: Create new revision with description
- `get_revisions()`: List all revisions for a project
- `get_latest_revision()`: Get most recent revision
- `get_revision()`: Retrieve specific revision

#### Data Persistence
- JSON storage in `projects/{project_id}/revisions/`
- File: `revisions.json` for revision list
- Directory structure: `revisions/{revision_id}/`

### 4. Federation Engine (`apps/core/federation.py`)

#### FederationManager Class
- `initialize_central_model()`: Set up federation for disciplines
- `apply_discipline_delta()`: Merge changes from discipline
- `get_discipline_elements()`: Filter elements by discipline
- `get_last_discipline_delta()`: Get latest changes from discipline
- `export_ifc()`: Generate IFC file from central model

#### Delta Processing
- **Upsert Operations**: Add or update elements
- **Delete Operations**: Remove elements
- **Conflict Resolution**: Last-write-wins strategy
- **Validation**: Pydantic-based type checking

## API Endpoints

### Orchestrator API (`apps/orchestrator/orchestrator_app.py`)

#### Projects
- `POST /projects`: Create new project
- `GET /projects`: List all projects
- `GET /projects/{project_id}`: Get project details
- `PUT /projects/{project_id}`: Update project
- `DELETE /projects/{project_id}`: Delete project

#### Revisions
- `POST /projects/{project_id}/revisions`: Create revision
- `GET /projects/{project_id}/revisions`: List revisions
- `GET /projects/{project_id}/revisions/{revision_id}`: Get revision

#### Federation
- `POST /projects/{project_id}/revisions/{revision_id}/federation/load`: Load central model
- `POST /projects/{project_id}/revisions/{revision_id}/federation/publish`: Publish discipline changes
- `POST /projects/{project_id}/revisions/{revision_id}/federation/export-ifc`: Export IFC

### Engine APIs

#### Vesta (Architecture) - `apps/vesta/engine_vesta_app.py`
- `POST /federation/publish`: Publish architectural elements
- `GET /federation/load`: Load elements for Vesta

#### Saturno (Budget) - `apps/saturno/engine_saturno_app.py`
- `POST /federation/publish`: Publish budget data
- `GET /federation/load`: Load budget elements

#### Mercurio (IFC Import) - `apps/mercurio/engine_mercurio_app.py`
- `POST /federation/publish`: Publish IFC import data
- `GET /federation/load`: Load IFC elements

## Data Flow

### Publishing Workflow
1. Discipline engine collects changes
2. Engine converts to `DisciplineDelta` format
3. Delta sent to orchestrator `/federation/publish`
4. Orchestrator applies delta to central model
5. Central model updated with new/updated elements

### Loading Workflow
1. Discipline engine requests current state
2. Orchestrator filters central model by discipline
3. Filtered elements returned to engine
4. Engine updates local representation

### Independent Workflows
- Each discipline works independently
- Changes published asynchronously
- Central model maintains unified view
- No blocking between disciplines

## File Structure

```
AURION_DATA_DIR/
├── projects/
│   ├── {project_id}/
│   │   ├── project.json
│   │   └── revisions/
│   │       ├── revisions.json
│   │       └── {revision_id}/
│   │           ├── central_model.json
│   │           ├── deltas/
│   │           │   ├── vesta/
│   │           │   ├── saturno/
│   │           │   └── mercurio/
│   │           └── exports/
│   │               └── {timestamp}.ifc
```

## Testing

### Test Coverage
- `tests/test_projects_core.py`: Project management tests
- `tests/test_federation_delta_merge.py`: Federation operations
- `tests/test_multidiscipline_workflow.py`: Multi-discipline scenarios
- `tests/test_vesta_publish_load.py`: Vesta integration tests

### Quality Assurance
- `tools/smoke_federation_pipeline.py`: End-to-end validation
- `tools/quality_gate.py`: Comprehensive quality checks

## Integration Points

### Frontend Integration
- React components for project/revision management
- Federation status dashboard
- Discipline-specific views

### Existing Engines
- Vesta: Architectural modeling
- Saturno: Budget/cost management
- Mercurio: IFC import/export

### Future Extensions
- Additional disciplines (Structure, MEP, etc.)
- Advanced conflict resolution
- Real-time collaboration
- Version branching

## Key Design Principles

1. **Type Safety**: Pydantic contracts ensure data integrity
2. **Independent Workflows**: Disciplines work without blocking
3. **Centralized Truth**: Single source of truth for federated model
4. **Extensible Architecture**: Easy addition of new disciplines
5. **JSON Persistence**: Simple, reliable data storage
6. **API Consistency**: Standardized endpoints across engines