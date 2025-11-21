#!/usr/bin/env python3
"""
Script 04: Build World Database

Purpose: Document world rules, settings, and constraints
Model: Gemini 2.5 Pro
Inputs: database/extracted_elements.json, input/story_outline.txt
Outputs: database/world_elements.json
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler

logger = logging.getLogger(__name__)


class Script04BuildWorldDB:
    """World database building implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 04: Build World Database")

            # Load inputs
            elements_path = self.base_dir / 'database' / 'extracted_elements.json'
            with open(elements_path, 'r') as f:
                elements = json.load(f)

            outline_path = self.base_dir / self.config['paths']['input']['outline']
            with open(outline_path, 'r', encoding='utf-8') as f:
                outline_text = f.read()

            world_data = {
                "locations": {},
                "world_rules": {},
                "objects": {}
            }

            # Build locations
            for i, loc_data in enumerate(elements.get('locations', [])):
                loc_id = f"loc_{i+1:03d}"
                logger.info(f"Building location: {loc_data.get('name', 'Unknown')}...")
                location = self._build_location_profile(loc_id, loc_data, outline_text)
                world_data['locations'][loc_id] = location

            # Build objects
            for i, obj_data in enumerate(elements.get('objects', [])):
                obj_id = f"obj_{i+1:03d}"
                logger.info(f"Building object: {obj_data.get('name', 'Unknown')}...")
                obj = self._build_object_profile(obj_id, obj_data, outline_text)
                world_data['objects'][obj_id] = obj

            # Extract world rules
            logger.info("Extracting world rules...")
            rules = self._extract_world_rules(outline_text)
            world_data['world_rules'] = rules

            # Save
            output_path = self.base_dir / 'database' / 'world_elements.json'
            with open(output_path, 'w') as f:
                json.dump(world_data, f, indent=2)

            logger.info(f"Built {len(world_data['locations'])} locations, "
                       f"{len(world_data['objects'])} objects, "
                       f"{len(world_data['world_rules'])} rules")
            logger.info("Script 04 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 04 failed: {e}")
            return False

    def _build_location_profile(self, loc_id: str, loc_data: Dict, outline_text: str) -> Dict:
        """Build a location profile."""
        prompt = f"""
Create detailed location profile for: {loc_data.get('name', 'Unknown')}
Type: {loc_data.get('type', 'unknown')}
Description: {loc_data.get('description', 'Not provided')}

OUTLINE CONTEXT:
{outline_text[:5000]}

OUTPUT as JSON:
{{
  "location_id": "{loc_id}",
  "name": "Location Name",
  "type": "district/building/room/etc",
  "parent_location": "Parent if any",
  "time_period": "Time period",
  "description": "Description",
  "key_features": ["feature1", "feature2"],
  "atmosphere": "atmosphere description",
  "sensory_palette": {{
    "sight": "visual details",
    "sound": "sounds",
    "smell": "smells",
    "feel": "tactile",
    "taste": "if applicable"
  }},
  "accessibility": {{
    "public_access": true/false,
    "dangerous_times": "when dangerous",
    "safe_times": "when safe"
  }},
  "sub_locations": [],
  "appears_in_chapters": [],
  "social_rules": []
}}

Output valid JSON only.
"""
        result = self.model_handler.generate_with_gemini_json(prompt, temperature=0.4)
        result['location_id'] = loc_id
        return result

    def _build_object_profile(self, obj_id: str, obj_data: Dict, outline_text: str) -> Dict:
        """Build an object profile."""
        prompt = f"""
Create detailed object profile for: {obj_data.get('name', 'Unknown')}
Type: {obj_data.get('type', 'unknown')}
Significance: {obj_data.get('significance', 'unknown')}

OUTLINE CONTEXT (first 3000 chars):
{outline_text[:3000]}

OUTPUT as JSON:
{{
  "object_id": "{obj_id}",
  "name": "Object Name",
  "type": "type",
  "description": "Description",
  "significance": "Why important",
  "current_location": "Where it is",
  "current_status": "Status",
  "history": [],
  "known_by": [],
  "possessed_by": null,
  "first_appearance": "chapter",
  "will_reappear": "chapter or null",
  "final_fate": "What happens to it"
}}

Output valid JSON only.
"""
        result = self.model_handler.generate_with_gemini_json(prompt, temperature=0.4)
        result['object_id'] = obj_id
        return result

    def _extract_world_rules(self, outline_text: str) -> Dict:
        """Extract world-building rules."""
        prompt = f"""
Extract world-building rules from this outline.

OUTLINE:
{outline_text[:8000]}

IDENTIFY RULES FOR:
1. Technology level
2. Magic/supernatural (if any)
3. Social rules
4. Physical laws
5. Historical constraints

OUTPUT as JSON object with rule IDs as keys:
{{
  "rule_001": {{
    "rule_id": "rule_001",
    "category": "technology/social/physical/etc",
    "rule": "Brief rule description",
    "specifics": ["specific1", "specific2"],
    "applies_to": "entire story or specific parts",
    "importance": "critical/medium/low"
  }}
}}

Output valid JSON only.
"""
        return self.model_handler.generate_with_gemini_json(prompt, temperature=0.4)


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 04: Build World Database")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script04BuildWorldDB(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
