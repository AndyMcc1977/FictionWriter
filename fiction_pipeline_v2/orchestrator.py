#!/usr/bin/env python3
"""
Fiction Pipeline v2.0 - Orchestrator

Main entry point for the fiction writing pipeline.
Transforms a 6,000-word outline into a 50,000+ word novel.

Usage:
    python orchestrator.py --full                    # Run complete pipeline
    python orchestrator.py --stage extraction       # Run specific stage
    python orchestrator.py --from-stage generation  # Resume from stage
"""

import os
import sys
import time
import yaml
import logging
import argparse
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

# Add to path
sys.path.insert(0, str(Path(__file__).parent))

from modules.model_handler import ModelHandler

# Configure logging
def setup_logging(log_dir: Path) -> None:
    """Setup logging configuration."""
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / 'pipeline.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )

logger = logging.getLogger(__name__)


class FictionPipelineOrchestrator:
    """Main orchestrator for the fiction writing pipeline."""

    def __init__(self, config_path: str = "config/pipeline_config.yaml"):
        self.base_dir = Path(__file__).parent
        self.config = self._load_config(config_path)

        # Setup logging
        log_dir = self.base_dir / self.config['paths']['output']['logs']
        setup_logging(log_dir)

        # Define pipeline stages
        self.stages = {
            'validation': ['01_validate_inputs'],
            'extraction': [
                '02_extract_story_elements',
                '03_build_character_database',
                '04_build_world_database',
                '05_analyze_plot_structure',
                '06_create_timeline'
            ],
            'planning': [
                '07_generate_chapter_plans',
                '08_generate_scene_plans',
                '09_prepare_scene_contexts'
            ],
            'generation': ['10a_scene_generation_loop'],
            'polish': [
                '11_validate_chapters',
                '12_edit_chapters',
                '13_validate_final_consistency'
            ],
            'assembly': [
                '14_assemble_manuscript',
                '15_generate_reports'
            ]
        }

        self.stage_order = ['validation', 'extraction', 'planning', 'generation', 'polish', 'assembly']

    def _load_config(self, config_path: str) -> Dict:
        """Load configuration file."""
        config_file = self.base_dir / config_path
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_file}")

        with open(config_file, 'r') as f:
            return yaml.safe_load(f)

    def run_full_pipeline(self) -> bool:
        """Run the complete pipeline from start to finish."""
        start_time = time.time()
        logger.info("=" * 60)
        logger.info("FICTION PIPELINE v2.0 - STARTING FULL RUN")
        logger.info("=" * 60)

        success = True
        for stage_name in self.stage_order:
            if not self.run_stage(stage_name):
                logger.error(f"Pipeline failed at stage: {stage_name}")
                success = False
                break

        elapsed = time.time() - start_time
        hours = int(elapsed // 3600)
        minutes = int((elapsed % 3600) // 60)

        logger.info("=" * 60)
        if success:
            logger.info(f"PIPELINE COMPLETED SUCCESSFULLY")
        else:
            logger.info(f"PIPELINE FAILED")
        logger.info(f"Total time: {hours}h {minutes}m")
        logger.info("=" * 60)

        return success

    def run_stage(self, stage_name: str) -> bool:
        """Run a specific pipeline stage."""
        if stage_name not in self.stages:
            logger.error(f"Unknown stage: {stage_name}")
            return False

        scripts = self.stages[stage_name]
        logger.info(f"\n{'=' * 40}")
        logger.info(f"STAGE: {stage_name.upper()}")
        logger.info(f"Scripts: {len(scripts)}")
        logger.info(f"{'=' * 40}")

        for script_name in scripts:
            if not self._run_script(script_name):
                return False

        return True

    def run_from_stage(self, start_stage: str) -> bool:
        """Run pipeline from a specific stage onwards."""
        if start_stage not in self.stage_order:
            logger.error(f"Unknown stage: {start_stage}")
            return False

        start_index = self.stage_order.index(start_stage)
        stages_to_run = self.stage_order[start_index:]

        logger.info(f"Running from stage: {start_stage}")
        logger.info(f"Stages to run: {stages_to_run}")

        for stage_name in stages_to_run:
            if not self.run_stage(stage_name):
                return False

        return True

    def _run_script(self, script_name: str) -> bool:
        """Run an individual script."""
        logger.info(f"\nRunning: {script_name}")

        script_path = self.base_dir / 'scripts' / f"{script_name}.py"
        if not script_path.exists():
            logger.error(f"Script not found: {script_path}")
            return False

        try:
            # Import and run script
            import importlib.util
            spec = importlib.util.spec_from_file_location(script_name, script_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Get class name
            class_name = self._get_class_name(script_name)
            script_class = getattr(module, class_name)

            # Run
            script = script_class(self.config)
            success = script.run()

            if success:
                logger.info(f"  {script_name}: SUCCESS")
            else:
                logger.error(f"  {script_name}: FAILED")

            return success

        except Exception as e:
            logger.error(f"  {script_name}: ERROR - {e}")
            import traceback
            traceback.print_exc()
            return False

    def _get_class_name(self, script_name: str) -> str:
        """Get class name from script name."""
        # Convert 01_validate_inputs -> Script01ValidateInputs
        parts = script_name.split('_')
        num = parts[0]
        name_parts = parts[1:]

        class_name = f"Script{num}"
        for part in name_parts:
            class_name += part.capitalize()

        return class_name

    def show_status(self) -> None:
        """Show current pipeline status."""
        logger.info("\nPIPELINE STATUS")
        logger.info("=" * 40)

        # Check input files
        outline_path = self.base_dir / self.config['paths']['input']['outline']
        style_path = self.base_dir / self.config['paths']['input']['style']

        logger.info(f"Outline: {'EXISTS' if outline_path.exists() else 'MISSING'}")
        logger.info(f"Style guide: {'EXISTS' if style_path.exists() else 'MISSING'}")

        # Check databases
        db_dir = self.base_dir / 'database'
        for db_name in ['characters', 'world_elements', 'plot_threads', 'timeline']:
            db_path = db_dir / f"{db_name}.json"
            logger.info(f"{db_name}: {'EXISTS' if db_path.exists() else 'NOT CREATED'}")

        # Check output
        chapters_dir = self.base_dir / self.config['paths']['output']['chapters']
        chapter_files = list(chapters_dir.glob('chapter_*.docx')) if chapters_dir.exists() else []
        logger.info(f"Chapters generated: {len(chapter_files)}")

        # Check final
        final_dir = self.base_dir / self.config['paths']['output']['final_manuscript']
        final_files = list(final_dir.glob('*_complete.docx')) if final_dir.exists() else []
        logger.info(f"Final manuscript: {'EXISTS' if final_files else 'NOT CREATED'}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Fiction Pipeline v2.0 - Automated Novel Generation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python orchestrator.py --full                    Run complete pipeline
  python orchestrator.py --stage extraction       Run extraction stage only
  python orchestrator.py --from-stage generation  Resume from generation
  python orchestrator.py --status                 Show pipeline status
        """
    )

    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml",
                       help="Path to configuration file")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--full", action="store_true",
                      help="Run complete pipeline")
    group.add_argument("--stage", type=str,
                      choices=['validation', 'extraction', 'planning', 'generation', 'polish', 'assembly'],
                      help="Run specific stage")
    group.add_argument("--from-stage", type=str, dest="from_stage",
                      choices=['validation', 'extraction', 'planning', 'generation', 'polish', 'assembly'],
                      help="Run from stage onwards")
    group.add_argument("--status", action="store_true",
                      help="Show pipeline status")

    args = parser.parse_args()

    try:
        orchestrator = FictionPipelineOrchestrator(args.config)

        if args.status:
            orchestrator.show_status()
            sys.exit(0)

        if args.full:
            success = orchestrator.run_full_pipeline()
        elif args.stage:
            success = orchestrator.run_stage(args.stage)
        elif args.from_stage:
            success = orchestrator.run_from_stage(args.from_stage)
        else:
            parser.print_help()
            sys.exit(1)

        sys.exit(0 if success else 1)

    except Exception as e:
        logger.error(f"Pipeline error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
