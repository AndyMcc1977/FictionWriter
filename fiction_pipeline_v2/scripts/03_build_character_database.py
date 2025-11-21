#!/usr/bin/env python3
"""
Script 03: Build Character Database

Purpose: Create comprehensive character profiles with canonical names
Model: Gemini 2.5 Pro
Inputs: database/extracted_elements.json, input/story_outline.txt
Outputs: database/characters.json
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler
from modules.character_manager import CharacterManager

logger = logging.getLogger(__name__)


class Script03BuildCharacterDB:
    """Character database building implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 03: Build Character Database")

            # Load inputs
            elements_path = self.base_dir / 'database' / 'extracted_elements.json'
            with open(elements_path, 'r') as f:
                elements = json.load(f)

            outline_path = self.base_dir / self.config['paths']['input']['outline']
            with open(outline_path, 'r', encoding='utf-8') as f:
                outline_text = f.read()

            # Build character profiles
            characters = {"characters": {}}

            for i, char_data in enumerate(elements.get('characters', [])):
                char_id = f"char_{i+1:03d}"
                logger.info(f"Building profile for {char_data.get('name', 'Unknown')}...")

                profile = self._build_character_profile(char_id, char_data, outline_text)
                characters['characters'][char_id] = profile

            # Save
            output_path = self.base_dir / 'database' / 'characters.json'
            with open(output_path, 'w') as f:
                json.dump(characters, f, indent=2)

            # Initialize character states
            states = {"character_states": {}}
            states_path = self.base_dir / 'database' / 'character_states.json'
            with open(states_path, 'w') as f:
                json.dump(states, f, indent=2)

            logger.info(f"Built {len(characters['characters'])} character profiles")
            logger.info("Script 03 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 03 failed: {e}")
            return False

    def _build_character_profile(self, char_id: str, char_data: Dict, outline_text: str) -> Dict:
        """Build a single character profile."""
        prompt = f"""
You are a character profile builder. Create a detailed profile for this character.

CHARACTER NAME: {char_data.get('name', 'Unknown')}
CHARACTER VARIANTS: {char_data.get('variants', [])}
DESCRIPTION FROM OUTLINE: {char_data.get('description', 'Not provided')}

FULL OUTLINE FOR CONTEXT:
{outline_text}

BUILD COMPREHENSIVE CHARACTER PROFILE.

OUTPUT as JSON with this structure:
{{
  "character_id": "{char_id}",
  "canonical_name": "Full Name",
  "name_variants": {{
    "full_name": "Full Name",
    "first_name": "First",
    "last_name": "Last",
    "nickname": null,
    "titles": ["Title"],
    "formal_address": "Mr./Ms. Name",
    "use_in_narration": "Name to use in narrative",
    "use_in_dialogue_others": ["Name1", "Name2"],
    "never_use": ["Wrong Name", "Misspelling"]
  }},
  "physical_description": {{
    "age": 35,
    "height": "height",
    "build": "build",
    "hair": "hair",
    "eyes": "eyes",
    "distinguishing_marks": [],
    "typical_clothing": "clothing"
  }},
  "personality_traits": ["trait1", "trait2"],
  "speech_patterns": {{
    "vocabulary_level": "educated/working-class/etc",
    "common_phrases": [],
    "accent": "accent",
    "quirks": "quirks",
    "dialogue_style": "style description"
  }},
  "background": {{
    "occupation": "occupation",
    "education": "education",
    "family": "family info",
    "key_experiences": []
  }},
  "goals_and_motivations": {{
    "primary_goal": "goal",
    "internal_conflict": "conflict",
    "fears": [],
    "desires": []
  }},
  "character_arc": {{
    "starting_state": "initial state",
    "development_stages": [],
    "ending_state": "final state"
  }},
  "emotional_baseline": {{
    "default_state": "default emotion",
    "range": "narrow/moderate/wide",
    "triggers": []
  }},
  "relationships": {{}},
  "first_appearance": "Chapter X",
  "last_appearance": "Chapter Y",
  "pov_character": true/false,
  "importance": "protagonist/antagonist/supporting/minor"
}}

Output valid JSON only. Mark inferred information with reasonable assumptions.
"""

        result = self.model_handler.generate_with_gemini_json(prompt, temperature=0.4)

        # Ensure char_id is set
        result['character_id'] = char_id

        return result


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 03: Build Character Database")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script03BuildCharacterDB(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
