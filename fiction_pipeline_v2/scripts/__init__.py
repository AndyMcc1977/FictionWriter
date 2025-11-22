"""
Fiction Pipeline v2.0 - Scripts Package

This package contains all pipeline stage scripts.
"""

# Import validation function for use by 10a
from .validate_helper import validate_scene_with_gemini

__all__ = ['validate_scene_with_gemini']
