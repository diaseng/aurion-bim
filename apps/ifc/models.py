from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class IFCImportRequest(BaseModel):
    filename: Optional[str] = None
    ifc_content: Optional[str] = None
    source_path: Optional[str] = None
    import_name: Optional[str] = None
    merge_mode: str = "append"


class IFCFederationImportItem(IFCImportRequest):
    model_name: Optional[str] = None
    discipline_hint: Optional[str] = None
    coordinate_system: str = "shared_project_base"


class IFCFederationImportRequest(BaseModel):
    project_id: str
    revision_id: str
    imports: List[IFCFederationImportItem] = Field(default_factory=list)
    requested_by: Optional[str] = None


class IFCLinkedModelSummary(BaseModel):
    project_id: str
    revision_id: str
    import_id: str
    filename: str
    model_name: Optional[str] = None
    discipline_hint: Optional[str] = None
    dominant_discipline: Optional[str] = None
    preserve_discipline_separation: bool = True
    coordinate_system: str = "shared_project_base"
    entity_counts: Dict[str, int] = Field(default_factory=dict)
    discipline_counts: Dict[str, int] = Field(default_factory=dict)
    imported_at: str
    ifc_path: str
    manifest_path: str


class IFCClashReviewRequest(BaseModel):
    project_id: str
    revision_id: Optional[str] = None
    requested_by: Optional[str] = None
    rerun_detection: bool = False


class IFCFederationSyncRequest(BaseModel):
    project_id: str
    revision_id: Optional[str] = None
    requested_by: Optional[str] = None
    target_disciplines: List[str] = Field(default_factory=lambda: ["vesta", "structural", "electrical", "hydraulic"])


class IFCClashReviewEntry(BaseModel):
    clash_id: str
    source_discipline: str
    target_discipline: str
    source_element_id: str
    target_element_id: str
    severity: str
    status: str
    classification: str
    overlap_volume: float = 0.0
    overlap_ratio: float = 0.0
    message: Optional[str] = None


class IFCClashReport(BaseModel):
    project_id: str
    revision_id: str
    generated_at: str
    compared_pairs: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    summary: Dict[str, int] = Field(default_factory=dict)
    clashes: List[IFCClashReviewEntry] = Field(default_factory=list)


class IFCImportedElement(BaseModel):
    element_id: str
    entity_type: str
    discipline: str
    category: str
    label: Optional[str] = None
    position: List[float] = Field(default_factory=list)
    dimensions: Dict[str, float] = Field(default_factory=dict)
    catalog_item_id: Optional[str] = None


class IFCImportManifest(BaseModel):
    import_id: str
    project_id: str
    revision_id: str
    filename: str
    import_name: Optional[str] = None
    ifc_path: str
    manifest_path: str
    imported_at: str
    entity_counts: Dict[str, int] = Field(default_factory=dict)
    discipline_counts: Dict[str, int] = Field(default_factory=dict)
    source_types: List[str] = Field(default_factory=list)
    catalog_item_ids: List[str] = Field(default_factory=list)
    snapshot_ids: Dict[str, str] = Field(default_factory=dict)
    imported_elements: List[IFCImportedElement] = Field(default_factory=list)


for _model in (
    IFCImportRequest,
    IFCFederationImportItem,
    IFCFederationImportRequest,
    IFCImportedElement,
    IFCLinkedModelSummary,
    IFCClashReviewRequest,
    IFCFederationSyncRequest,
    IFCClashReviewEntry,
    IFCClashReport,
    IFCImportManifest,
):
    _model.model_rebuild()
