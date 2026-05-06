"""
Aurion BIM Editor Command System
=================================

Command pattern implementation for parametric editor operations.
Provides undo/redo functionality and command history management.
"""

import os
import json
import copy
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime, timezone
from abc import ABC, abstractmethod

from pydantic import BaseModel, Field


class EditorCommand(ABC):
    """Abstract base class for editor commands"""

    def __init__(self, command_id: str = None):
        self.command_id = command_id or f"cmd_{datetime.now(timezone.utc).timestamp()}"
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.description = ""


    @abstractmethod
    def execute(self) -> bool:
        """Execute the command. Returns True if successful."""
        pass

    def redo(self) -> bool:
        return self.execute()

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "instance_id": self.instance_id,
            "new_position": self.new_position,
            "old_position": self.old_position
        })
        return data


class DeleteElementCommand(EditorCommand):
    """Command to delete an element"""

    def __init__(self, instance_id: str):
        super().__init__()
        self.instance_id = instance_id
        self.backup_instance: Optional[Dict[str, Any]] = None
        self.description = f"Delete element {instance_id}"

    def execute(self) -> bool:
        try:
            from .families import family_registry
            instance = family_registry.get_instance(self.instance_id)
            if not instance:
                return False

            # Backup the instance data
            self.backup_instance = family_registry.serialize_instance(self.instance_id)
            family_registry.delete_instance(self.instance_id)
            return True
        except Exception as e:
            print(f"Failed to delete element: {e}")
            return False

    def undo(self) -> bool:
        if not self.backup_instance:
            return False
        try:
            from .families import family_registry
            # Recreate the instance from backup
            instance_data = copy.deepcopy(self.backup_instance)
            instance = family_registry.instances[self.instance_id] = type('FamilyInstance', (), instance_data)()
            return True
        except Exception as e:
            print(f"Failed to undo delete element: {e}")
            return False

    def redo(self) -> bool:
        return self.execute()

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "instance_id": self.instance_id,
            "backup_instance": self.backup_instance
        })
        return data


class UpdateElementCommand(EditorCommand):
    """Command to update element parameters"""

    def __init__(self, instance_id: str, parameter_updates: Dict[str, Any]):
        super().__init__()
        self.instance_id = instance_id
        self.parameter_updates = parameter_updates
        self.old_parameters: Dict[str, Any] = {}
        self.description = f"Update element {instance_id} parameters"

    def execute(self) -> bool:
        try:
            from .families import family_registry
            instance = family_registry.get_instance(self.instance_id)
            if not instance:
                return False

            # Backup old parameters
            for param_name in self.parameter_updates.keys():
                self.old_parameters[param_name] = instance.parameters.get(param_name)

            # Apply updates
            for param_name, value in self.parameter_updates.items():
                instance.update_parameter(param_name, value)

            return True
        except Exception as e:
            print(f"Failed to update element: {e}")
            return False

    def undo(self) -> bool:
        try:
            from .families import family_registry
            instance = family_registry.get_instance(self.instance_id)
            if not instance:
                return False

            # Restore old parameters
            for param_name, old_value in self.old_parameters.items():
                instance.parameters[param_name] = old_value

            instance.updated_at = datetime.now(timezone.utc).isoformat()
            return True
        except Exception as e:
            print(f"Failed to undo update element: {e}")
            return False

    def redo(self) -> bool:
        return self.execute()

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "instance_id": self.instance_id,
            "parameter_updates": self.parameter_updates,
            "old_parameters": self.old_parameters
        })
        return data


class ApplyConstraintCommand(EditorCommand):
    """Command to apply geometric constraints"""

    def __init__(self, constraint_data: Dict[str, Any]):
        super().__init__()
        self.constraint_data = constraint_data
        self.constraint_id: Optional[str] = None
        self.description = f"Apply {constraint_data.get('type', 'unknown')} constraint"

    def execute(self) -> bool:
        try:
            from .constraints import ConstraintSolver
            solver = ConstraintSolver()
            self.constraint_id = solver.add_constraint(self.constraint_data)
            success = solver.solve()
            return success
        except Exception as e:
            print(f"Failed to apply constraint: {e}")
            return False

    def undo(self) -> bool:
        if not self.constraint_id:
            return False
        try:
            from .constraints import ConstraintSolver
            solver = ConstraintSolver()
            solver.remove_constraint(self.constraint_id)
            return True
        except Exception as e:
            print(f"Failed to undo constraint: {e}")
            return False

    def redo(self) -> bool:
        return self.execute()

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "constraint_data": self.constraint_data,
            "constraint_id": self.constraint_id
        })
        return data


class CommandHistory:
    """Manages command history for undo/redo operations"""

    def __init__(self, max_history: int = 100):
        self.history: List[EditorCommand] = []
        self.current_index: int = -1
        self.max_history = max_history

    def execute_command(self, command: EditorCommand) -> bool:
        """Execute a command and add it to history"""
        if command.execute():
            # Remove any commands after current index (for redo)
            self.history = self.history[:self.current_index + 1]

            # Add new command
            self.history.append(command)
            self.current_index += 1

            # Trim history if too long
            if len(self.history) > self.max_history:
                self.history.pop(0)
                self.current_index -= 1

            return True
        return False

    def undo(self) -> bool:
        """Undo the last command"""
        if self.current_index >= 0:
            command = self.history[self.current_index]
            if command.undo():
                self.current_index -= 1
                return True
        return False

    def redo(self) -> bool:
        """Redo the next command"""
        if self.current_index + 1 < len(self.history):
            self.current_index += 1
            command = self.history[self.current_index]
            return command.redo()
        return False

    def can_undo(self) -> bool:
        """Check if undo is available"""
        return self.current_index >= 0

    def can_redo(self) -> bool:
        """Check if redo is available"""
        return self.current_index + 1 < len(self.history)

    def get_history(self) -> List[Dict[str, Any]]:
        """Get command history as list of dictionaries"""
        return [cmd.to_dict() for cmd in self.history]

    def clear_history(self):
        """Clear command history"""
        self.history.clear()
        self.current_index = -1


# Global command history instance
command_history = CommandHistory()