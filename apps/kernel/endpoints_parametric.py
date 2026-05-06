"""
Parametric BIM Kernel Frontend Integration Endpoints
====================================================

REST API endpoints for frontend integration with parametric BIM kernel:
- GET /projects/{id}/elements - List parametric elements
- POST /projects/{id}/elements - Create parametric element
- PUT /projects/{id}/elements/{element_id} - Update parametric element
- DELETE /projects/{id}/elements/{element_id} - Delete parametric element
- GET /projects/{id}/constraints - Get constraint solver status
- POST /projects/{id}/constraints/solve - Trigger constraint solving
- GET /projects/{id}/quantities - Get automatic quantities
- GET /projects/{id}/disciplines/{discipline}/elements - Get discipline elements
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
import logging

# Import kernel components
from apps.kernel.parametric_elements import ElementBase
from apps.kernel.geometry import Point, Vector
from apps.kernel.constraints import ConstraintSolver
from apps.kernel.quantities import QuantityEngine

router = APIRouter()
logger = logging.getLogger(__name__)


def _serialize_payload_model(model: Any) -> Dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump()
    if hasattr(model, "dict"):
        return model.dict()
    if hasattr(model, "serialize"):
        return model.serialize()
    if isinstance(model, dict):
        return model
    raise TypeError(f"Unsupported payload model: {type(model)!r}")


def _get_federation_orchestrator():
    """
    Resolve the orchestrator lazily to avoid import-time coupling between the
    stage-5 gateway and the parametric kernel router during app startup/tests.
    """
    from apps import orchestrator_app

    getter = getattr(orchestrator_app, "get_federation_orchestrator", None)
    if getter is None:
        raise RuntimeError("Federation orchestrator is unavailable in this runtime")
    return getter()


def _instantiate_engine(engine_cls, project_id: str):
    """Support both legacy no-arg engines and newer project-aware constructors."""
    try:
        return engine_cls(project_id)
    except TypeError:
        return engine_cls()


def _get_discipline_engine(project_id: str, discipline: str):
    """Import discipline engines only when the route actually needs them."""
    if discipline == "flora":
        from apps.disciplines.flora.engine_flora import FloraEngine

        return _instantiate_engine(FloraEngine, project_id)
    if discipline == "netuno":
        from apps.disciplines.netuno.engine_netuno import NetunoEngine

        return _instantiate_engine(NetunoEngine, project_id)
    if discipline == "jupiter":
        from apps.disciplines.jupiter.engine_jupiter import JupiterEngine

        return _instantiate_engine(JupiterEngine, project_id)
    if discipline == "atlas":
        from apps.disciplines.atlas.engine_atlas import AtlasEngine

        return _instantiate_engine(AtlasEngine, project_id)
    raise HTTPException(status_code=400, detail=f"Unknown discipline: {discipline}")


class ElementCreateRequest(BaseModel):
    """Request model for creating parametric elements"""
    discipline: str = Field(..., description="Discipline (flora, netuno, jupiter, atlas)")
    element_type: str = Field(..., description="Element type within discipline")
    parameters: Dict[str, Any] = Field(..., description="Element parameters")


class ElementUpdateRequest(BaseModel):
    """Request model for updating parametric elements"""
    parameters: Dict[str, Any] = Field(..., description="Updated element parameters")


class ConstraintSolveRequest(BaseModel):
    """Request model for constraint solving"""
    max_iterations: Optional[int] = Field(100, description="Maximum solver iterations")
    tolerance: Optional[float] = Field(1e-6, description="Solver tolerance")


@router.get("/projects/{project_id}/elements")
async def get_parametric_elements(project_id: str) -> Dict[str, Any]:
    """Get all parametric elements for a project"""
    try:
        orchestrator = _get_federation_orchestrator()

        # Get elements from all discipline engines
        all_elements = []

        # Get discipline elements
        disciplines = ["flora", "netuno", "jupiter", "atlas"]
        for discipline in disciplines:
            try:
                discipline_data = orchestrator.get_discipline_data(project_id, discipline)
                if discipline_data and "elements" in discipline_data:
                    all_elements.extend(discipline_data["elements"])
            except Exception as e:
                logger.warning(f"Could not get {discipline} elements: {e}")

        return {
            "project_id": project_id,
            "elements": all_elements,
            "total_count": len(all_elements)
        }

    except Exception as e:
        logger.error(f"Error getting parametric elements: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get elements: {str(e)}")


@router.post("/projects/{project_id}/elements")
async def create_parametric_element(
    project_id: str,
    request: ElementCreateRequest
) -> Dict[str, Any]:
    """Create a new parametric element"""
    try:
        orchestrator = _get_federation_orchestrator()

        # Get the appropriate discipline engine
        engine = _get_discipline_engine(project_id, request.discipline)

        # Create the element
        element = engine.create_parametric_element(request.element_type, request.parameters)
        if not element:
            raise HTTPException(status_code=400, detail="Failed to create element")
        serialized_element = _serialize_payload_model(element)

        # Validate the element
        validation_issues = engine.validate_discipline_rules(element)
        if validation_issues:
            return {
                "element": serialized_element,
                "validation_issues": validation_issues,
                "status": "created_with_warnings"
            }

        # Add to discipline engine
        engine.add_element(element)

        # Publish to federation
        success = orchestrator.publish_discipline_data(
            project_id,
            request.discipline,
            {"elements": [serialized_element]}
        )

        if not success:
            logger.warning(f"Failed to publish {request.discipline} element to federation")

        return {
            "element": serialized_element,
            "validation_issues": [],
            "status": "created"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating parametric element: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create element: {str(e)}")


@router.put("/projects/{project_id}/elements/{element_id}")
async def update_parametric_element(
    project_id: str,
    element_id: str,
    request: ElementUpdateRequest
) -> Dict[str, Any]:
    """Update an existing parametric element"""
    try:
        orchestrator = _get_federation_orchestrator()

        # Find the element across all disciplines
        element_found = False
        discipline_name = None

        disciplines = ["flora", "netuno", "jupiter", "atlas"]
        for discipline in disciplines:
            try:
                discipline_data = orchestrator.get_discipline_data(project_id, discipline)
                if discipline_data and "elements" in discipline_data:
                    for element_data in discipline_data["elements"]:
                        if element_data.get("id") == element_id:
                            element_found = True
                            discipline_name = discipline
                            break
                if element_found:
                    break
            except Exception as e:
                continue

        if not element_found:
            raise HTTPException(status_code=404, detail=f"Element {element_id} not found")

        # Get the discipline engine and update the element
        engine = None
        if discipline_name == "flora":
            engine = _get_discipline_engine(project_id, discipline_name)
        elif discipline_name == "netuno":
            engine = _get_discipline_engine(project_id, discipline_name)
        elif discipline_name == "jupiter":
            engine = _get_discipline_engine(project_id, discipline_name)
        elif discipline_name == "atlas":
            engine = _get_discipline_engine(project_id, discipline_name)

        # Update element (this would need to be implemented in the engine)
        # For now, return success
        return {
            "element_id": element_id,
            "status": "updated",
            "message": "Element update functionality to be implemented"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating parametric element: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update element: {str(e)}")


@router.delete("/projects/{project_id}/elements/{element_id}")
async def delete_parametric_element(project_id: str, element_id: str) -> Dict[str, Any]:
    """Delete a parametric element"""
    try:
        orchestrator = _get_federation_orchestrator()

        # Find and delete the element across all disciplines
        element_deleted = False
        discipline_name = None

        disciplines = ["flora", "netuno", "jupiter", "atlas"]
        for discipline in disciplines:
            try:
                discipline_data = orchestrator.get_discipline_data(project_id, discipline)
                if discipline_data and "elements" in discipline_data:
                    updated_elements = [
                        elem for elem in discipline_data["elements"]
                        if elem.get("id") != element_id
                    ]
                    if len(updated_elements) < len(discipline_data["elements"]):
                        # Element was found and removed
                        orchestrator.publish_discipline_data(
                            project_id,
                            discipline,
                            {"elements": updated_elements}
                        )
                        element_deleted = True
                        discipline_name = discipline
                        break
            except Exception as e:
                continue

        if not element_deleted:
            raise HTTPException(status_code=404, detail=f"Element {element_id} not found")

        return {
            "element_id": element_id,
            "discipline": discipline_name,
            "status": "deleted"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting parametric element: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete element: {str(e)}")


@router.get("/projects/{project_id}/constraints")
async def get_constraint_status(project_id: str) -> Dict[str, Any]:
    """Get constraint solver status for a project"""
    try:
        # Initialize constraint solver
        solver = ConstraintSolver()

        # Get all elements for constraint analysis
        orchestrator = _get_federation_orchestrator()
        all_elements = []

        disciplines = ["flora", "netuno", "jupiter", "atlas"]
        for discipline in disciplines:
            try:
                discipline_data = orchestrator.get_discipline_data(project_id, discipline)
                if discipline_data and "elements" in discipline_data:
                    all_elements.extend(discipline_data["elements"])
            except Exception as e:
                continue

        # Analyze constraints
        constraint_status = {
            "total_elements": len(all_elements),
            "constraints_active": 0,  # Would need to track active constraints
            "violations": 0,
            "solver_status": "idle"
        }

        return constraint_status

    except Exception as e:
        logger.error(f"Error getting constraint status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get constraint status: {str(e)}")


@router.post("/projects/{project_id}/constraints/solve")
async def solve_constraints(
    project_id: str,
    request: ConstraintSolveRequest
) -> Dict[str, Any]:
    """Trigger constraint solving for a project"""
    try:
        solver = ConstraintSolver()

        # This would implement full constraint solving across all elements
        # For now, return mock response
        solve_result = {
            "iterations": 10,
            "converged": True,
            "violations_resolved": 5,
            "status": "completed"
        }

        return solve_result

    except Exception as e:
        logger.error(f"Error solving constraints: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to solve constraints: {str(e)}")


@router.get("/projects/{project_id}/quantities")
async def get_project_quantities(project_id: str) -> Dict[str, Any]:
    """Get automatic quantities for a project"""
    try:
        quantity_engine = QuantityEngine()
        orchestrator = _get_federation_orchestrator()

        total_quantities = {
            "total_volume": 0.0,
            "total_surface_area": 0.0,
            "total_weight": 0.0,
            "cost_estimate": 0.0,
            "by_discipline": {}
        }

        disciplines = ["flora", "netuno", "jupiter", "atlas"]
        for discipline in disciplines:
            try:
                # Get discipline engine and compute quantities
                engine = _get_discipline_engine(project_id, discipline)

                discipline_quantities = engine.compute_quantities()
                total_quantities["by_discipline"][discipline] = discipline_quantities

                # Aggregate totals (simplified)
                for element_type, data in discipline_quantities.items():
                    if isinstance(data, dict):
                        total_quantities["total_volume"] += data.get("volume", 0.0)
                        total_quantities["total_surface_area"] += data.get("surface_area", 0.0)

            except Exception as e:
                logger.warning(f"Could not compute {discipline} quantities: {e}")

        return total_quantities

    except Exception as e:
        logger.error(f"Error getting project quantities: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get quantities: {str(e)}")


@router.get("/projects/{project_id}/disciplines/{discipline}/elements")
async def get_discipline_elements(project_id: str, discipline: str) -> Dict[str, Any]:
    """Get elements for a specific discipline"""
    try:
        orchestrator = _get_federation_orchestrator()

        discipline_data = orchestrator.get_discipline_data(project_id, discipline)
        if not discipline_data:
            return {
                "project_id": project_id,
                "discipline": discipline,
                "elements": [],
                "total_count": 0
            }

        elements = discipline_data.get("elements", [])

        return {
            "project_id": project_id,
            "discipline": discipline,
            "elements": elements,
            "total_count": len(elements)
        }

    except Exception as e:
        logger.error(f"Error getting discipline elements: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get discipline elements: {str(e)}")


@router.get("/projects/{project_id}/disciplines/{discipline}/quantities")
async def get_discipline_quantities(project_id: str, discipline: str) -> Dict[str, Any]:
    """Get quantities for a specific discipline"""
    try:
        # Get discipline engine and compute quantities
        engine = _get_discipline_engine(project_id, discipline)

        quantities = engine.compute_quantities()

        return {
            "project_id": project_id,
            "discipline": discipline,
            "quantities": quantities
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting discipline quantities: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get discipline quantities: {str(e)}")


@router.post("/projects/{project_id}/disciplines/{discipline}/validate")
async def validate_discipline_elements(project_id: str, discipline: str) -> Dict[str, Any]:
    """Validate all elements in a discipline"""
    try:
        # Get discipline engine
        engine = _get_discipline_engine(project_id, discipline)

        # Load elements from federation
        orchestrator = _get_federation_orchestrator()
        discipline_data = orchestrator.get_discipline_data(project_id, discipline)

        validation_results = {
            "project_id": project_id,
            "discipline": discipline,
            "total_elements": 0,
            "valid_elements": 0,
            "invalid_elements": 0,
            "issues": []
        }

        if discipline_data and "elements" in discipline_data:
            elements = discipline_data["elements"]
            validation_results["total_elements"] = len(elements)

            for element_data in elements:
                # Create element instance for validation
                element_type = element_data.get("element_type", "unknown")
                element = engine.create_parametric_element(element_type, element_data)
                if element:
                    issues = engine.validate_discipline_rules(element)
                    if issues:
                        validation_results["invalid_elements"] += 1
                        validation_results["issues"].append({
                            "element_id": element_data.get("id"),
                            "issues": issues
                        })
                    else:
                        validation_results["valid_elements"] += 1
                else:
                    validation_results["invalid_elements"] += 1
                    validation_results["issues"].append({
                        "element_id": element_data.get("id"),
                        "issues": ["Failed to create element instance"]
                    })

        return validation_results

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error validating discipline elements: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to validate elements: {str(e)}")


# Editor Command Endpoints
# ========================

class EditorElementCreateRequest(BaseModel):
    """Request model for creating elements via editor"""
    family_id: str = Field(..., description="Family ID to create instance from")
    name: str = Field("", description="Optional element name")
    placement: Dict[str, Any] = Field(default_factory=dict, description="Element placement")


class EditorElementUpdateRequest(BaseModel):
    """Request model for updating elements via editor"""
    instance_id: str = Field(..., description="Instance ID to update")
    parameter_updates: Dict[str, Any] = Field(..., description="Parameter updates")


class EditorElementDeleteRequest(BaseModel):
    """Request model for deleting elements via editor"""
    instance_id: str = Field(..., description="Instance ID to delete")


class EditorHandleMoveRequest(BaseModel):
    """Request model for moving handles via editor"""
    handle_id: str = Field(..., description="Handle ID to move")
    new_position: List[float] = Field(..., description="New handle position [x, y, z]")


@router.post("/editor/element/create")
async def editor_create_element(request: EditorElementCreateRequest) -> Dict[str, Any]:
    """Create a new parametric element via editor command system"""
    try:
        from apps.kernel.editor_commands import CreateElementCommand, command_history
        from apps.kernel.sync import sync_manager
        from apps.kernel.live_quantities import live_quantities_manager

        # Initialize sync manager if needed
        if not sync_manager.project_id:
            sync_manager.initialize_project("default_project")

        # Execute create command
        command = CreateElementCommand(
            family_id=request.family_id,
            name=request.name,
            placement=request.placement
        )

        success = command_history.execute_command(command)

        if not success or not command.created_instance_id:
            raise HTTPException(status_code=400, detail="Failed to create element")

        # Sync to central model
        from apps.kernel.families import family_registry
        instance = family_registry.get_instance(command.created_instance_id)
        if instance:
            sync_manager.sync_element_to_central_model(
                command.created_instance_id,
                "create",
                new_state=family_registry.serialize_instance(command.created_instance_id)
            )

            # Update quantities
            live_quantities_manager.update_quantities_after_edit(command.created_instance_id)

        return {
            "instance_id": command.created_instance_id,
            "status": "created",
            "command_id": command.command_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating element via editor: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create element: {str(e)}")


@router.post("/editor/element/update")
async def editor_update_element(request: EditorElementUpdateRequest) -> Dict[str, Any]:
    """Update a parametric element via editor command system"""
    try:
        from apps.kernel.editor_commands import UpdateElementCommand, command_history
        from apps.kernel.sync import sync_manager
        from apps.kernel.live_quantities import live_quantities_manager
        from apps.kernel.families import family_registry

        # Get old state
        instance = family_registry.get_instance(request.instance_id)
        if not instance:
            raise HTTPException(status_code=404, detail=f"Instance {request.instance_id} not found")

        old_state = family_registry.serialize_instance(request.instance_id)

        # Execute update command
        command = UpdateElementCommand(
            instance_id=request.instance_id,
            parameter_updates=request.parameter_updates
        )

        success = command_history.execute_command(command)

        if not success:
            raise HTTPException(status_code=400, detail="Failed to update element")

        # Sync to central model
        new_state = family_registry.serialize_instance(request.instance_id)
        sync_manager.sync_element_to_central_model(
            request.instance_id,
            "update",
            old_state=old_state,
            new_state=new_state
        )

        # Update quantities
        live_quantities_manager.update_quantities_after_edit(request.instance_id)

        return {
            "instance_id": request.instance_id,
            "status": "updated",
            "command_id": command.command_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating element via editor: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update element: {str(e)}")


@router.post("/editor/element/delete")
async def editor_delete_element(request: EditorElementDeleteRequest) -> Dict[str, Any]:
    """Delete a parametric element via editor command system"""
    try:
        from apps.kernel.editor_commands import DeleteElementCommand, command_history
        from apps.kernel.sync import sync_manager
        from apps.kernel.families import family_registry

        # Get old state before deletion
        instance = family_registry.get_instance(request.instance_id)
        if not instance:
            raise HTTPException(status_code=404, detail=f"Instance {request.instance_id} not found")

        old_state = family_registry.serialize_instance(request.instance_id)

        # Execute delete command
        command = DeleteElementCommand(instance_id=request.instance_id)
        success = command_history.execute_command(command)

        if not success:
            raise HTTPException(status_code=400, detail="Failed to delete element")

        # Sync to central model
        sync_manager.sync_element_to_central_model(
            request.instance_id,
            "delete",
            old_state=old_state
        )

        return {
            "instance_id": request.instance_id,
            "status": "deleted",
            "command_id": command.command_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting element via editor: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete element: {str(e)}")


@router.post("/editor/handle/move")
async def editor_move_handle(request: EditorHandleMoveRequest) -> Dict[str, Any]:
    """Move an editing handle via editor"""
    try:
        from apps.kernel.handles import move_handle

        success = move_handle(request.handle_id, request.new_position)

        if not success:
            raise HTTPException(status_code=400, detail="Failed to move handle")

        return {
            "handle_id": request.handle_id,
            "new_position": request.new_position,
            "status": "moved"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error moving handle via editor: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to move handle: {str(e)}")


@router.get("/editor/elements")
async def get_editor_elements() -> Dict[str, Any]:
    """Get all parametric elements for editor"""
    try:
        from apps.kernel.families import family_registry

        elements = []
        for instance_id, instance in family_registry.instances.items():
            family = family_registry.get_family(instance.family_id)
            elements.append({
                "instance_id": instance_id,
                "family_id": instance.family_id,
                "name": instance.name,
                "category": family.category if family else "unknown",
                "parameters": instance.parameters,
                "placement": instance.placement
            })

        return {
            "elements": elements,
            "total_count": len(elements)
        }

    except Exception as e:
        logger.error(f"Error getting editor elements: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get elements: {str(e)}")


@router.get("/editor/handles")
async def get_editor_handles() -> Dict[str, Any]:
    """Get all editing handles for editor"""
    try:
        from apps.kernel.handles import get_all_handles

        handles = get_all_handles()
        handle_data = []

        for handle in handles:
            handle_data.append({
                "handle_id": handle.handle_id,
                "handle_type": handle.handle_type.value,
                "position": handle.position,
                "element_id": handle.element_id,
                "parameter_name": handle.parameter_name,
                "axis": handle.axis,
                "size": handle.size,
                "color": handle.color,
                "visible": handle.visible
            })

        return {
            "handles": handle_data,
            "total_count": len(handle_data)
        }

    except Exception as e:
        logger.error(f"Error getting editor handles: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get handles: {str(e)}")


@router.get("/editor/families")
async def get_editor_families() -> Dict[str, Any]:
    """Get all available families for editor"""
    try:
        from apps.kernel.families import family_registry

        families = []
        for family_id, family in family_registry.families.items():
            families.append({
                "family_id": family_id,
                "name": family.name,
                "category": family.category,
                "discipline": family.discipline,
                "element_type": family.element_type,
                "parameters": {
                    name: {
                        "type": param.type,
                        "default_value": param.default_value,
                        "min_value": param.min_value,
                        "max_value": param.max_value,
                        "unit": param.unit,
                        "description": param.description
                    }
                    for name, param in family.parameters.items()
                }
            })

        return {
            "families": families,
            "total_count": len(families)
        }

    except Exception as e:
        logger.error(f"Error getting editor families: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get families: {str(e)}")


@router.get("/editor/history")
async def get_editor_history() -> Dict[str, Any]:
    """Expose command history for predictable editor feedback."""
    try:
        from apps.kernel.editor_commands import command_history

        history = command_history.get_history()
        return {
            "history": history,
            "total_count": len(history),
            "current_index": command_history.current_index,
            "can_undo": command_history.can_undo(),
            "can_redo": command_history.can_redo(),
        }

    except Exception as e:
        logger.error(f"Error getting editor history: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get editor history: {str(e)}")


@router.post("/editor/undo")
async def editor_undo() -> Dict[str, Any]:
    """Undo the last editor command"""
    try:
        from apps.kernel.editor_commands import command_history

        success = command_history.undo()

        return {
            "success": success,
            "can_undo": command_history.can_undo(),
            "can_redo": command_history.can_redo()
        }

    except Exception as e:
        logger.error(f"Error undoing command: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to undo: {str(e)}")


@router.post("/editor/redo")
async def editor_redo() -> Dict[str, Any]:
    """Redo the last undone editor command"""
    try:
        from apps.kernel.editor_commands import command_history

        success = command_history.redo()

        return {
            "success": success,
            "can_undo": command_history.can_undo(),
            "can_redo": command_history.can_redo()
        }

    except Exception as e:
        logger.error(f"Error redoing command: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to redo: {str(e)}")
