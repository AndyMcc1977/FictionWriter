"""
Relationship tracking operations.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class RelationshipManager:
    """Manage relationships database."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.relationships = self.load()

    def load(self) -> Dict:
        """Load relationships database."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                return json.load(f)
        return {"relationships": {}}

    def save(self) -> None:
        """Save relationships database."""
        with open(self.db_path, 'w') as f:
            json.dump(self.relationships, f, indent=2)

    def _make_relationship_id(self, char1_id: str, char2_id: str) -> str:
        """Create consistent relationship ID."""
        ids = sorted([char1_id, char2_id])
        return f"{ids[0]}_{ids[1]}"

    def add_relationship(self, relationship_data: Dict) -> str:
        """Add new relationship."""
        rel_id = relationship_data.get('relationship_id')
        if not rel_id:
            chars = relationship_data.get('characters', [])
            if len(chars) >= 2:
                rel_id = self._make_relationship_id(chars[0], chars[1])
            else:
                raise ValueError("Relationship must have at least 2 characters")

        self.relationships['relationships'][rel_id] = relationship_data
        self.save()
        logger.info(f"Added relationship: {rel_id}")
        return rel_id

    def get_relationship(self, rel_id: str) -> Optional[Dict]:
        """Get relationship by ID."""
        return self.relationships['relationships'].get(rel_id)

    def get_relationship_between(self, char1_id: str, char2_id: str) -> Optional[Dict]:
        """Get relationship between two characters."""
        rel_id = self._make_relationship_id(char1_id, char2_id)
        return self.get_relationship(rel_id)

    def get_all_relationships(self) -> Dict[str, Dict]:
        """Get all relationships."""
        return self.relationships['relationships']

    def get_character_relationships(self, char_id: str) -> List[Dict]:
        """Get all relationships involving a character."""
        result = []
        for rel in self.relationships['relationships'].values():
            if char_id in rel.get('characters', []):
                result.append(rel)
        return result

    def add_interaction(self, char1_id: str, char2_id: str, interaction: Dict) -> None:
        """Add an interaction to a relationship."""
        rel = self.get_relationship_between(char1_id, char2_id)
        if rel:
            if 'interaction_history' not in rel:
                rel['interaction_history'] = []
            rel['interaction_history'].append(interaction)

            # Update last interaction
            rel['last_interaction'] = interaction

            self.save()
        else:
            logger.warning(f"No relationship found between {char1_id} and {char2_id}")

    def update_relationship_state(self, char1_id: str, char2_id: str,
                                  state_update: Dict) -> None:
        """Update the current state of a relationship."""
        rel = self.get_relationship_between(char1_id, char2_id)
        if rel:
            if 'current_state' not in rel:
                rel['current_state'] = {}
            rel['current_state'].update(state_update)
            self.save()

    def advance_relationship_stage(self, char1_id: str, char2_id: str,
                                   new_stage: str) -> None:
        """Advance relationship to next stage in trajectory."""
        rel = self.get_relationship_between(char1_id, char2_id)
        if rel:
            rel['current_position'] = new_stage
            if 'current_state' not in rel:
                rel['current_state'] = {}
            rel['current_state']['stage'] = new_stage
            self.save()

    def get_relationship_trajectory_position(self, char1_id: str,
                                             char2_id: str) -> Optional[int]:
        """Get position in relationship trajectory."""
        rel = self.get_relationship_between(char1_id, char2_id)
        if rel and 'relationship_trajectory' in rel:
            current = rel.get('current_position')
            trajectory = rel['relationship_trajectory']
            if current in trajectory:
                return trajectory.index(current)
        return None

    def get_next_milestone(self, char1_id: str, char2_id: str) -> Optional[Dict]:
        """Get the next relationship milestone."""
        rel = self.get_relationship_between(char1_id, char2_id)
        if rel:
            return rel.get('next_milestone')
        return None

    def update_trust_level(self, char1_id: str, char2_id: str,
                          trust_level: str) -> None:
        """Update trust level between characters."""
        rel = self.get_relationship_between(char1_id, char2_id)
        if rel:
            if 'current_state' not in rel:
                rel['current_state'] = {}
            rel['current_state']['trust_level'] = trust_level
            self.save()

    def get_relationships_at_stage(self, stage: str) -> List[Dict]:
        """Get all relationships at a particular stage."""
        result = []
        for rel in self.relationships['relationships'].values():
            if rel.get('current_position') == stage:
                result.append(rel)
        return result

    def summarize_relationship(self, char1_id: str, char2_id: str) -> str:
        """Get a text summary of a relationship."""
        rel = self.get_relationship_between(char1_id, char2_id)
        if not rel:
            return "No relationship established"

        names = rel.get('character_names', [char1_id, char2_id])
        rel_type = rel.get('relationship_type', 'unknown')
        current = rel.get('current_state', {})
        stage = current.get('stage', rel.get('current_position', 'unknown'))

        return f"{names[0]} and {names[1]}: {rel_type}, currently at '{stage}' stage"
