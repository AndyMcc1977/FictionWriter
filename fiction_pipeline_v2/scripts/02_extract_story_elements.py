#!/usr/bin/env python3
"""
Script 02: Extract Story Elements

Purpose: Parse outline and extract characters, locations, objects, events
Model: Gemini 2.5 Pro
Inputs: input/story_outline.txt
Outputs: database/extracted_elements.json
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


class Script02ExtractElements:
    """Story element extraction implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 02: Extract Story Elements")

            # Load outline
            outline_path = self.base_dir / self.config['paths']['input']['outline']
            with open(outline_path, 'r', encoding='utf-8') as f:
                outline_text = f.read()

            # Build prompt
            prompt = self._build_extraction_prompt(outline_text)

            # Call Gemini
            logger.info("Calling Gemini for element extraction...")
            result = self.model_handler.generate_with_gemini_json(
                prompt,
                temperature=0.3
            )

            # Validate and save
            self._validate_extraction(result)

            output_path = self.base_dir / 'database' / 'extracted_elements.json'
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w') as f:
                json.dump(result, f, indent=2)

            logger.info(f"Extracted {len(result.get('characters', []))} characters, "
                       f"{len(result.get('locations', []))} locations, "
                       f"{len(result.get('objects', []))} objects")
            logger.info("Script 02 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 02 failed: {e}")
            return False

    def _build_extraction_prompt(self, outline_text: str) -> str:
        """Build the extraction prompt."""
        return f"""
You are a narrative analysis assistant. Extract all story elements from this outline.

OUTLINE:
{outline_text}

EXTRACTION TASKS:
1. CHARACTER NAMES:
   - Extract all character names mentioned
   - Include all name variants (nicknames, titles, full names)

2. LOCATIONS:
   - Extract all location names
   - Include descriptions if provided

3. IMPORTANT OBJECTS:
   - Items that seem significant to plot
   - Weapons, evidence, meaningful possessions

4. KEY EVENTS:
   - Major plot points
   - Chapter they occur in

5. RELATIONSHIPS:
   - Who knows whom
   - Types of relationships mentioned

6. TIMELINE MARKERS:
   - Dates mentioned
   - Durations
   - Time of day references

OUTPUT FORMAT (strict JSON):
{{
  "characters": [
    {{
      "name": "Character Name",
      "variants": ["Variant1", "Variant2"],
      "description": "Brief description",
      "first_mentioned": "Chapter X"
    }}
  ],
  "locations": [
    {{
      "name": "Location Name",
      "type": "location type",
      "description": "description",
      "first_mentioned": "Chapter X"
    }}
  ],
  "objects": [
    {{
      "name": "Object Name",
      "type": "object type",
      "significance": "why important",
      "first_mentioned": "Chapter X"
    }}
  ],
  "events": [
    {{
      "event": "Event description",
      "chapter": 1,
      "characters_involved": ["Character1"],
      "location": "Location Name"
    }}
  ],
  "relationships": [
    {{
      "character_1": "Character Name",
      "character_2": "Character Name",
      "type": "relationship type"
    }}
  ],
  "timeline_markers": [
    {{
      "reference": "Time reference",
      "chapter": 1,
      "type": "absolute_time/relative_time/duration"
    }}
  ]
}}

Be thorough. Extract everything that seems narratively significant.
Output valid JSON only.
"""

    def _validate_extraction(self, result: Dict) -> None:
        """Validate extraction results."""
        required_keys = ['characters', 'locations', 'objects', 'events']
        for key in required_keys:
            if key not in result:
                result[key] = []


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 02: Extract Story Elements")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script02ExtractElements(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
