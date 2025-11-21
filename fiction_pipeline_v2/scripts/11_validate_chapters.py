#!/usr/bin/env python3
"""
Script 11: Validate Chapters

Purpose: Validate assembled chapters (cross-scene validation)
Model: Gemini 2.5 Pro
Inputs: Assembled chapters, databases
Outputs: output/validation_reports/chapter_validations/*.json
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler
from modules.document_handler import DocumentHandler

logger = logging.getLogger(__name__)


class Script11ValidateChapters:
    """Chapter validation implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)
        self.doc_handler = DocumentHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 11: Validate Chapters")

            # Load databases
            databases = self._load_databases()

            # Get chapter files
            chapters_dir = self.base_dir / self.config['paths']['output']['chapters']
            chapter_files = sorted(chapters_dir.glob('chapter_*_draft.docx'))

            if not chapter_files:
                logger.warning("No chapter files found to validate")
                return True

            # Output directory
            output_dir = self.base_dir / 'output' / 'validation_reports' / 'chapter_validations'
            output_dir.mkdir(parents=True, exist_ok=True)

            # Validate each chapter
            all_passed = True
            for chapter_file in chapter_files:
                chapter_num = int(chapter_file.stem.split('_')[1])
                logger.info(f"Validating Chapter {chapter_num}...")

                # Extract text
                chapter_text = self.doc_handler.extract_text(chapter_file)

                # Validate
                validation = self._validate_chapter(chapter_num, chapter_text, databases)

                # Save result
                output_path = output_dir / f"chapter_{chapter_num:02d}_validation.json"
                with open(output_path, 'w') as f:
                    json.dump(validation, f, indent=2)

                if validation.get('status') == 'FAIL':
                    all_passed = False
                    logger.warning(f"  Chapter {chapter_num}: FAILED")
                else:
                    logger.info(f"  Chapter {chapter_num}: {validation.get('status')}")

            logger.info("Script 11 completed")
            return all_passed

        except Exception as e:
            logger.error(f"Script 11 failed: {e}")
            return False

    def _load_databases(self) -> Dict:
        """Load database files."""
        db_dir = self.base_dir / 'database'
        databases = {}

        for filename in ['characters.json', 'plot_threads.json', 'timeline.json']:
            filepath = db_dir / filename
            if filepath.exists():
                with open(filepath, 'r') as f:
                    databases[filename.replace('.json', '')] = json.load(f)

        return databases

    def _validate_chapter(self, chapter_num: int, chapter_text: str, databases: Dict) -> Dict:
        """Validate a chapter using Gemini."""
        # Get character names for validation
        char_names = [c.get('canonical_name', '')
                     for c in databases.get('characters', {}).get('characters', {}).values()]

        prompt = f"""
Validate this chapter for consistency and quality.

CHAPTER {chapter_num}:
{chapter_text[:15000]}

CHARACTER NAMES TO CHECK:
{', '.join(char_names[:15])}

VALIDATE:
1. Scene transitions - Are they smooth?
2. Emotional arc - Does it flow naturally?
3. Timeline - Is it consistent within chapter?
4. Character consistency - Same traits throughout?
5. Plot advancement - Does chapter move story forward?

OUTPUT JSON:
{{
  "chapter": {chapter_num},
  "status": "PASS/WARNING/FAIL",
  "word_count": {len(chapter_text.split())},
  "checks": {{
    "transitions": {{"status": "PASS/WARNING/FAIL", "notes": ""}},
    "emotional_arc": {{"status": "PASS/WARNING/FAIL", "notes": ""}},
    "timeline": {{"status": "PASS/WARNING/FAIL", "notes": ""}},
    "character_consistency": {{"status": "PASS/WARNING/FAIL", "notes": ""}},
    "plot_advancement": {{"status": "PASS/WARNING/FAIL", "notes": ""}}
  }},
  "issues": [],
  "strengths": [],
  "recommendations": []
}}
"""
        return self.model_handler.generate_with_gemini_json(prompt, temperature=0.2)


def main():
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 11: Validate Chapters")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script11ValidateChapters(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
