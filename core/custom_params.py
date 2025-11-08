# core/custom_params.py
from typing import Dict, Optional
from .param_types import Param
import copy
import json

class CustomParamRegistry:
    """
    Registry for user-created custom parameters.
    Stores Param objects and current runtime values.
    """

    def __init__(self):
        # name -> Param
        self._params: Dict[str, Param] = {}
        # name -> current value
        self._values: Dict[str, object] = {}

    def add_param(self, param: Param):
        name = param.name
        if name in self._params:
            raise ValueError(f"Parameter '{name}' already exists")
        self._params[name] = copy.deepcopy(param)
        # initialize current value with default (clamped)
        self._values[name] = self._params[name].clamp(param.default)

    def remove_param(self, name: str):
        if name in self._params:
            del self._params[name]
            del self._values[name]

    def has_param(self, name: str) -> bool:
        return name in self._params

    def get_param(self, name: str) -> Optional[Param]:
        return self._params.get(name)

    def get_value(self, name: str):
        return self._values.get(name)

    def set_value(self, name: str, value):
        if name not in self._params:
            raise KeyError(name)
        param = self._params[name]
        v = param.clamp(value)
        if not param.validate(v):
            # try convert for numeric types
            if param.type == "int":
                v = int(v)
            elif param.type == "float":
                v = float(v)
        self._values[name] = v

    def all_params(self):
        return list(self._params.values())

    def to_dict(self):
        return {
            "params": [p.to_dict() for p in self._params.values()],
            "values": self._values
        }

    def from_dict(self, d: dict):
        self._params.clear()
        self._values.clear()
        for p in d.get("params", []):
            # p is a dict from Param.to_dict()
            param = Param(
                name=p["name"],
                type=p["type"],
                min=p.get("min"),
                max=p.get("max"),
                default=p.get("default"),
                step=p.get("step", 1),
                label=p.get("label"),
                description=p.get("description", ""),
                choices=p.get("choices")
            )
            self._params[param.name] = param
            # set current value prefer values dict
            if d.get("values") and param.name in d["values"]:
                self._values[param.name] = d["values"][param.name]
            else:
                self._values[param.name] = param.default
