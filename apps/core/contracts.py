"""
Aurion BIM Core Contracts

Central contracts for federated project model, revisions, and discipline deltas.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union
from pydantic import BaseModel, Field


# =============================================================================
# PROJECT CONTRACTS
# =============================================================================

class Project(BaseModel):
    """Project metadata."""
    project_id: str = Field(..., description="Unique project identifier")
    name: str = Field(..., description="Human-readable project name")
    description: Optional[str] = Field(None, description="Project description")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional project metadata")
    created_at: str = Field(..., description="ISO datetime when project was created")
    updated_at: str = Field(..., description="ISO datetime when project was last updated")
    status: str = Field("created", description="Project lifecycle status")
    active_revision: str = Field(..., description="Current active revision ID")
    disciplines: List[str] = Field(default_factory=list, description="Active disciplines in project")


class Revision(BaseModel):
    """Revision metadata."""
    revision_id: str = Field(..., description="Revision identifier (e.g., 'r0001')")
    project_id: str = Field(..., description="Parent project ID")
    created_at: str = Field(..., description="ISO datetime when revision was created")
    created_by: Optional[str] = Field(None, description="User/engine that created revision")
    description: Optional[str] = Field(None, description="Revision description")
    parent_revision: Optional[str] = Field(None, description="Parent revision ID if branched")
    discipline: Optional[str] = Field(None, description="Primary discipline associated with the revision")
    timestamp: Optional[str] = Field(None, description="Canonical revision timestamp alias")
    delta_payload: Dict[str, Any] = Field(default_factory=dict, description="Discipline delta metadata")
    budget_snapshot: Optional[Dict[str, Any]] = Field(None, description="Budget snapshot persisted for Saturno")
    quantities: Dict[str, Any] = Field(default_factory=dict, description="Aggregated quantities associated with the revision")
    sinapi_refs: List[str] = Field(default_factory=list, description="SINAPI references used by the revision")
    total_cost: Optional[float] = Field(None, description="Aggregated total cost for budget revisions")


# =============================================================================
# CENTRAL MODEL CONTRACTS
# =============================================================================

class CentralModel(BaseModel):
    """Federated central model containing all disciplines."""
    project_id: str = Field(..., description="Project identifier")
    revision_id: str = Field(..., description="Revision identifier")
    schema_version: str = Field("1", description="Schema version for compatibility")
    disciplines: List[str] = Field(default_factory=list, description="Active disciplines")

    # Spatial structure
    levels: List[Level] = Field(default_factory=list, description="Building levels/storeys")
    grids: List[Grid] = Field(default_factory=list, description="Grid system")
    phases: List[Phase] = Field(default_factory=list, description="Project phases")

    # Elements by discipline
    elements: List[Element] = Field(default_factory=list, description="All BIM elements")

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    created_at: str = Field(..., description="ISO datetime when model was created")
    updated_at: str = Field(..., description="ISO datetime when model was last updated")


class Level(BaseModel):
    """Building level/storey."""
    id: str = Field(..., description="Level identifier")
    name: str = Field(..., description="Level name")
    elevation: float = Field(..., description="Level elevation in meters")
    height: Optional[float] = Field(None, description="Level height in meters")


class Grid(BaseModel):
    """Grid line."""
    id: str = Field(..., description="Grid identifier")
    name: str = Field(..., description="Grid name")
    axis: str = Field(..., description="Grid axis (X or Y)")
    position: float = Field(..., description="Grid position")
    extent: Tuple[float, float] = Field(..., description="Grid line extent (min, max)")


class Phase(BaseModel):
    """Project phase."""
    id: str = Field(..., description="Phase identifier")
    name: str = Field(..., description="Phase name")
    description: Optional[str] = Field(None, description="Phase description")


class Element(BaseModel):
    """BIM element in central model."""
    id: str = Field(..., description="Unique element identifier")
    discipline: str = Field(..., description="Owning discipline")
    element_type: str = Field(..., description="Element type (wall, door, etc.)")
    ifc_class: str = Field(..., description="IFC class (IfcWall, IfcDoor, etc.)")
    shared_element_id: Optional[str] = Field(None, description="Stable shared element identifier across discipline engines")
    source_element_id: Optional[str] = Field(None, description="Original source identifier from the authoring engine")

    # Parameters
    params: Dict[str, Any] = Field(default_factory=dict, description="Element parameters")

    # Geometry reference
    geometry_ref: Optional[Dict[str, Any]] = Field(None, description="Geometry reference data")
    bbox: Optional[Dict[str, float]] = Field(None, description="Axis-aligned bounding box for coordination and viewer unification")

    # SINAPI integration
    sinapi_code: Optional[str] = Field(None, description="SINAPI code for quantities")
    lod_level: Optional[str] = Field(None, description="Declared LOD level for the element")

    # Spatial relationships
    level_id: Optional[str] = Field(None, description="Associated level ID")
    phase_id: Optional[str] = Field(None, description="Associated phase ID")
    related_element_ids: List[str] = Field(default_factory=list, description="Cross-discipline related elements")

    # Metadata
    created_at: str = Field(..., description="ISO datetime when element was created")
    updated_by: str = Field(..., description="Discipline/engine that created/updated")
    compliance_status: Optional[str] = Field(None, description="Compliance summary for the owning module")
    abnt_rules_applied: List[str] = Field(default_factory=list, description="ABNT rules applied to the element/module")
    iso_rules_applied: List[str] = Field(default_factory=list, description="ISO/IFC/COBie/LOD rules applied to the element/module")
    impact_on_cost: Optional[str] = Field(None, description="How the element influences cost")
    impact_on_documentation: Optional[str] = Field(None, description="How the element influences documentation")


# =============================================================================
# DISCIPLINE DELTA CONTRACTS
# =============================================================================

class DisciplineDelta(BaseModel):
    """Delta operations from a discipline."""
    discipline: str = Field(..., description="Discipline name")
    revision_id: str = Field(..., description="Target revision ID")
    operations: List[DeltaOperation] = Field(default_factory=list, description="Delta operations")
    created_at: str = Field(..., description="ISO datetime when delta was created")
    created_by: Optional[str] = Field(None, description="User/engine that created delta")
    timestamp: Optional[str] = Field(None, description="Canonical discipline delta timestamp alias")
    delta_payload: Dict[str, Any] = Field(default_factory=dict, description="Metadata payload associated with the delta")


class DeltaOperation(BaseModel):
    """Individual delta operation."""
    operation: str = Field(..., description="Operation type: 'upsert', 'delete', 'update'")
    element_id: str = Field(..., description="Target element ID")
    element: Optional[Element] = Field(None, description="Element data for upsert/update")
    params: Optional[Dict[str, Any]] = Field(None, description="Parameter updates for update")


# =============================================================================
# FEDERATION CONTRACTS
# =============================================================================

class FederationResult(BaseModel):
    """Result of federation operation."""
    success: bool = Field(..., description="Operation success")
    project_id: str = Field(..., description="Project identifier")
    revision_id: str = Field(..., description="Revision identifier")
    merged_elements: int = Field(..., description="Number of elements merged")
    conflicts: List[Dict[str, Any]] = Field(default_factory=list, description="Merge conflicts")
    errors: List[str] = Field(default_factory=list, description="Error messages")


class DisciplineLoadRequest(BaseModel):
    """Request to load discipline-specific data."""
    project_id: str = Field(..., description="Project identifier")
    revision_id: Optional[str] = Field(None, description="Specific revision (default: latest)")
    discipline: str = Field(..., description="Discipline to load")
    include_geometry: bool = Field(True, description="Include geometry data")


class DisciplineLoadResponse(BaseModel):
    """Response with discipline-specific data."""
    project_id: str = Field(..., description="Project identifier")
    revision_id: str = Field(..., description="Revision identifier")
    discipline: str = Field(..., description="Discipline loaded")
    central_model: CentralModel = Field(..., description="Filtered central model")
    discipline_elements: List[Element] = Field(default_factory=list, description="Discipline elements")
    last_delta: Optional[DisciplineDelta] = Field(None, description="Last delta from discipline")


class DisciplinePublishRequest(BaseModel):
    """Request to publish discipline delta."""
    project_id: str = Field(..., description="Project identifier")
    revision_id: Optional[str] = Field(None, description="Target revision (default: latest)")
    discipline: str = Field(..., description="Publishing discipline")
    delta: DisciplineDelta = Field(..., description="Delta to publish")


class DisciplinePublishResponse(BaseModel):
    """Response from discipline publish."""
    success: bool = Field(..., description="Publish success")
    project_id: str = Field(..., description="Project identifier")
    revision_id: str = Field(..., description="Revision identifier")
    discipline: str = Field(..., description="Publishing discipline")
    merged_elements: int = Field(..., description="Elements merged")
    errors: List[str] = Field(default_factory=list, description="Error messages")


class FederationDisciplineState(BaseModel):
    """Federation state summary for a single discipline."""
    discipline: str = Field(..., description="Discipline name")
    revision_id: str = Field(..., description="Revision identifier")
    element_count: int = Field(..., description="Number of elements currently visible for the discipline")
    last_delta: Optional[DisciplineDelta] = Field(None, description="Most recent discipline delta in the revision")
    layer_name: Optional[str] = Field(None, description="Human-readable layer name used by the combined viewer")
    shared_coordinates_ready: bool = Field(True, description="Whether the discipline participates in shared coordinates")
    compliance_status: Optional[str] = Field(None, description="Compliance summary for the discipline")


class ModuleComplianceSummary(BaseModel):
    """Compliance summary exposed by modules and federated surfaces."""
    module_id: str = Field(..., description="Normalized module identifier")
    compliance_status: str = Field(..., description="Compliance readiness state")
    abnt_rules_applied: List[str] = Field(default_factory=list, description="ABNT rules applied to the module")
    iso_rules_applied: List[str] = Field(default_factory=list, description="ISO rules applied to the module")
    impact_on_cost: str = Field(..., description="Compliance impact on cost")
    impact_on_documentation: str = Field(..., description="Compliance impact on documentation")
    guidance: List[str] = Field(default_factory=list, description="User-facing compliance guidance")
    affected_elements: List[str] = Field(default_factory=list, description="Primary affected elements")
    severity_profile: List[str] = Field(default_factory=list, description="Severity levels present in the module guidance")


class FederationLayer(BaseModel):
    """Viewer-facing layer summary for combined federation surfaces."""
    discipline: str = Field(..., description="Owning discipline")
    layer_name: str = Field(..., description="Viewer layer label")
    element_count: int = Field(..., description="Element count on the layer")
    visible_by_default: bool = Field(True, description="Whether the layer is visible by default")
    color_token: str = Field(..., description="Suggested color token for combined viewer rendering")
    element_ids: List[str] = Field(default_factory=list, description="Element identifiers present on the layer")
    compliance_status: Optional[str] = Field(None, description="Compliance status for the layer discipline")


class FederationSharedCoordinates(BaseModel):
    """Shared coordinate payload for federated BIM use."""
    coordinate_mode: str = Field("shared_project_base", description="Shared coordinates mode")
    origin: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], description="Origin XYZ in project coordinates")
    project_north_deg: float = Field(0.0, description="Project north angle")
    true_north_deg: float = Field(0.0, description="True north angle")
    reference_revision_id: Optional[str] = Field(None, description="Reference revision used to derive coordinates")
    status: str = Field("ready", description="Shared coordinate status")


class FederationClashSummary(BaseModel):
    """Clash summary for federated coordination."""
    revision_id: str = Field(..., description="Revision identifier")
    run_available: bool = Field(True, description="Whether clash detection is available")
    compared_pairs: List[str] = Field(default_factory=list, description="Discipline pairs compared in coordination")
    total_clashes: int = Field(0, description="Total clash count")
    open_clashes: int = Field(0, description="Open clash count")
    resolved_clashes: int = Field(0, description="Resolved clash count")
    warnings: List[str] = Field(default_factory=list, description="Coordination warnings")
    last_run_at: Optional[str] = Field(None, description="Last clash run timestamp")


class FederationSurfaceResponse(BaseModel):
    """Unified federation payload used by the product surface."""
    project_id: str = Field(..., description="Project identifier")
    revision_id: str = Field(..., description="Latest revision identifier")
    central_model: CentralModel = Field(..., description="Full federated central model")
    disciplines: List[str] = Field(default_factory=list, description="Disciplines available in the revision")
    merged_elements: int = Field(..., description="Total number of elements in the federated view")
    discipline_states: List[FederationDisciplineState] = Field(default_factory=list, description="Per-discipline federation state")
    layers: List[FederationLayer] = Field(default_factory=list, description="Combined viewer layers for the federated model")
    linked_models: List[Dict[str, Any]] = Field(default_factory=list, description="Linked IFC models imported for federation review")
    shared_coordinates: FederationSharedCoordinates = Field(..., description="Shared coordinate summary for the federation")
    clash_detection: FederationClashSummary = Field(..., description="Clash summary for the federation")
    compliance_by_module: Dict[str, ModuleComplianceSummary] = Field(default_factory=dict, description="Compliance payload by module")


# =============================================================================
# IFC EXPORT CONTRACTS
# =============================================================================

class IFCExportRequest(BaseModel):
    """Request to export IFC from central model."""
    project_id: str = Field(..., description="Project identifier")
    revision_id: Optional[str] = Field(None, description="Revision to export (default: latest)")
    disciplines: Optional[List[str]] = Field(None, description="Disciplines to include (default: all)")
    include_geometry: bool = Field(True, description="Include geometry in IFC")
    schema_version: str = Field("IFC4", description="IFC schema version")


class IFCExportResponse(BaseModel):
    """Response from IFC export."""
    success: bool = Field(..., description="Export success")
    project_id: str = Field(..., description="Project identifier")
    revision_id: str = Field(..., description="Revision exported")
    ifc_path: Optional[str] = Field(None, description="Path to exported IFC file")
    elements_exported: int = Field(..., description="Number of elements exported")
    errors: List[str] = Field(default_factory=list, description="Error messages")


CentralModel.model_rebuild()
