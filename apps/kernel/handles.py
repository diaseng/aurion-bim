"""
Aurion BIM Handle-Based Editing System
======================================

Interactive editing handles for parametric elements.
Provides visual grips for direct manipulation of element geometry.
"""

import os
import math
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum

from pydantic import BaseModel, Field


class HandleType(Enum):
    """Types of editing handles"""
    ENDPOINT = "endpoint"
    MIDPOINT = "midpoint"
    ROTATION = "rotation"
    SCALE = "scale"
    PARAMETER = "parameter"


class Handle(BaseModel):
    """Interactive editing handle"""
    handle_id: str
    handle_type: HandleType
    position: List[float]  # [x, y, z]
    element_id: str
    parameter_name: Optional[str] = None
    axis: Optional[str] = None  # "x", "y", "z" for directional handles
    size: float = 0.1  # Handle visual size
    color: List[float] = Field(default_factory=lambda: [1.0, 1.0, 0.0])  # RGB color
    visible: bool = True

    def move_to(self, new_position: List[float]) -> Dict[str, Any]:
        """Calculate parameter updates from handle movement"""
        # This will be implemented based on element type and handle type
        return {}


class EndpointHandle(Handle):
    """Handle for element endpoints (walls, beams, etc.)"""

    def __init__(self, handle_id: str, position: List[float], element_id: str, axis: str):
        super().__init__(
            handle_id=handle_id,
            handle_type=HandleType.ENDPOINT,
            position=position,
            element_id=element_id,
            axis=axis,
            color=[0.0, 1.0, 0.0]  # Green
        )

    def move_to(self, new_position: List[float]) -> Dict[str, Any]:
        """Update element parameter based on endpoint movement"""
        from .families import family_registry
        instance = family_registry.get_instance(self.element_id)
        if not instance:
            return {}

        # Calculate new length based on handle movement
        current_pos = instance.placement.get("position", [0, 0, 0])
        delta = [
            new_position[0] - current_pos[0],
            new_position[1] - current_pos[1],
            new_position[2] - current_pos[2]
        ]

        updates = {}
        if self.axis == "x":
            updates["length"] = abs(delta[0])
        elif self.axis == "y":
            updates["height"] = abs(delta[1])
        elif self.axis == "z":
            updates["length"] = abs(delta[2])

        return updates


class MidpointHandle(Handle):
    """Handle for element midpoints"""

    def __init__(self, handle_id: str, position: List[float], element_id: str):
        super().__init__(
            handle_id=handle_id,
            handle_type=HandleType.MIDPOINT,
            position=position,
            element_id=element_id,
            color=[1.0, 0.0, 0.0]  # Red
        )

    def move_to(self, new_position: List[float]) -> Dict[str, Any]:
        """Move element by dragging midpoint"""
        return {"placement": {"position": new_position}}


class RotationHandle(Handle):
    """Handle for element rotation"""

    def __init__(self, handle_id: str, position: List[float], element_id: str, axis: str):
        super().__init__(
            handle_id=handle_id,
            handle_type=HandleType.ROTATION,
            position=position,
            element_id=element_id,
            axis=axis,
            color=[0.0, 0.0, 1.0]  # Blue
        )

    def move_to(self, new_position: List[float]) -> Dict[str, Any]:
        """Calculate rotation from handle movement"""
        from .families import family_registry
        instance = family_registry.get_instance(self.element_id)
        if not instance:
            return {}

        # Calculate rotation angle based on handle movement
        current_rotation = instance.placement.get("rotation", [0, 0, 0])

        # Simple rotation calculation - in practice this would be more complex
        if self.axis == "z":
            # Calculate angle from center
            center = instance.placement.get("position", [0, 0, 0])
            dx = new_position[0] - center[0]
            dy = new_position[1] - center[1]
            angle = math.atan2(dy, dx)
            current_rotation[2] = angle

        return {"placement": {"rotation": current_rotation}}


class ParameterHandle(Handle):
    """Handle for direct parameter editing"""

    def __init__(self, handle_id: str, position: List[float], element_id: str, parameter_name: str):
        super().__init__(
            handle_id=handle_id,
            handle_type=HandleType.PARAMETER,
            position=position,
            element_id=element_id,
            parameter_name=parameter_name,
            color=[1.0, 0.5, 0.0]  # Orange
        )

    def move_to(self, new_position: List[float]) -> Dict[str, Any]:
        """Update parameter based on handle position"""
        # Map position to parameter value
        # This is a simplified implementation
        value = new_position[1]  # Use Y coordinate as parameter value
        return {self.parameter_name: max(0.1, value)}  # Minimum value of 0.1


def get_element_handles(element_id: str) -> List[Handle]:
    """
    Get all editing handles for an element based on its type and parameters
    """
    from .families import family_registry
    instance = family_registry.get_instance(element_id)
    if not instance:
        return []

    family = family_registry.get_family(instance.family_id)
    if not family:
        return []

    handles = []
    position = instance.placement.get("position", [0, 0, 0])

    # Generate handles based on element type
    if family.element_type in ["wall", "beam"]:
        # Endpoint handles for linear elements
        length = instance.parameters.get("length", 5.0)
        height = instance.parameters.get("height", 3.0)

        # Start endpoint
        handles.append(EndpointHandle(
            handle_id=f"{element_id}_start",
            position=[position[0], position[1], position[2]],
            element_id=element_id,
            axis="x"
        ))

        # End endpoint
        handles.append(EndpointHandle(
            handle_id=f"{element_id}_end",
            position=[position[0] + length, position[1] + height, position[2]],
            element_id=element_id,
            axis="x"
        ))

        # Midpoint handle
        handles.append(MidpointHandle(
            handle_id=f"{element_id}_mid",
            position=[position[0] + length/2, position[1] + height/2, position[2]],
            element_id=element_id
        ))

    elif family.element_type == "column":
        # Column handles
        height = instance.parameters.get("height", 3.0)

        # Top endpoint
        handles.append(EndpointHandle(
            handle_id=f"{element_id}_top",
            position=[position[0], position[1] + height, position[2]],
            element_id=element_id,
            axis="y"
        ))

        # Midpoint
        handles.append(MidpointHandle(
            handle_id=f"{element_id}_mid",
            position=[position[0], position[1] + height/2, position[2]],
            element_id=element_id
        ))

    elif family.element_type in ["door", "window"]:
        # Opening handles
        width = instance.parameters.get("width", 1.0)
        height = instance.parameters.get("height", 2.0)

        # Corner handles
        handles.append(EndpointHandle(
            handle_id=f"{element_id}_corner1",
            position=[position[0], position[1], position[2]],
            element_id=element_id,
            axis="x"
        ))

        handles.append(EndpointHandle(
            handle_id=f"{element_id}_corner2",
            position=[position[0] + width, position[1] + height, position[2]],
            element_id=element_id,
            axis="x"
        ))

    # Rotation handle (common to all elements)
    handles.append(RotationHandle(
        handle_id=f"{element_id}_rotation",
        position=[position[0], position[1] + 0.5, position[2]],  # Slightly above element
        element_id=element_id,
        axis="z"
    ))

    # Parameter handles for key parameters
    param_handles = []
    if "length" in instance.parameters:
        param_handles.append(("length", [position[0] + instance.parameters["length"]/2, position[1] + 0.2, position[2]]))
    if "height" in instance.parameters:
        param_handles.append(("height", [position[0] - 0.2, position[1] + instance.parameters["height"]/2, position[2]]))
    if "width" in instance.parameters:
        param_handles.append(("width", [position[0] + instance.parameters["width"]/2, position[1] - 0.2, position[2]]))

    for param_name, pos in param_handles:
        handles.append(ParameterHandle(
            handle_id=f"{element_id}_{param_name}",
            position=pos,
            element_id=element_id,
            parameter_name=param_name
        ))

    return handles


def move_handle(handle_id: str, new_position: List[float]) -> bool:
    """
    Move a handle and update the corresponding element

    Returns True if the operation was successful
    """
    # Handle parameter updates
    import os

    class Handle:
        def __init__(self, handle_type, element_id, position):
            self.handle_type = handle_type
            self.element_id = element_id
            self.position = position

    class EndpointHandle(Handle):
        def __init__(self, element_id, position):
            super().__init__('endpoint', element_id, position)

    class MidpointHandle(Handle):
        def __init__(self, element_id, position):
            super().__init__('midpoint', element_id, position)

    class RotationHandle(Handle):
        def __init__(self, element_id, position):
            super().__init__('rotation', element_id, position)


def get_element_handles(element_id: str) -> List[Handle]:
    """Get editing handles for a specific element"""
    from .families import family_registry

    element = family_registry.get_instance(element_id)
    if not element:
        return []

    handles = []
    # Example: endpoint and midpoint for wall
    if element.family_id == 'basic_wall':
        handles.append(EndpointHandle(element.id, element.placement.get('start', {})))
        handles.append(EndpointHandle(element.id, element.placement.get('end', {})))
        handles.append(MidpointHandle(element.id, element.placement.get('mid', {})))
    # Add more handle logic for other families
    return handles


def move_handle(handle: Handle, new_position: List[float]) -> bool:
    """Move a handle to a new position and update the element"""
    try:
        element = registry.instances[handle.element_id]
        # Update element params based on handle type
        if handle.handle_type == 'endpoint':
            if 'start' in handle.position:
                element.placement['start'] = new_position
            elif 'end' in handle.position:
                element.placement['end'] = new_position
        elif handle.handle_type == 'midpoint':
            element.placement['mid'] = new_position
        elif handle.handle_type == 'rotation':
            element.params['rotation'] = new_position.get('angle', 0)
        # Solve constraints, recompute geometry, update central_model (stub)
        # ...existing code...
        from .live_quantities import update_quantities_after_edit
        update_quantities_after_edit(handle.element_id)

        return True

    except Exception as e:
        print(f"Failed to move handle: {e}")
        return False


def get_all_handles() -> List[Handle]:
    """Get all handles for all elements in the scene"""
    from .families import family_registry

    all_handles = []
    for instance_id in family_registry.instances.keys():
        handles = get_element_handles(instance_id)
        all_handles.extend(handles)

    return all_handles