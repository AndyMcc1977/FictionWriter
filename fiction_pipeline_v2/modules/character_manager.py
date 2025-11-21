"""
Character database operations.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class CharacterManager:
    """Manage character database."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.characters = self.load()
        self.states_path = self.db_path.parent / "character_states.json"
        self.character_states = self.load_states()

    def load(self) -> Dict:
        """Load character database."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                return json.load(f)
        return {"characters": {}}

    def load_states(self) -> Dict:
        """Load character states database."""
        if self.states_path.exists():
            with open(self.states_path, 'r') as f:
                return json.load(f)
        return {"character_states": {}}

    def save(self) -> None:
        """Save character database."""
        with open(self.db_path, 'w') as f:
            json.dump(self.characters, f, indent=2)

    def save_states(self) -> None:
        """Save character states database."""
        with open(self.states_path, 'w') as f:
            json.dump(self.character_states, f, indent=2)

    def add_character(self, character_data: Dict) -> str:
        """Add new character."""
        char_id = character_data['character_id']
        self.characters['characters'][char_id] = character_data
        self.save()
        logger.info(f"Added character: {character_data.get('canonical_name', char_id)}")
        return char_id

    def get_character(self, char_id: str) -> Optional[Dict]:
        """Get character by ID."""
        return self.characters['characters'].get(char_id)

    def get_all_characters(self) -> Dict[str, Dict]:
        """Get all characters."""
        return self.characters['characters']

    def get_canonical_name(self, char_id: str) -> Optional[str]:
        """Get canonical name for character."""
        char = self.get_character(char_id)
        return char['canonical_name'] if char else None

    def get_narration_name(self, char_id: str) -> Optional[str]:
        """Get name to use in narration."""
        char = self.get_character(char_id)
        if char and 'name_variants' in char:
            return char['name_variants'].get('use_in_narration')
        return None

    def get_forbidden_names(self, char_id: str) -> List[str]:
        """Get list of names that should never be used."""
        char = self.get_character(char_id)
        if char and 'name_variants' in char:
            return char['name_variants'].get('never_use', [])
        return []

    def validate_name_usage(self, char_id: str, name_used: str) -> bool:
        """Check if name usage is valid."""
        char = self.get_character(char_id)
        if not char:
            return False

        never_use = char.get('name_variants', {}).get('never_use', [])
        return name_used.lower() not in [n.lower() for n in never_use]

    def get_character_state(self, char_id: str) -> Optional[Dict]:
        """Get current state for character."""
        return self.character_states.get('character_states', {}).get(char_id)

    def update_character_state(self, char_id: str, state_data: Dict) -> None:
        """Update character state."""
        if 'character_states' not in self.character_states:
            self.character_states['character_states'] = {}
        self.character_states['character_states'][char_id] = state_data
        self.save_states()

    def initialize_character_state(self, char_id: str) -> Dict:
        """Initialize a character's dynamic state."""
        char = self.get_character(char_id)
        if not char:
            return {}

        initial_state = {
            "character_id": char_id,
            "character_name": char['canonical_name'],
            "last_updated": None,
            "current_chapter": 0,
            "current_scene": 0,
            "physical_state": {
                "health": "good",
                "injuries": [],
                "fatigue_level": "rested",
                "appearance_notes": "",
                "last_meal": None,
                "last_sleep": None
            },
            "emotional_state": {
                "current_primary": char.get('emotional_baseline', {}).get('default_state', 'neutral'),
                "current_secondary": [],
                "intensity": "medium",
                "stability": "stable",
                "recent_trigger": None,
                "carrying_forward": None
            },
            "location_state": {
                "current_location": None,
                "arrived_at": None,
                "can_access": [],
                "cannot_access": []
            },
            "knowledge_state": {
                "knows": [],
                "suspects": [],
                "questions": [],
                "false_beliefs": [],
                "clues_possessed": []
            },
            "relationship_states": {},
            "character_arc_progress": {
                "starting_state": char.get('character_arc', {}).get('starting_state', ''),
                "current_state": char.get('character_arc', {}).get('starting_state', ''),
                "percentage_complete": 0,
                "milestones_achieved": [],
                "next_milestone": None,
                "target_end_state": char.get('character_arc', {}).get('ending_state', '')
            },
            "recent_experiences": []
        }

        self.update_character_state(char_id, initial_state)
        return initial_state

    def get_characters_in_scene(self, character_ids: List[str]) -> List[Dict]:
        """Get character info for all characters in a scene."""
        result = []
        for char_id in character_ids:
            char = self.get_character(char_id)
            state = self.get_character_state(char_id)
            if char:
                result.append({
                    'character': char,
                    'state': state
                })
        return result

    def find_character_by_name(self, name: str) -> Optional[str]:
        """Find character ID by name (checks all name variants)."""
        name_lower = name.lower()
        for char_id, char in self.characters['characters'].items():
            # Check canonical name
            if char.get('canonical_name', '').lower() == name_lower:
                return char_id

            # Check name variants
            variants = char.get('name_variants', {})
            if variants.get('full_name', '').lower() == name_lower:
                return char_id
            if variants.get('first_name', '').lower() == name_lower:
                return char_id
            if variants.get('last_name', '').lower() == name_lower:
                return char_id
            if name_lower in [t.lower() for t in variants.get('titles', [])]:
                return char_id
            if name_lower in [d.lower() for d in variants.get('use_in_dialogue_others', [])]:
                return char_id

        return None
