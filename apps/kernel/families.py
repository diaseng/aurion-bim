"""
Aurion BIM Family System
========================

Family-based parametric element system similar to Revit families.
Provides reusable parametric templates with inheritance and customization.
"""

import os
import json
import uuid
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime, timezone
import copy

from pydantic import BaseModel, Field, validator


@dataclass
class FamilyParameter:
    """Parameter definition for family templates"""
    name: str
    type: str
    default_value: Any
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    unit: Optional[str] = None
    description: Optional[str] = None


@dataclass
class FamilyDefinition:
    """Family template definition"""
    family_id: str
    category: str
    name: str
    description: str
    discipline: str
    element_type: str
    parameters: Dict[str, FamilyParameter]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "family_id": self.family_id,
            "category": self.category,
            "name": self.name,
            "description": self.description,
            "discipline": self.discipline,
            "element_type": self.element_type,
            "parameters": {k: v.__dict__ for k, v in self.parameters.items()}
        }


@dataclass
@dataclass
class FamilyInstance:
    """Instance of a family with specific parameters"""
    instance_id: str
    family_id: str
    name: str
    parameters: Dict[str, Any]
    placement: Dict[str, Any]
    constraints: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def update_parameter(self, param_name: str, value: Any):
        """Update a parameter value"""
        if param_name in self.parameters:
            self.parameters[param_name] = value
            self.updated_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "family_id": self.family_id,
            "name": self.name,
            "parameters": self.parameters,
            "placement": self.placement,
            "constraints": self.constraints,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class FamilyRegistry:
    """Registry for family definitions and instances"""

    def __init__(self):
        self.families: Dict[str, FamilyDefinition] = {}
        self.instances: Dict[str, FamilyInstance] = {}

        # Initialize with standard families
        self._load_standard_families()

    def _load_standard_families(self):
        """Load standard family definitions"""
        standard_families = [
            # Walls
            {
                "family_id": "basic_wall",
                "category": "architectural",
                "name": "Basic Wall",
                "description": "Standard parametric wall",
                "discipline": "vesta",
                "element_type": "wall",
                "parameters": {
                    "length": FamilyParameter(
                        name="length", type="float", default_value=5.0,
                        min_value=0.1, unit="m", description="Wall length"
                    ),
                    "height": FamilyParameter(
                        name="height", type="float", default_value=3.0,
                        min_value=1.0, unit="m", description="Wall height"
                    ),
                    "thickness": FamilyParameter(
                        name="thickness", type="float", default_value=0.15,
                        min_value=0.05, max_value=0.5, unit="m", description="Wall thickness"
                    )
                }
            },
            # Doors
            {
                "family_id": "basic_door",
                "category": "architectural",
                "name": "Basic Door",
                "description": "Standard parametric door",
                "discipline": "vesta",
                "element_type": "door",
                "parameters": {
                    "width": FamilyParameter(
                        name="width", type="float", default_value=0.8,
                        min_value=0.5, max_value=2.0, unit="m", description="Door width"
                    ),
                    "height": FamilyParameter(
                        name="height", type="float", default_value=2.1,
                        min_value=1.8, max_value=3.0, unit="m", description="Door height"
                    )
                }
            },
            # Windows
            {
                "family_id": "basic_window",
                "category": "architectural",
                "name": "Basic Window",
                "description": "Standard parametric window",
                "discipline": "vesta",
                "element_type": "window",
                "parameters": {
                    "width": FamilyParameter(
                        name="width", type="float", default_value=1.2,
                        min_value=0.3, max_value=3.0, unit="m", description="Window width"
                    ),
                    "height": FamilyParameter(
                        name="height", type="float", default_value=1.5,
                        min_value=0.3, max_value=2.5, unit="m", description="Window height"
                    ),
                    "sill_height": FamilyParameter(
                        name="sill_height", type="float", default_value=0.9,
                        min_value=0.3, unit="m", description="Sill height from floor"
                    )
                }
            },
            # Slabs
            {
                "family_id": "basic_slab",
                "category": "structural",
                "name": "Basic Slab",
                "description": "Standard parametric slab",
                "discipline": "vesta",
                "element_type": "slab",
                "parameters": {
                    "length": FamilyParameter(
                        name="length", type="float", default_value=5.0,
                        min_value=1.0, unit="m", description="Slab length"
                    ),
                    "width": FamilyParameter(
                        name="width", type="float", default_value=4.0,
                        min_value=1.0, unit="m", description="Slab width"
                    ),
                    "thickness": FamilyParameter(
                        name="thickness", type="float", default_value=0.12,
                        min_value=0.05, max_value=0.5, unit="m", description="Slab thickness"
                    )
                }
            },
            # Columns
            {
                "family_id": "basic_column",
                "category": "structural",
                "name": "Basic Column",
                "description": "Standard parametric column",
                "discipline": "vulcano",
                "element_type": "column",
                "parameters": {
                    "height": FamilyParameter(
                        name="height", type="float", default_value=3.0,
                        min_value=1.0, unit="m", description="Column height"
                    ),
                    "cross_section": FamilyParameter(
                        name="cross_section", type="string", default_value="rectangular",
                        description="Cross section type"
                    ),
                    "width": FamilyParameter(
                        name="width", type="float", default_value=0.3,
                        min_value=0.1, unit="m", description="Column width"
                    ),
                    "depth": FamilyParameter(
                        name="depth", type="float", default_value=0.3,
                        min_value=0.1, unit="m", description="Column depth"
                    )
                }
            },
            # Beams
            {
                "family_id": "basic_beam",
                "category": "structural",
                "name": "Basic Beam",
                "description": "Standard parametric beam",
                "discipline": "vulcano",
                "element_type": "beam",
                "parameters": {
                    "length": FamilyParameter(
                        name="length", type="float", default_value=5.0,
                        min_value=1.0, unit="m", description="Beam length"
                    ),
                    "width": FamilyParameter(
                        name="width", type="float", default_value=0.3,
                        min_value=0.1, unit="m", description="Beam width"
                    ),
                    "height": FamilyParameter(
                        name="height", type="float", default_value=0.6,
                        min_value=0.1, unit="m", description="Beam height"
                    )
                }
            }
        ]

        for family_data in standard_families:
            family = FamilyDefinition(**family_data)
            self.families[family.family_id] = family

    def register_family(self, family: FamilyDefinition):
        """Register a new family definition"""
        if family.family_id in self.families:
            raise ValueError(f"Family {family.family_id} already exists")
        self.families[family.family_id] = family

    def get_family(self, family_id: str) -> Optional[FamilyDefinition]:
        """Get a family definition by ID"""
        return self.families.get(family_id)

    def list_families(self, category: Optional[str] = None) -> List[FamilyDefinition]:
        """List all families, optionally filtered by category"""
        families = list(self.families.values())
        if category:
            families = [f for f in families if f.category == category]
        return families

    def create_instance(self, family_id: str, name: str = "", placement: Dict[str, Any] = None) -> FamilyInstance:
        """Create a new instance of a family"""
        family = self.get_family(family_id)
        if not family:
            raise ValueError(f"Family {family_id} not found")

        instance_id = f"{family_id}_{uuid.uuid4().hex[:8]}"

        # Initialize parameters with defaults
        parameters = {}
        for param_name, param_def in family.parameters.items():
            parameters[param_name] = param_def.default_value

        instance = FamilyInstance(
            instance_id=instance_id,
            family_id=family_id,
            name=name or f"{family.name} {len([i for i in self.instances.values() if i.family_id == family_id]) + 1}",
            parameters=parameters,
            placement=placement or {"position": [0, 0, 0], "rotation": [0, 0, 0]}
        )

        self.instances[instance_id] = instance
        return instance

    def get_instance(self, instance_id: str) -> Optional[FamilyInstance]:
        """Get an instance by ID"""
        return self.instances.get(instance_id)

    def update_instance(self, instance_id: str, updates: Dict[str, Any]):
        """Update an instance"""
        instance = self.get_instance(instance_id)
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")

        for key, value in updates.items():
            if key == "parameters":
                for param_name, param_value in value.items():
                    instance.update_parameter(param_name, param_value)
            elif hasattr(instance, key):
                setattr(instance, key, value)

        instance.updated_at = datetime.now(timezone.utc).isoformat()

    def delete_instance(self, instance_id: str):
        """Delete an instance"""
        if instance_id in self.instances:
            del self.instances[instance_id]

    def list_instances(self, family_id: Optional[str] = None) -> List[FamilyInstance]:
        """List all instances, optionally filtered by family"""
        instances = list(self.instances.values())
        if family_id:
            instances = [i for i in instances if i.family_id == family_id]
        return instances

    def serialize_instance(self, instance_id: str) -> Dict[str, Any]:
        """Serialize an instance to dictionary"""
        instance = self.get_instance(instance_id)
        if not instance:
            raise ValueError(f"Instance {instance_id} not found")

        return {
            "instance_id": instance.instance_id,
            "family_id": instance.family_id,
            "name": instance.name,
            "parameters": instance.parameters,
            "placement": instance.placement,
            "constraints": instance.constraints,
            "created_at": instance.created_at,
            "updated_at": instance.updated_at
        }


# Global registry instance
family_registry = FamilyRegistry()


def create_instance(family_id: str, name: str = "", placement: Dict[str, Any] = None) -> FamilyInstance:
    """Global function to create a family instance"""
    return family_registry.create_instance(family_id, name, placement)


def update_instance(instance_id: str, updates: Dict[str, Any]):
    """Global function to update a family instance"""
    family_registry.update_instance(instance_id, updates)


def serialize_family(family_id: str) -> Dict[str, Any]:
    """Global function to serialize a family"""
    return family_registry.serialize_family(family_id)