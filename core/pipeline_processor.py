"""
core/pipeline_processor.py - Robust pipeline execution with error handling
"""

import copy
import hashlib
from typing import List, Dict, Tuple, Optional
import numpy as np
from datetime import datetime

from .opencv_operations import OPERATIONS


class ExecutionLog:
    """Log of pipeline execution for debugging"""
    
    def __init__(self):
        self.entries = []

    def log(self, step_index: int, step_name: str, status: str, message: str = ""):
        """Add log entry"""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "step_index": step_index,
            "step_name": step_name,
            "status": status,  # "success", "error", "skipped"
            "message": message
        }
        self.entries.append(entry)
    
    def get_errors(self) -> List[Dict]:
        """Get all error entries"""
        return [e for e in self.entries if e["status"] == "error"]
    
    def clear(self):
        """Clear log"""
        self.entries.clear()
    
    def __str__(self):
        """Format log as string"""
        lines = ["=== Pipeline Execution Log ==="]
        for entry in self.entries:
            lines.append(f"[{entry['timestamp']}] Step {entry['step_index']}: {entry['step_name']} - {entry['status']}")
            if entry['message']:
                lines.append(f"  → {entry['message']}")
        return "\n".join(lines)


class Pipeline:
    """
    Manages and executes image processing pipeline with robust error handling.
    
    Features:
    - Per-step error catching
    - Execution logging
    - Result caching
    - Safe mode (continue on error)
    """
    
    def __init__(self, safe_mode: bool = True, custom_registry=None):
        self.steps: List[Dict] = []
        self.cache: Dict[int, Tuple[str, np.ndarray]] = {}
        self.log = ExecutionLog()
        self.safe_mode = safe_mode
        self.custom_registry = custom_registry

    def _resolve_param_value(self, v):
        # If value is a string that references a custom param, resolve
        if isinstance(v, str):
            if v.startswith("$"):
                name = v[1:]
                if self.custom_registry and self.custom_registry.has_param(name):
                    return self.custom_registry.get_value(name)
            # also support literal "paramName" direct match
            if self.custom_registry and self.custom_registry.has_param(v):
                return self.custom_registry.get_value(v)
        return v
    
    def _params_hash(self, params: Dict) -> str:
        """Generate hash for parameter dict"""
        return hashlib.md5(str(sorted(params.items())).encode()).hexdigest()
    
    def add_step(self, operation_name: str, params: Dict):
        """Add a new step to the pipeline"""
        if operation_name not in OPERATIONS:
            raise ValueError(f"Unknown operation: {operation_name}")
        
        op_def = OPERATIONS[operation_name]
        
        # Validate and fill defaults
        step_params = op_def.get_default_params()
        step_params.update(params)
        
        # Validate parameter values
        valid, msg = op_def.validate_params(step_params)
        if not valid:
            raise ValueError(f"Invalid parameters for {operation_name}: {msg}")
        
        self.steps.append({
            'name': operation_name,
            'params': copy.deepcopy(step_params),
            'enabled': True
        })
        self.clear_cache()
    
    def remove_step(self, index: int):
        """Remove a step from the pipeline"""
        if 0 <= index < len(self.steps):
            self.steps.pop(index)
            self.clear_cache()
    
    def reorder_step(self, old_index: int, new_index: int):
        """Reorder steps in the pipeline"""
        if 0 <= old_index < len(self.steps) and 0 <= new_index < len(self.steps):
            step = self.steps.pop(old_index)
            self.steps.insert(new_index, step)
            self.clear_cache()
    
    def toggle_step(self, index: int, enabled: bool):
        """Enable or disable a step"""
        if 0 <= index < len(self.steps):
            self.steps[index]['enabled'] = enabled
            self.clear_cache()
    
    def update_step_params(self, index: int, new_params: Dict):
        """Update parameters for a step"""
        if 0 <= index < len(self.steps):
            step = self.steps[index]
            op_def = OPERATIONS[step['name']]
            
            # Validate new parameters
            updated_params = step['params'].copy()
            updated_params.update(new_params)
            
            valid, msg = op_def.validate_params(updated_params)
            if not valid:
                raise ValueError(f"Invalid parameters: {msg}")
            
            step['params'].update(new_params)
            self.clear_cache(from_index=index)
    
    def clear_cache(self, from_index: int = 0):
        """Clear cache entries from a certain step onward"""
        keys_to_delete = [k for k in self.cache if k >= from_index]
        for k in keys_to_delete:
            del self.cache[k]
    
    def process(self, image: np.ndarray) -> Tuple[Optional[np.ndarray], List[np.ndarray]]:
        """
        Process entire pipeline with error handling.
        
        Returns:
            (final_result, intermediate_results)
            final_result: Final processed image or None if all steps failed
            intermediate_results: List of images after each step
        """
        if image is None:
            return None, []
        
        self.log.clear()
        intermediate_results = []
        current_image = image.copy()
        
        for i, step in enumerate(self.steps):
            if not step.get('enabled', True):
                self.log.log(i, step['name'], "skipped", "Step disabled")
                intermediate_results.append(current_image.copy())
                continue
            
            operation_name = step['name']
            params = step['params']
            p_hash = self._params_hash(params)
            
            # Check cache
            if i in self.cache and self.cache[i][0] == p_hash:
                current_image = self.cache[i][1]
                self.log.log(i, operation_name, "success", "From cache")
                intermediate_results.append(current_image.copy())
                continue
            
            # Execute operation
            try:
                op_def = OPERATIONS[operation_name]
                resolved_params = {k: self._resolve_param_value(v) for k, v in params.items()}
                result = op_def.function(current_image, **resolved_params)
                
                if result is None:
                    raise ValueError("Operation returned None")
                
                current_image = result
                self.cache[i] = (p_hash, current_image.copy())
                self.log.log(i, operation_name, "success")
                intermediate_results.append(current_image.copy())
                
            except Exception as e:
                error_msg = f"{type(e).__name__}: {str(e)}"
                self.log.log(i, operation_name, "error", error_msg)
                
                if self.safe_mode:
                    # Continue with previous image
                    intermediate_results.append(current_image.copy())
                else:
                    # Stop pipeline
                    raise RuntimeError(f"Pipeline failed at step {i} ({operation_name}): {error_msg}")
        
        return current_image, intermediate_results
    
    def process_until_step(self, image: np.ndarray, step_index: int) -> Optional[np.ndarray]:
        """Process image up to a specific step index (inclusive)."""
        if image is None:
            return None

        current_image = image.copy()

        # Loop through steps up to the given index
        for i in range(min(step_index + 1, len(self.steps))):
            step = self.steps[i]

            if not step.get("enabled", True):
                continue

            try:
                op_def = OPERATIONS[step["name"]]
                params = step.get("params", {})

                # --- Resolve custom parameter references ---
                resolved_params = {}
                for key, value in params.items():
                    resolved_params[key] = self._resolve_param_value(value)

                # Execute operation
                current_image = op_def.function(current_image, **resolved_params)

            except Exception as e:
                if not self.safe_mode:
                    raise
                # In safe mode, ignore this step and keep the previous image
                print(f"⚠️ Step {i} ({step.get('name')}) failed: {e}")

        return current_image

    
    def validate(self) -> Tuple[bool, List[str]]:
        """
        Validate all steps in the pipeline.
        
        Returns:
            (is_valid, error_messages)
        """
        errors = []
        
        for i, step in enumerate(self.steps):
            op_name = step['name']
            
            if op_name not in OPERATIONS:
                errors.append(f"Step {i}: Unknown operation '{op_name}'")
                continue
            
            op_def = OPERATIONS[op_name]
            valid, msg = op_def.validate_params(step['params'])
            
            if not valid:
                errors.append(f"Step {i} ({op_name}): {msg}")
        
        return len(errors) == 0, errors
    
    def to_dict(self) -> List[Dict]:
        """Export pipeline to dictionary format"""
        return [
            {
                'name': s['name'],
                'params': s['params'],
                'enabled': s.get('enabled', True)
            }
            for s in self.steps
        ]
    
    def from_dict(self, data: List[Dict]):
        """Import pipeline from dictionary format"""
        self.steps = []
        errors = []
        
        for i, step_data in enumerate(data):
            op_name = step_data['name']
            
            if op_name not in OPERATIONS:
                errors.append(f"Step {i}: Unknown operation '{op_name}'")
                continue
            
            op_def = OPERATIONS[op_name]
            params = op_def.get_default_params()
            params.update(step_data.get('params', {}))
            
            self.steps.append({
                'name': op_name,
                'params': copy.deepcopy(params),
                'enabled': step_data.get('enabled', True)
            })
        
        self.clear_cache()
        
        if errors:
            raise ValueError("Pipeline import errors:\n" + "\n".join(errors))
    
    def get_execution_log(self) -> str:
        """Get formatted execution log"""
        return str(self.log)
    
    def has_errors(self) -> bool:
        """Check if last execution had errors"""
        return len(self.log.get_errors()) > 0