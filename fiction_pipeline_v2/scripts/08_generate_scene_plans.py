#!/usr/bin/env python3
"""
Script 08: Generate Scene Plans

Purpose: Generate detailed 300-word plan for EACH scene
Model: Gemini 2.5 Pro
Inputs: output/chapter_plans/*.json, all database files
Outputs: output/scene_plans/chapter_XX_scene_YY_plan.json
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler

logger = logging.getLogger(__name__)


class Script08GenerateScenePlans:
    """Scene plan generation implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 08: Generate Scene Plans")

            # Load databases
            databases = self._load_databases()

            # Load chapter plans
            chapter_plans = self._load_chapter_plans()
            logger.info(f"Loaded {len(chapter_plans)} chapter plans")

            # Output directory
            output_dir = self.base_dir / self.config['paths']['output']['scene_plans']
            output_dir.mkdir(parents=True, exist_ok=True)

            scene_count = 0
            for chapter_plan in chapter_plans:
                chapter_num = chapter_plan.get('chapter_number', 0)

                for scene in chapter_plan.get('scenes', []):
                    scene_num = scene.get('scene_number', 0)
                    scene_id = scene.get('scene_id', f"ch{chapter_num:02d}_sc{scene_num:02d}")

                    logger.info(f"Generating scene plan for {scene_id}...")
                    scene_plan = self._generate_scene_plan(
                        chapter_num, scene_num, scene, chapter_plan, databases
                    )

                    # Save
                    plan_path = output_dir / f"{scene_id}_plan.json"
                    with open(plan_path, 'w') as f:
                        json.dump(scene_plan, f, indent=2)

                    scene_count += 1

            logger.info(f"Generated {scene_count} scene plans")
            logger.info("Script 08 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 08 failed: {e}")
            return False

    def _load_databases(self) -> Dict:
        """Load all database files."""
        db_dir = self.base_dir / 'database'
        databases = {}

        db_files = [
            'characters.json', 'character_states.json', 'world_elements.json',
            'plot_threads.json', 'timeline.json'
        ]

        for filename in db_files:
            filepath = db_dir / filename
            if filepath.exists():
                with open(filepath, 'r') as f:
                    key = filename.replace('.json', '')
                    databases[key] = json.load(f)

        return databases

    def _load_chapter_plans(self) -> List[Dict]:
        """Load all chapter plans."""
        plans_dir = self.base_dir / self.config['paths']['output']['chapter_plans']
        plans = []

        if plans_dir.exists():
            for plan_file in sorted(plans_dir.glob('chapter_*_plan.json')):
                with open(plan_file, 'r') as f:
                    plans.append(json.load(f))

        return plans

    def _generate_scene_plan(self, chapter_num: int, scene_num: int, scene_info: Dict,
                            chapter_plan: Dict, databases: Dict) -> Dict:
        """Generate a detailed scene plan."""
        # Get character info
        char_ids = scene_info.get('characters_present', [])
        characters_db = databases.get('characters', {}).get('characters', {})

        char_details = []
        for char_id in char_ids:
            char = characters_db.get(char_id, {})
            if char:
                char_details.append({
                    'id': char_id,
                    'name': char.get('canonical_name', ''),
                    'use_in_narration': char.get('name_variants', {}).get('use_in_narration', ''),
                    'never_use': char.get('name_variants', {}).get('never_use', [])
                })

        prompt = f"""
Create a detailed scene plan (~300 words) for this scene.

SCENE: Chapter {chapter_num}, Scene {scene_num}
SCENE ID: {scene_info.get('scene_id', f'ch{chapter_num:02d}_sc{scene_num:02d}')}

SCENE INFO FROM CHAPTER PLAN:
{json.dumps(scene_info, indent=2)}

CHARACTERS IN SCENE:
{json.dumps(char_details, indent=2)}

CREATE DETAILED SCENE PLAN with:
1. Scene context (time, location, POV, duration, weather)
2. Character details (emotional states entering/exiting, goals, obstacles, knowledge)
3. Scene beats (4-5 beats with word allocation)
4. Consistency requirements
5. Mandatory elements
6. Validation checklist

OUTPUT as JSON:
{{
  "scene_id": "{scene_info.get('scene_id', f'ch{chapter_num:02d}_sc{scene_num:02d}')}",
  "chapter": {chapter_num},
  "scene_number": {scene_num},
  "scene_name": "{scene_info.get('scene_name', 'Untitled')}",
  "word_count_target": {scene_info.get('word_count_target', 800)},
  "pov_character": "{scene_info.get('pov_character', '')}",
  "location": "{scene_info.get('setting', '')}",
  "location_id": "loc_001",
  "timestamp": {{
    "absolute": "Date, Time",
    "story_day": 1,
    "time_of_day": "morning",
    "duration_minutes": 30
  }},
  "weather_atmosphere": "Description",
  "characters_in_scene": [
    {{
      "character_id": "char_001",
      "canonical_name": "Name",
      "use_in_narration": "Name",
      "never_use": [],
      "emotional_state_entering": "State",
      "emotional_state_exiting": "State",
      "emotional_arc": "How emotions change",
      "goal_in_scene": "What they want",
      "obstacle": "What opposes",
      "what_character_knows": [],
      "what_character_learns": [],
      "physical_state": "Description"
    }}
  ],
  "scene_beats": [
    {{
      "beat_number": 1,
      "type": "opening",
      "description": "What happens",
      "emotional_tone": "Tone",
      "word_count": 200
    }}
  ],
  "plot_developments": [],
  "foreshadowing": [],
  "mandatory_elements": [],
  "emotional_tone": "Overall tone",
  "pacing": "slow/moderate/fast",
  "timeline_requirements": {{
    "start_time": "Time",
    "end_time": "Time",
    "duration_minutes": 30
  }},
  "emotional_requirements": {{
    "scene_mood": "Mood",
    "character_arcs": []
  }}
}}

Output valid JSON only. Be specific and actionable.
"""
        return self.model_handler.generate_with_gemini_json(prompt, temperature=0.4)


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 08: Generate Scene Plans")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script08GenerateScenePlans(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
