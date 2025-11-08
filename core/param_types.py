"""
core/param_types.py - Type-safe parameter metadata system
"""

from dataclasses import dataclass
from typing import Union, Literal, Any
from enum import Enum


ParamType = Literal["int", "float", "bool", "enum"]


@dataclass
class Param:
    """Structured parameter definition for OpenCV operations"""
    name: str
    type: ParamType
    min: Union[int, float, None] = None
    max: Union[int, float, None] = None
    default: Union[int, float, bool, str] = None
    step: Union[int, float] = 1
    label: str = None
    description: str = ""
    choices: list = None  # For enum types
    
    def __post_init__(self):
        if self.label is None:
            self.label = self.name.replace('_', ' ').title()
    
    def validate(self, value: Any) -> bool:
        """Validate if a value is within parameter constraints"""
        if self.type == "int":
            return isinstance(value, int) and (self.min is None or value >= self.min) and (self.max is None or value <= self.max)
        elif self.type == "float":
            return isinstance(value, (int, float)) and (self.min is None or value >= self.min) and (self.max is None or value <= self.max)
        elif self.type == "bool":
            return isinstance(value, bool)
        elif self.type == "enum":
            return value in self.choices if self.choices else True
        return False
    
    def clamp(self, value: Any) -> Any:
        """Clamp value to valid range"""
        if self.type in ("int", "float"):
            if self.min is not None:
                value = max(value, self.min)
            if self.max is not None:
                value = min(value, self.max)
        return value
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization"""
        return {
            "name": self.name,
            "type": self.type,
            "min": self.min,
            "max": self.max,
            "default": self.default,
            "step": self.step,
            "label": self.label,
            "description": self.description,
            "choices": self.choices
        }


@dataclass
class OperationDef:
    """Complete definition of an OpenCV operation"""
    name: str
    category: str
    params: list[Param]
    function: callable
    description: str = ""
    opencv_doc: str = ""  # Link to official OpenCV docs
    
    def get_param(self, param_name: str) -> Param:
        """Get parameter definition by name"""
        for p in self.params:
            if p.name == param_name:
                return p
        return None
    
    def get_default_params(self) -> dict:
        """Get dictionary of default parameter values"""
        return {p.name: p.default for p in self.params}
    
    def validate_params(self, params: dict) -> tuple[bool, str]:
        """Validate parameter dictionary"""
        for p in self.params:
            if p.name not in params:
                return False, f"Missing parameter: {p.name}"
            if not p.validate(params[p.name]):
                return False, f"Invalid value for {p.name}: {params[p.name]}"
        return True, "OK"