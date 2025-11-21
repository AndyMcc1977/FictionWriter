#!/usr/bin/env python3
"""
Script 07: Generate Chapter Plans

Purpose: Generate detailed 1,000-word plans for each chapter
Model: Gemini 2.5 Pro
Inputs: input/story_outline.txt, all database files
Outputs: output/chapter_plans/chapter_XX_plan.json
"""

import os
import sys
import re
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler

logger = logging.getLogger(__name__)


class Script07GenerateChapterPlans:
    """Chapter plan generation implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 07: Generate Chapter Plans")

            # Load all databases
            databases = self._load_databases()

            # Load outline
            outline_path = self.base_dir / self.config['paths']['input']['outline']
            with open(outline_path, 'r', encoding='utf-8') as f:
                outline_text = f.read()

            # Extract chapters from outline
            chapters = self._extract_chapters(outline_text)
            logger.info(f"Found {len(chapters)} chapters in outline")

            # Generate plan for each chapter
            output_dir = self.base_dir / self.config['paths']['output']['chapter_plans']
            output_dir.mkdir(parents=True, exist_ok=True)

            previous_summary = ""
            for i, chapter_outline in enumerate(chapters, 1):
                logger.info(f"Generating plan for Chapter {i}...")
                plan = self._generate_chapter_plan(
                    i, chapter_outline, databases, previous_summary
                )

                # Save plan
                plan_path = output_dir / f"chapter_{i:02d}_plan.json"
                with open(plan_path, 'w') as f:
                    json.dump(plan, f, indent=2)

                # Update summary for next chapter
                previous_summary += f"\nChapter {i}: {plan.get('chapter_summary', '')}"

            logger.info(f"Generated {len(chapters)} chapter plans")
            logger.info("Script 07 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 07 failed: {e}")
            return False

    def _load_databases(self) -> Dict:
        """Load all database files."""
        db_dir = self.base_dir / 'database'
        databases = {}

        db_files = [
            'characters.json', 'world_elements.json', 'plot_threads.json',
            'timeline.json', 'extracted_elements.json'
        ]

        for filename in db_files:
            filepath = db_dir / filename
            if filepath.exists():
                with open(filepath, 'r') as f:
                    key = filename.replace('.json', '')
                    databases[key] = json.load(f)

        return databases

    def _extract_chapters(self, outline_text: str) -> List[str]:
        """Extract chapter content from outline."""
        # Split by chapter markers
        patterns = [
            r'CHAPTER\s+\d+[:\s]*',
            r'Chapter\s+\d+[:\s]*',
            r'#{1,3}\s*Chapter\s+\d+[:\s]*'
        ]

        for pattern in patterns:
            parts = re.split(pattern, outline_text, flags=re.IGNORECASE)
            if len(parts) > 1:
                # Remove empty first part
                chapters = [p.strip() for p in parts[1:] if p.strip()]
                return chapters

        # Fallback: split by double newlines and group
        paragraphs = outline_text.split('\n\n')
        chunk_size = max(1, len(paragraphs) // 18)  # Aim for ~18 chapters
        chapters = []
        for i in range(0, len(paragraphs), chunk_size):
            chapter = '\n\n'.join(paragraphs[i:i+chunk_size])
            if chapter.strip():
                chapters.append(chapter)

        return chapters

    def _generate_chapter_plan(self, chapter_num: int, chapter_outline: str,
                              databases: Dict, previous_summary: str) -> Dict:
        """Generate a detailed chapter plan."""
        # Get relevant characters
        char_names = [c.get('canonical_name', '')
                     for c in databases.get('characters', {}).get('characters', {}).values()]

        # Get active plot threads
        threads = databases.get('plot_threads', {}).get('plot_threads', {})
        active_threads = [t.get('name', '') for t in threads.values()
                        if t.get('status') == 'active']

        prompt = f"""
Create a detailed chapter plan (~1000 words) for Chapter {chapter_num}.

CHAPTER OUTLINE:
{chapter_outline}

CHARACTERS:
{', '.join(char_names[:10])}

ACTIVE PLOT THREADS:
{', '.join(active_threads)}

PREVIOUS CHAPTERS SUMMARY:
{previous_summary if previous_summary else 'This is the first chapter'}

CREATE DETAILED CHAPTER PLAN with:
1. Chapter info (number, title, word count target ~3000, POV, setting)
2. Chapter goals (what it accomplishes, plot advancement, character development)
3. Scene breakdown (3-4 scenes, each ~800-1000 words)
4. For each scene: name, setting, time, characters, structure, key details
5. Chapter summary (100-150 words)
6. Emotional arc
7. Chapter end hook

OUTPUT as JSON:
{{
  "chapter_number": {chapter_num},
  "chapter_title": "Title",
  "word_count_target": 3000,
  "pov_character": "Character name",
  "primary_setting": "Location",
  "chapter_goals": {{
    "accomplishes": "What chapter achieves",
    "plot_advancement": "How plot moves",
    "character_development": "Character growth"
  }},
  "scenes": [
    {{
      "scene_number": 1,
      "scene_name": "Scene Name",
      "scene_id": "ch{chapter_num:02d}_sc01",
      "word_count_target": 1000,
      "setting": "Location",
      "time": "Time of day",
      "characters_present": ["char_001"],
      "pov_character": "char_001",
      "scene_goal": "What character wants",
      "conflict": "What opposes them",
      "outcome": "What happens",
      "emotional_tone": "Tone",
      "key_details": [],
      "plot_threads_advanced": [],
      "foreshadowing": []
    }}
  ],
  "chapter_summary": "100-150 word summary",
  "emotional_arc": "How emotions progress",
  "chapter_end_hook": "How it ends/setup for next",
  "consistency_checklist": {{
    "character_names_to_use": [],
    "timeline_requirements": "",
    "established_facts": []
  }}
}}

Output valid JSON only. Be detailed.
"""
        return self.model_handler.generate_with_gemini_json(prompt, temperature=0.5)


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 07: Generate Chapter Plans")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script07GenerateChapterPlans(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
