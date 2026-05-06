"""
Aurion BIM Discipline Toolkit Base

Base classes and utilities for implementing BIM disciplines.
Provides standardized interface for discipline-specific operations.
"""

import os
import json
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path

from apps.core.contracts import CentralModel, Element, DisciplineDelta, DeltaOperation
from apps.core.federation import get_federation_manager
from apps.kernel.parametric_elements import ElementBase
from apps.kernel.quantities import QuantityEngine


class DisciplineEngine(ABC):
    """
    Base class for BIM discipline engines.

    Each discipline (Architecture, Structure, MEP, etc.) should inherit from this class
    and implement the required methods.
    """

    def __init__(self, discipline_name: str):
        self.discipline_name = discipline_name
        self.quantity_engine = QuantityEngine()
        self.parametric_elements: List[ElementBase] = []

    @abstractmethod
    def get_discipline_prefix(self) -> str:
        """
        Return the prefix used for element IDs in this discipline.

        Examples:
        - "W" for walls (Architecture)
        - "B" for beams (Structure)
        - "P" for pipes (MEP)
        """
        pass

    @abstractmethod
    def get_ifc_classes(self) -> List[str]:
        """
        Return the IFC classes handled by this discipline.

        Examples:
        - ["IfcWall", "IfcDoor", "IfcWindow"] for Architecture
        - ["IfcBeam", "IfcColumn"] for Structure
        """
        pass

    @abstractmethod
    def validate_elements(self, elements: List[ElementBase]) -> List[str]:
        """
        Validate discipline-specific rules for elements.

        Args:
            elements: List of parametric elements to validate

        Returns:
            List of validation error messages
        """
        pass

    def load_model(self, project_id: str, revision_id: str) -> CentralModel:
        """
        Load the central model and filter elements for this discipline.

        Args:
            project_id: Project identifier
            revision_id: Revision identifier

        Returns:
            CentralModel with discipline elements
        """
        manager = get_federation_manager(project_id, revision_id)
        central_model = manager.get_central_model()

        if not central_model:
            raise ValueError(f"Central model not found for project {project_id}, revision {revision_id}")

        # Filter elements for this discipline
        discipline_elements = [
            elem for elem in central_model.elements
            if elem.discipline == self.discipline_name
        ]

        # Convert to parametric elements if needed
        self.parametric_elements = self._convert_to_parametric(discipline_elements)

        return central_model

    def publish_delta(self, project_id: str, revision_id: str,
                     new_elements: List[ElementBase] = None,
                     updated_elements: List[ElementBase] = None,
                     deleted_element_ids: List[str] = None) -> bool:
        """
        Publish changes to the central model.

        Args:
            project_id: Project identifier
            revision_id: Revision identifier
            new_elements: Elements to add
            updated_elements: Elements to update
            deleted_element_ids: Element IDs to delete

        Returns:
            True if successful
        """
        manager = get_federation_manager(project_id, revision_id)

        operations = []

        # Add new elements
        if new_elements:
            for elem in new_elements:
                central_elem = self._convert_to_central(elem)
                operations.append(DeltaOperation(
                    operation="upsert",
                    element_id=elem.id,
                    element=central_elem
                ))

        # Update existing elements
        if updated_elements:
            for elem in updated_elements:
                central_elem = self._convert_to_central(elem)
                operations.append(DeltaOperation(
                    operation="upsert",
                    element_id=elem.id,
                    element=central_elem
                ))

        # Delete elements
        if deleted_element_ids:
            for elem_id in deleted_element_ids:
                operations.append(DeltaOperation(
                    operation="delete",
                    element_id=elem_id
                ))

        if not operations:
            return True  # Nothing to publish

        # Create and apply delta
        delta = DisciplineDelta(
            discipline=self.discipline_name,
            revision_id=revision_id,
            operations=operations,
            created_at="2024-01-01T00:00:00Z",  # Should be current timestamp
            created_by=self.discipline_name
        )

        result = manager.apply_discipline_delta(delta)

        if result.success:
            # Update local parametric elements
            self._update_local_elements(new_elements, updated_elements, deleted_element_ids)

        return result.success

    def compute_quantities(self) -> Dict[str, Any]:
        """
        Compute quantities for all elements in this discipline.

        Returns:
            Dictionary with quantity results
        """
        if not self.parametric_elements:
            return {}

        # Compute individual element quantities
        element_quantities = []
        for elem in self.parametric_elements:
            qty_result = self.quantity_engine.compute_element_quantities(elem)
            element_quantities.append({
                "element_id": qty_result.element_id,
                "type": qty_result.element_type,
                "quantities": qty_result.quantities,
                "cost": qty_result.total_cost
            })

        # Compute aggregated quantities
        project_quantities = self.quantity_engine.compute_project_quantities(self.parametric_elements)

        return {
            "element_quantities": element_quantities,
            "project_quantities": project_quantities.to_dict(),
            "discipline": self.discipline_name
        }

    def get_elements_by_type(self, element_type: str) -> List[ElementBase]:
        """
        Get all elements of a specific type.

        Args:
            element_type: Type of elements to retrieve

        Returns:
            List of parametric elements
        """
        return [
            elem for elem in self.parametric_elements
            if elem.__class__.__name__.replace("Parametric", "").lower() == element_type.lower()
        ]

    def create_element_id(self, element_type: str, counter: int = None) -> str:
        """
        Create a standardized element ID.

        Args:
            element_type: Type of element
            counter: Optional counter for uniqueness

        Returns:
            Element ID string
        """
        prefix = self.get_discipline_prefix()
        type_code = element_type.upper()[:2]

        if counter is not None:
            return f"{prefix}{type_code}{counter:03d}"
        else:
            # Generate based on existing elements
            existing = [e for e in self.parametric_elements
                       if e.__class__.__name__.replace("Parametric", "").lower() == element_type.lower()]
            counter = len(existing) + 1
            return f"{prefix}{type_code}{counter:03d}"

    def _convert_to_parametric(self, central_elements: List[Element]) -> List[ElementBase]:
        """
        Convert central model elements to parametric elements.

        This is a base implementation - disciplines should override for specific conversions.
        """
        # Default implementation - create basic parametric elements
        parametric_elements = []

        for elem in central_elements:
            if elem.discipline == self.discipline_name:
                # This would need specific implementation per discipline
                # For now, return empty list - disciplines should override
                pass

        return parametric_elements

    def _convert_to_central(self, parametric_element: ElementBase) -> Element:
        """
        Convert parametric element to central model element.

        Args:
            parametric_element: Parametric element to convert

        Returns:
            Central model element
        """
        return Element(
            id=parametric_element.id,
            discipline=self.discipline_name,
            element_type=parametric_element.__class__.__name__.replace("Parametric", "").lower(),
            ifc_class=parametric_element.ifc_class,
            params=(
                parametric_element.params.model_dump()
                if hasattr(parametric_element.params, 'model_dump')
                else parametric_element.params.dict() if hasattr(parametric_element.params, 'dict') else {}
            ),
            created_at=parametric_element.created_at,
            updated_at=parametric_element.updated_at
        )

    def _update_local_elements(self, new_elements: List[ElementBase] = None,
                             updated_elements: List[ElementBase] = None,
                             deleted_element_ids: List[str] = None):
        """
        Update local parametric elements list.

        Args:
            new_elements: Elements to add
            updated_elements: Elements to update
            deleted_element_ids: Element IDs to remove
        """
        # Remove deleted elements
        if deleted_element_ids:
            self.parametric_elements = [
                elem for elem in self.parametric_elements
                if elem.id not in deleted_element_ids
            ]

        # Update existing elements
        if updated_elements:
            for updated_elem in updated_elements:
                for i, existing_elem in enumerate(self.parametric_elements):
                    if existing_elem.id == updated_elem.id:
                        self.parametric_elements[i] = updated_elem
                        break

        # Add new elements
        if new_elements:
            self.parametric_elements.extend(new_elements)


class DisciplineRegistry:
    """Registry for managing discipline engines."""

    def __init__(self):
        self.disciplines: Dict[str, DisciplineEngine] = {}

    def register(self, discipline: DisciplineEngine):
        """Register a discipline engine."""
        self.disciplines[discipline.discipline_name] = discipline

    def get(self, discipline_name: str) -> Optional[DisciplineEngine]:
        """Get a discipline engine by name."""
        return self.disciplines.get(discipline_name)

    def list_disciplines(self) -> List[str]:
        """List all registered discipline names."""
        return list(self.disciplines.keys())

    def get_all_engines(self) -> List[DisciplineEngine]:
        """Get all registered discipline engines."""
        return list(self.disciplines.values())


# Global registry instance
discipline_registry = DisciplineRegistry()


def get_discipline_engine(discipline_name: str) -> Optional[DisciplineEngine]:
    """
    Get a discipline engine by name.

    Args:
        discipline_name: Name of the discipline

    Returns:
        DisciplineEngine instance or None
    """
    return discipline_registry.get(discipline_name)


def register_discipline(discipline: DisciplineEngine):
    """
    Register a discipline engine.

    Args:
        discipline: DisciplineEngine instance to register
    """
    discipline_registry.register(discipline)
