#!/usr/bin/env python3
"""
Script 06: Create Timeline

Purpose: Build chronological timeline of all story events
Model: Gemini 2.5 Pro
Inputs: input/story_outline.txt, database/extracted_elements.json
Outputs: database/timeline.json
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


class Script06CreateTimeline:
    """Timeline creation implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 06: Create Timeline")

            # Load inputs
            outline_path = self.base_dir / self.config['paths']['input']['outline']
            with open(outline_path, 'r', encoding='utf-8') as f:
                outline_text = f.read()

            elements_path = self.base_dir / 'database' / 'extracted_elements.json'
            with open(elements_path, 'r') as f:
                elements = json.load(f)

            # Create timeline
            logger.info("Building timeline...")
            timeline_data = self._create_timeline(outline_text, elements)

            # Save
            output_path = self.base_dir / 'database' / 'timeline.json'
            with open(output_path, 'w') as f:
                json.dump(timeline_data, f, indent=2)

            event_count = len(timeline_data.get('timeline', {}).get('events', []))
            logger.info(f"Created timeline with {event_count} events")
            logger.info("Script 06 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 06 failed: {e}")
            return False

    def _create_timeline(self, outline_text: str, elements: Dict) -> Dict:
        """Create story timeline."""
        timeline_markers = elements.get('timeline_markers', [])

        prompt = f"""
You are a timeline analyst. Build a chronological timeline for this story.

OUTLINE:
{outline_text}

TIMELINE MARKERS EXTRACTED:
{json.dumps(timeline_markers, indent=2)}

BUILD TIMELINE with events for each scene/chapter.

OUTPUT as JSON:
{{
  "timeline": {{
    "story_start": "Date/Time",
    "story_end": "Date/Time",
    "total_story_days": 21,
    "current_time": null,
    "current_chapter": 0,
    "current_scene": 0,
    "events": [
      {{
        "event_id": "event_001",
        "scene_id": "ch01_sc01",
        "chapter": 1,
        "scene": 1,
        "timestamp": {{
          "absolute": "Date, Time",
          "story_day": 1,
          "time_of_day": "morning/afternoon/evening/night"
        }},
        "duration_minutes": 30,
        "event": "Event description",
        "event_type": "discovery/investigation/confrontation/etc",
        "location": "loc_001",
        "characters_present": ["char_001"],
        "what_happened": ["detail1", "detail2"],
        "significance": "Why important",
        "consequences": ["consequence1"],
        "next_event": "event_002"
      }}
    ],
    "time_skips": [
      {{
        "after_scene": "ch01_sc03",
        "before_scene": "ch02_sc01",
        "duration": "overnight",
        "rationale": "Why skip"
      }}
    ],
    "validation_notes": {{
      "characters_tracked": [],
      "locations_validated": true,
      "travel_times_realistic": true,
      "no_time_paradoxes": true
    }}
  }}
}}

Ensure chronological consistency. Be precise about timing. Output valid JSON only.
"""
        return self.model_handler.generate_with_gemini_json(prompt, temperature=0.3)


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 06: Create Timeline")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script06CreateTimeline(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
