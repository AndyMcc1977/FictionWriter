#!/usr/bin/env python3
"""
Script 10d: Update Context

Purpose: Update databases with what happened in scene
Model: None (database operations)
Inputs: Scene ID, generated scene text, validation result, databases
Outputs: Updated database files
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.consistency_checker import ValidationResult

logger = logging.getLogger(__name__)


def update_databases_after_scene(
    scene_id: str,
    scene_text: str,
    scene_plan: Dict,
    validation: ValidationResult,
    databases: Dict
) -> None:
    """
    Update all databases with scene information.

    Args:
        scene_id: The scene identifier
        scene_text: The generated prose
        scene_plan: The scene plan
        validation: Validation result
        databases: All loaded databases
    """
    # 1. Update scene history
    update_scene_history(scene_id, scene_text, scene_plan, databases)

    # 2. Update character states
    for char_id in scene_plan.get('characters_present', []):
        update_character_state(char_id, scene_id, scene_plan, databases)

    # 3. Update timeline
    update_timeline(scene_id, scene_plan, databases)

    logger.info(f"Updated databases for {scene_id}")


def update_scene_history(scene_id: str, scene_text: str, scene_plan: Dict, databases: Dict) -> None:
    """Add scene to history database."""
    # Initialize if needed
    if 'scene_history' not in databases:
        databases['scene_history'] = {'scene_history': []}
    if 'scene_history' not in databases['scene_history']:
        databases['scene_history']['scene_history'] = []

    # Build scene history entry
    scene_entry = {
        "scene_id": scene_id,
        "chapter": scene_plan.get('chapter', 1),
        "scene_number": scene_plan.get('scene_number', 1),
        "scene_name": scene_plan.get('scene_name', 'Untitled'),
        "timestamp": scene_plan.get('timestamp', {}),
        "duration_minutes": scene_plan.get('timestamp', {}).get('duration_minutes', 30),
        "location": scene_plan.get('location', {}),
        "characters_present": scene_plan.get('characters_present', []),
        "pov_character": scene_plan.get('pov_character', ''),
        "what_happened": [
            scene_plan.get('outcome', 'Scene completed'),
            scene_plan.get('scene_goal', ''),
        ],
        "dialogue_summary": [],
        "new_information_revealed": [],
        "emotional_moments": [],
        "plot_developments": scene_plan.get('plot_threads_advanced', []),
        "foreshadowing_planted": scene_plan.get('foreshadowing', []),
        "scene_ending_state": {
            "emotional_tone": scene_plan.get('emotional_tone', 'neutral'),
            "unresolved_questions": [],
            "momentum": "forward"
        },
        "word_count": len(scene_text.split())
    }

    databases['scene_history']['scene_history'].append(scene_entry)


def update_character_state(char_id: str, scene_id: str, scene_plan: Dict, databases: Dict) -> None:
    """Update character's dynamic state after scene."""
    # Initialize if needed
    if 'character_states' not in databases:
        databases['character_states'] = {'character_states': {}}
    if 'character_states' not in databases['character_states']:
        databases['character_states']['character_states'] = {}

    # Get or create character state
    if char_id not in databases['character_states']['character_states']:
        # Initialize from character database
        char_db = databases.get('characters', {}).get('characters', {})
        char = char_db.get(char_id, {})

        databases['character_states']['character_states'][char_id] = {
            "character_id": char_id,
            "character_name": char.get('canonical_name', char_id),
            "last_updated": scene_id,
            "physical_state": {
                "health": "good",
                "injuries": [],
                "fatigue_level": "normal"
            },
            "emotional_state": {
                "current_primary": "neutral",
                "current_secondary": [],
                "intensity": "medium"
            },
            "location_state": {
                "current_location": scene_plan.get('location', ''),
                "arrived_at": scene_id
            },
            "knowledge_state": {
                "knows": [],
                "questions": [],
                "false_beliefs": []
            },
            "recent_experiences": []
        }

    state = databases['character_states']['character_states'][char_id]

    # Update state
    state['last_updated'] = scene_id

    # Parse chapter/scene from scene_id
    parts = scene_id.replace('ch', '').replace('sc', '').split('_')
    if len(parts) >= 2:
        state['current_chapter'] = int(parts[0])
        state['current_scene'] = int(parts[1])

    # Update location
    state['location_state']['current_location'] = scene_plan.get('location', '')
    state['location_state']['arrived_at'] = scene_id

    # Update emotional state from scene plan if available
    for char_info in scene_plan.get('characters_in_scene', []):
        if char_info.get('character_id') == char_id:
            if 'emotional_state_exiting' in char_info:
                state['emotional_state']['current_primary'] = char_info['emotional_state_exiting']
            if 'what_character_learns' in char_info:
                state['knowledge_state']['knows'].extend(char_info['what_character_learns'])
            break

    # Add experience
    experience = {
        "scene": scene_id,
        "experience": scene_plan.get('scene_name', 'Scene completed'),
        "impact": scene_plan.get('emotional_tone', 'neutral')
    }
    state['recent_experiences'].append(experience)

    # Keep only last 5 experiences
    state['recent_experiences'] = state['recent_experiences'][-5:]


def update_timeline(scene_id: str, scene_plan: Dict, databases: Dict) -> None:
    """Update timeline with scene event."""
    # Initialize if needed
    if 'timeline' not in databases:
        databases['timeline'] = {'timeline': {'events': [], 'time_skips': []}}
    if 'timeline' not in databases['timeline']:
        databases['timeline']['timeline'] = {'events': [], 'time_skips': []}
    if 'events' not in databases['timeline']['timeline']:
        databases['timeline']['timeline']['events'] = []

    # Parse scene_id
    parts = scene_id.replace('ch', '').replace('sc', '').split('_')
    chapter = int(parts[0]) if len(parts) >= 1 else 1
    scene = int(parts[1]) if len(parts) >= 2 else 1

    # Create event
    event = {
        "event_id": f"event_{scene_id}",
        "scene_id": scene_id,
        "chapter": chapter,
        "scene": scene,
        "timestamp": scene_plan.get('timestamp', {}),
        "duration_minutes": scene_plan.get('timestamp', {}).get('duration_minutes', 30),
        "event": scene_plan.get('scene_name', 'Scene'),
        "event_type": "scene",
        "location": scene_plan.get('location', ''),
        "characters_present": scene_plan.get('characters_present', []),
        "what_happened": [scene_plan.get('outcome', 'Completed')],
        "significance": scene_plan.get('scene_goal', '')
    }

    databases['timeline']['timeline']['events'].append(event)

    # Update current time
    databases['timeline']['timeline']['current_chapter'] = chapter
    databases['timeline']['timeline']['current_scene'] = scene


def save_databases(databases: Dict, base_dir: Path) -> None:
    """Save all database files."""
    db_dir = base_dir / 'database'
    db_dir.mkdir(parents=True, exist_ok=True)

    for key, data in databases.items():
        filepath = db_dir / f"{key}.json"
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)


class Script10dUpdateContext:
    """Standalone context update script."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent

    def update(self, scene_id: str, scene_text: str, scene_plan: Dict,
               validation: ValidationResult, databases: Dict) -> None:
        """Update context after scene generation."""
        update_databases_after_scene(scene_id, scene_text, scene_plan, validation, databases)
        save_databases(databases, self.base_dir)


def main():
    """CLI entry point - for testing context updates."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 10d: Update Context")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    logger.info("Script 10d: Update Context")
    logger.info("This script is called by 10a and updates databases after each scene.")
    logger.info("Use 10a_scene_generation_loop.py to run the full generation process.")


if __name__ == "__main__":
    main()
