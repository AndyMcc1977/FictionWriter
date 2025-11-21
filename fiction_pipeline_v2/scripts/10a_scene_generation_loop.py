#!/usr/bin/env python3
"""
Script 10a: Scene Generation Loop

Purpose: Orchestrate scene-by-scene generation with validation
Model: None (orchestration logic)
Inputs: output/chapter_plans/*.json, output/scene_contexts/*.json
Outputs: output/scenes/*.txt, database updates
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler
from modules.consistency_checker import ValidationResult

logger = logging.getLogger(__name__)


class Script10aGenerationLoop:
    """Main scene generation loop implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 10a: Scene Generation Loop")

            # Load chapter plans
            chapter_plans = self._load_chapter_plans()
            logger.info(f"Processing {len(chapter_plans)} chapters")

            # Load databases
            databases = self._load_databases()

            # Initialize scene history if needed
            if 'scene_history' not in databases:
                databases['scene_history'] = {'scene_history': []}

            # Process each chapter
            for chapter_plan in chapter_plans:
                success = self._process_chapter(chapter_plan, databases)
                if not success:
                    logger.error(f"Failed to process chapter {chapter_plan.get('chapter_number')}")
                    return False

            # Log usage stats
            self.model_handler.log_usage_summary()

            logger.info("Script 10a completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 10a failed: {e}")
            import traceback
            traceback.print_exc()
            return False

    def _load_chapter_plans(self) -> List[Dict]:
        """Load all chapter plans."""
        plans_dir = self.base_dir / self.config['paths']['output']['chapter_plans']
        plans = []

        for plan_file in sorted(plans_dir.glob('chapter_*_plan.json')):
            with open(plan_file, 'r') as f:
                plans.append(json.load(f))

        return plans

    def _load_databases(self) -> Dict:
        """Load all database files."""
        db_dir = self.base_dir / 'database'
        databases = {}

        db_files = [
            'characters.json', 'character_states.json', 'world_elements.json',
            'plot_threads.json', 'timeline.json', 'relationships.json',
            'scene_history.json'
        ]

        for filename in db_files:
            filepath = db_dir / filename
            if filepath.exists():
                with open(filepath, 'r') as f:
                    key = filename.replace('.json', '')
                    databases[key] = json.load(f)
            else:
                key = filename.replace('.json', '')
                if key in ['scene_history']:
                    databases[key] = {'scene_history': []}
                elif key == 'character_states':
                    databases[key] = {'character_states': {}}
                else:
                    databases[key] = {}

        return databases

    def _save_databases(self, databases: Dict) -> None:
        """Save all database files."""
        db_dir = self.base_dir / 'database'

        for key, data in databases.items():
            filepath = db_dir / f"{key}.json"
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)

    def _process_chapter(self, chapter_plan: Dict, databases: Dict) -> bool:
        """Process all scenes in a chapter."""
        chapter_num = chapter_plan.get('chapter_number', 0)
        logger.info(f"Processing Chapter {chapter_num}")

        # Build chapter starting context
        from modules.context_builder import ContextBuilder
        context_builder = ContextBuilder(self.base_dir)
        chapter_context = context_builder.build_chapter_starting_context(chapter_num, databases)

        # Initialize conversation for this chapter
        conversation_history = [{
            "role": "user",
            "content": chapter_context
        }]

        chapter_scenes = []
        scenes = chapter_plan.get('scenes', [])

        for scene in scenes:
            scene_id = scene.get('scene_id', f"ch{chapter_num:02d}_sc{scene.get('scene_number', 0):02d}")
            logger.info(f"  Generating {scene_id}...")

            # Load scene context
            scene_context = self._load_scene_context(scene_id)
            if not scene_context:
                logger.warning(f"No context found for {scene_id}, using scene plan")
                scene_context = {'scene_id': scene_id, 'scene_plan': scene}

            # Build scene request
            scene_request = self._build_scene_request(scene, scene_context)
            conversation_history.append({
                "role": "user",
                "content": scene_request
            })

            # Generate scene prose (Claude)
            logger.info(f"    Claude: Generating draft...")
            scene_text = self._generate_scene_prose(conversation_history)

            # Add to conversation
            conversation_history.append({
                "role": "assistant",
                "content": scene_text
            })

            # Validate scene (Gemini)
            logger.info(f"    Gemini: Validating...")
            validation = self._validate_scene(scene_text, scene_context)

            # Handle validation with feedback loop
            retry_count = 0
            max_retries = self.config.get('stage_config', {}).get('10_generation', {}).get('max_retries', 2)

            while validation.has_critical_errors() and retry_count < max_retries:
                logger.warning(f"    Validation failed, regenerating (attempt {retry_count + 1})...")

                # Build rewrite request with changes
                rewrite_request = self._build_rewrite_request(validation)
                conversation_history.append({
                    "role": "user",
                    "content": rewrite_request
                })

                # Regenerate
                scene_text = self._generate_scene_prose(conversation_history)

                # Update conversation
                conversation_history[-1] = {
                    "role": "assistant",
                    "content": scene_text
                }

                # Revalidate
                validation = self._validate_scene(scene_text, scene_context)
                retry_count += 1

            # Save scene
            self._save_scene(scene_id, scene_text)
            self._save_validation(scene_id, validation)

            # Update databases
            self._update_databases(scene_id, scene_text, scene, databases)

            chapter_scenes.append(scene_text)

            # Rate limit
            delay = self.config.get('stage_config', {}).get('10_generation', {}).get('rate_limit_delay', 1)
            time.sleep(delay)

        # Save chapter
        self._save_chapter(chapter_num, chapter_scenes)

        # Save updated databases
        self._save_databases(databases)

        logger.info(f"Chapter {chapter_num} complete ({len(chapter_scenes)} scenes)")
        return True

    def _load_scene_context(self, scene_id: str) -> Dict:
        """Load scene context."""
        context_path = self.base_dir / self.config['paths']['output']['scene_contexts'] / f"{scene_id}_context.json"
        if context_path.exists():
            with open(context_path, 'r') as f:
                return json.load(f)
        return {}

    def _build_scene_request(self, scene_plan: Dict, scene_context: Dict) -> str:
        """Build the prompt for scene generation."""
        # Load style guide
        style_path = self.base_dir / self.config['paths']['input']['style']
        if style_path.exists():
            with open(style_path, 'r', encoding='utf-8') as f:
                style_guide = f.read()
        else:
            style_guide = "Write in engaging, immersive prose."

        # Format character names
        char_ref = scene_context.get('character_reference', [])
        char_names_text = self._format_character_names(char_ref)

        prompt = f"""
Write Scene {scene_plan.get('scene_number', 1)}: {scene_plan.get('scene_name', 'Untitled')}

=== WRITING STYLE ===
{style_guide}

=== CHARACTER NAME REFERENCE (CRITICAL - ENFORCE STRICTLY) ===
{char_names_text}

=== SCENE CONTEXT ===
Location: {scene_plan.get('setting', 'Unknown')}
Time: {scene_context.get('timeline_position', {}).get('absolute', 'Unknown')}
POV: {scene_plan.get('pov_character', 'Unknown')}

=== SCENE SUMMARY ===
{scene_context.get('scene_history_summary', 'Beginning of story')}

=== SCENE STRUCTURE ===
Goal: {scene_plan.get('scene_goal', 'Unknown')}
Conflict: {scene_plan.get('conflict', 'Unknown')}
Outcome: {scene_plan.get('outcome', 'Unknown')}
Emotional tone: {scene_plan.get('emotional_tone', 'neutral')}

=== WRITE THE SCENE ===
Target: {scene_plan.get('word_count_target', 800)} words

Write immersive fiction with rich sensory details, character voice consistency, and smooth prose.

Begin:
"""
        return prompt

    def _format_character_names(self, char_ref: List[Dict]) -> str:
        """Format character name rules."""
        lines = []
        for char in char_ref:
            name = char.get('canonical_name', '')
            narration = char.get('use_in_narration', name)
            never = char.get('never_use', [])

            lines.append(f"- {name}:")
            lines.append(f"  Use in narration: '{narration}'")
            if never:
                lines.append(f"  NEVER use: {', '.join(never)}")

        return "\n".join(lines) if lines else "No specific name requirements"

    def _generate_scene_prose(self, conversation_history: List[Dict]) -> str:
        """Generate scene prose using Claude."""
        temperature = self.config.get('claude', {}).get('temperature', {}).get('scene_generation', 0.8)
        return self.model_handler.generate_with_claude(
            conversation_history,
            temperature=temperature,
            max_tokens=16000
        )

    def _validate_scene(self, scene_text: str, scene_context: Dict) -> ValidationResult:
        """Validate scene using Gemini."""
        from scripts._10c_validate_scene import validate_scene_with_gemini
        return validate_scene_with_gemini(self.model_handler, scene_text, scene_context)

    def _build_rewrite_request(self, validation: ValidationResult) -> str:
        """Build request for Claude to rewrite with specific changes."""
        changes_text = []
        for change in validation.changes:
            changes_text.append(f"""
- {change.type}:
  Current: "{change.current_text}"
  Change to: "{change.required_change}"
  Reason: {change.reason}
""")

        return f"""
Your scene needs revision. Please rewrite it incorporating these specific changes:

CHANGES REQUIRED:
{''.join(changes_text)}

INSTRUCTIONS:
1. Make ALL changes exactly as specified
2. PRESERVE everything that's working well
3. Keep the same scene structure and word count

OUTPUT: The complete revised scene.
"""

    def _save_scene(self, scene_id: str, scene_text: str) -> None:
        """Save scene text."""
        output_dir = self.base_dir / self.config['paths']['output']['scenes']
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{scene_id}.txt"
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(scene_text)

    def _save_validation(self, scene_id: str, validation: ValidationResult) -> None:
        """Save validation result."""
        output_dir = self.base_dir / 'output' / 'validation_reports' / 'scene_validations'
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{scene_id}_validation.json"
        with open(output_path, 'w') as f:
            json.dump(validation.to_dict(), f, indent=2)

    def _save_chapter(self, chapter_num: int, scenes: List[str]) -> None:
        """Save assembled chapter."""
        from modules.document_handler import DocumentHandler
        doc_handler = DocumentHandler(self.config)

        output_dir = self.base_dir / self.config['paths']['output']['chapters']
        output_dir.mkdir(parents=True, exist_ok=True)

        doc_handler.save_chapter(chapter_num, scenes, output_dir)

    def _update_databases(self, scene_id: str, scene_text: str, scene_plan: Dict, databases: Dict) -> None:
        """Update databases after scene generation."""
        # Add to scene history
        scene_entry = {
            'scene_id': scene_id,
            'chapter': scene_plan.get('chapter', 1),
            'scene_number': scene_plan.get('scene_number', 1),
            'scene_name': scene_plan.get('scene_name', 'Untitled'),
            'characters_present': scene_plan.get('characters_present', []),
            'what_happened': [scene_plan.get('outcome', 'Scene completed')],
            'word_count': len(scene_text.split())
        }

        if 'scene_history' not in databases:
            databases['scene_history'] = {'scene_history': []}
        databases['scene_history']['scene_history'].append(scene_entry)


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 10a: Scene Generation Loop")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script10aGenerationLoop(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
