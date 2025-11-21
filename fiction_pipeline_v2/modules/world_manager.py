"""
World database operations.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class WorldManager:
    """Manage world elements database."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.world_data = self.load()

    def load(self) -> Dict:
        """Load world database."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                return json.load(f)
        return {
            "locations": {},
            "world_rules": {},
            "objects": {}
        }

    def save(self) -> None:
        """Save world database."""
        with open(self.db_path, 'w') as f:
            json.dump(self.world_data, f, indent=2)

    # Location methods
    def add_location(self, location_data: Dict) -> str:
        """Add new location."""
        loc_id = location_data['location_id']
        self.world_data['locations'][loc_id] = location_data
        self.save()
        logger.info(f"Added location: {location_data.get('name', loc_id)}")
        return loc_id

    def get_location(self, loc_id: str) -> Optional[Dict]:
        """Get location by ID."""
        return self.world_data['locations'].get(loc_id)

    def get_all_locations(self) -> Dict[str, Dict]:
        """Get all locations."""
        return self.world_data['locations']

    def find_location_by_name(self, name: str) -> Optional[str]:
        """Find location ID by name."""
        name_lower = name.lower()
        for loc_id, loc in self.world_data['locations'].items():
            if loc.get('name', '').lower() == name_lower:
                return loc_id
        return None

    def get_sub_locations(self, parent_id: str) -> List[Dict]:
        """Get all sub-locations of a parent location."""
        result = []
        parent = self.get_location(parent_id)
        if parent and 'sub_locations' in parent:
            for sub_id in parent['sub_locations']:
                sub_loc = self.get_location(sub_id)
                if sub_loc:
                    result.append(sub_loc)
        return result

    # World rules methods
    def add_world_rule(self, rule_data: Dict) -> str:
        """Add new world rule."""
        rule_id = rule_data['rule_id']
        self.world_data['world_rules'][rule_id] = rule_data
        self.save()
        logger.info(f"Added world rule: {rule_data.get('rule', rule_id)}")
        return rule_id

    def get_world_rule(self, rule_id: str) -> Optional[Dict]:
        """Get world rule by ID."""
        return self.world_data['world_rules'].get(rule_id)

    def get_all_world_rules(self) -> Dict[str, Dict]:
        """Get all world rules."""
        return self.world_data['world_rules']

    def get_rules_by_category(self, category: str) -> List[Dict]:
        """Get all rules in a category."""
        result = []
        for rule in self.world_data['world_rules'].values():
            if rule.get('category') == category:
                result.append(rule)
        return result

    def get_critical_rules(self) -> List[Dict]:
        """Get all rules marked as critical."""
        result = []
        for rule in self.world_data['world_rules'].values():
            if rule.get('importance') == 'critical':
                result.append(rule)
        return result

    # Object methods
    def add_object(self, object_data: Dict) -> str:
        """Add new object."""
        obj_id = object_data['object_id']
        self.world_data['objects'][obj_id] = object_data
        self.save()
        logger.info(f"Added object: {object_data.get('name', obj_id)}")
        return obj_id

    def get_object(self, obj_id: str) -> Optional[Dict]:
        """Get object by ID."""
        return self.world_data['objects'].get(obj_id)

    def get_all_objects(self) -> Dict[str, Dict]:
        """Get all objects."""
        return self.world_data['objects']

    def update_object_location(self, obj_id: str, new_location: str, scene_id: str) -> None:
        """Update an object's location."""
        obj = self.get_object(obj_id)
        if obj:
            obj['current_location'] = new_location
            if 'history' not in obj:
                obj['history'] = []
            obj['history'].append({
                'scene': scene_id,
                'event': 'moved',
                'location': new_location
            })
            self.save()

    def update_object_status(self, obj_id: str, new_status: str) -> None:
        """Update an object's status."""
        obj = self.get_object(obj_id)
        if obj:
            obj['current_status'] = new_status
            self.save()

    def get_objects_at_location(self, loc_id: str) -> List[Dict]:
        """Get all objects at a location."""
        result = []
        for obj in self.world_data['objects'].values():
            if obj.get('current_location') == loc_id:
                result.append(obj)
        return result

    def get_objects_possessed_by(self, char_id: str) -> List[Dict]:
        """Get all objects possessed by a character."""
        result = []
        for obj in self.world_data['objects'].values():
            if obj.get('possessed_by') == char_id:
                result.append(obj)
        return result

    # Utility methods
    def get_relevant_world_state(self, location_id: str, chapter: int) -> Dict:
        """Get world state relevant to a specific location and chapter."""
        location = self.get_location(location_id)
        objects_here = self.get_objects_at_location(location_id)
        relevant_rules = self.get_critical_rules()

        return {
            'location': location,
            'objects_present': objects_here,
            'active_rules': relevant_rules
        }
