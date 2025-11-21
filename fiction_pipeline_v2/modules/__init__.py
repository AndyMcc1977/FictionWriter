"""
Fiction Pipeline v2.0 - Core Modules

This package contains all reusable business logic for the fiction pipeline.
"""

from .model_handler import ModelHandler
from .character_manager import CharacterManager
from .world_manager import WorldManager
from .plot_manager import PlotManager
from .timeline_manager import TimelineManager
from .relationship_manager import RelationshipManager
from .scene_history_manager import SceneHistoryManager
from .consistency_checker import ConsistencyChecker, ValidationResult, ChangeRequest
from .context_builder import ContextBuilder
from .document_handler import DocumentHandler

__all__ = [
    'ModelHandler',
    'CharacterManager',
    'WorldManager',
    'PlotManager',
    'TimelineManager',
    'RelationshipManager',
    'SceneHistoryManager',
    'ConsistencyChecker',
    'ValidationResult',
    'ChangeRequest',
    'ContextBuilder',
    'DocumentHandler'
]
