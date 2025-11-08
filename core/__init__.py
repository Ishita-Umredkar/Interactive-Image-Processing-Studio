"""
Core module - Contains image processing logic and pipeline management
"""

from .pipeline_processor import Pipeline
from .opencv_operations import OPERATIONS, CATEGORIES

__all__ = ['Pipeline', 'opencv_operations']