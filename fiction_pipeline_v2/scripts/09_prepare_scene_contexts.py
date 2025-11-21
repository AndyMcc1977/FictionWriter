#!/usr/bin/env python3
"""
Script 09: Prepare Scene Contexts

Purpose: Assemble complete context for each scene prose generation
Model: None (Python data assembly)
Inputs: output/scene_plans/*.json, all database files, input/writing_style.txt
Outputs: output/scene_contexts/chapter_XX_scene_YY_context.json
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.context_builder import ContextBuilder

logger = logging.getLogger(__name__)


class Script09PrepareContexts:
    """Scene context preparation implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.context_builder = ContextBuilder(self.base_dir)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 09: Prepare Scene Contexts")

            # Load databases
            databases = self._load_databases()

            # Load scene plans
            scene_plans = self._load_scene_plans()
            logger.info(f"Loaded {len(scene_plans)} scene plans")

            # Load writing style
            style_path = self.base_dir / self.config['paths']['input']['style']
            with open(style_path, 'r', encoding='utf-8') as f:
                writing_style = f.read()

            # Output directory
            output_dir = self.base_dir / self.config['paths']['output']['scene_contexts']
            output_dir.mkdir(parents=True, exist_ok=True)

            # Prepare context for each scene
            for scene_plan in scene_plans:
                scene_id = scene_plan.get('scene_id', 'unknown')
                logger.info(f"Preparing context for {scene_id}...")

                # Build context
                context = self.context_builder.build_scene_context(
                    scene_id, scene_plan, databases
                )

                # Add writing style
                context['writing_style'] = writing_style

                # Save
                context_path = output_dir / f"{scene_id}_context.json"
                with open(context_path, 'w') as f:
                    json.dump(context, f, indent=2)

            logger.info(f"Prepared {len(scene_plans)} scene contexts")
            logger.info("Script 09 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 09 failed: {e}")
            return False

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
                # Initialize empty database
                key = filename.replace('.json', '')
                if key == 'scene_history':
                    databases[key] = {'scene_history': []}
                elif key == 'character_states':
                    databases[key] = {'character_states': {}}
                elif key == 'relationships':
                    databases[key] = {'relationships': {}}
                else:
                    databases[key] = {}

        return databases

    def _load_scene_plans(self) -> List[Dict]:
        """Load all scene plans in order."""
        plans_dir = self.base_dir / self.config['paths']['output']['scene_plans']
        plans = []

        if plans_dir.exists():
            for plan_file in sorted(plans_dir.glob('*_plan.json')):
                with open(plan_file, 'r') as f:
                    plans.append(json.load(f))

        return plans


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 09: Prepare Scene Contexts")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script09PrepareContexts(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
