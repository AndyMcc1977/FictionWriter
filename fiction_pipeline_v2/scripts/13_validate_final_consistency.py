#!/usr/bin/env python3
"""
Script 13: Validate Final Consistency

Purpose: Cross-book validation
Model: Gemini 2.5 Pro
Inputs: All edited chapters, all databases
Outputs: output/validation_reports/final_validation.json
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


class Script13FinalValidation:
    """Final consistency validation implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)
        self.doc_handler = DocumentHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 13: Final Consistency Validation")

            # Load all databases
            databases = self._load_databases()

            # Get all edited chapters
            chapters_dir = self.base_dir / self.config['paths']['output']['chapters']
            chapter_files = sorted(chapters_dir.glob('chapter_*_edited.docx'))

            if not chapter_files:
                # Fall back to draft files
                chapter_files = sorted(chapters_dir.glob('chapter_*_draft.docx'))

            if not chapter_files:
                logger.warning("No chapter files found")
                return True

            # Extract all chapter text
            all_text = []
            for chapter_file in chapter_files:
                text = self.doc_handler.extract_text(chapter_file)
                all_text.append(text)

            combined_text = "\n\n---CHAPTER BREAK---\n\n".join(all_text)

            # Run validation
            logger.info("Running final validation...")
            validation = self._run_final_validation(combined_text, databases)

            # Save result
            output_path = self.base_dir / 'output' / 'validation_reports' / 'final_validation.json'
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w') as f:
                json.dump(validation, f, indent=2)

            # Log summary
            logger.info(f"Final validation status: {validation.get('overall_status', 'UNKNOWN')}")
            logger.info(f"Character consistency: {validation.get('character_consistency', {}).get('score', 'N/A')}%")
            logger.info(f"Timeline consistency: {validation.get('timeline_consistency', {}).get('score', 'N/A')}%")
            logger.info(f"Plot threads resolved: {validation.get('plot_resolution', {}).get('resolved', 'N/A')}")

            logger.info("Script 13 completed")
            return validation.get('overall_status') != 'FAIL'

        except Exception as e:
            logger.error(f"Script 13 failed: {e}")
            return False

    def _load_databases(self) -> Dict:
        """Load all database files."""
        db_dir = self.base_dir / 'database'
        databases = {}

        db_files = ['characters.json', 'plot_threads.json', 'timeline.json', 'world_elements.json']
        for filename in db_files:
            filepath = db_dir / filename
            if filepath.exists():
                with open(filepath, 'r') as f:
                    databases[filename.replace('.json', '')] = json.load(f)

        return databases

    def _run_final_validation(self, combined_text: str, databases: Dict) -> Dict:
        """Run comprehensive final validation."""
        # Get summary data
        char_names = [c.get('canonical_name', '')
                     for c in databases.get('characters', {}).get('characters', {}).values()]

        threads = databases.get('plot_threads', {}).get('plot_threads', {})
        thread_names = [t.get('name', '') for t in threads.values()]

        # Truncate text if too long
        max_chars = 50000
        if len(combined_text) > max_chars:
            combined_text = combined_text[:max_chars] + "\n\n[TRUNCATED FOR VALIDATION]"

        prompt = f"""
Perform comprehensive final validation of this complete manuscript.

MANUSCRIPT (may be truncated):
{combined_text}

CHARACTERS TO VALIDATE:
{', '.join(char_names)}

PLOT THREADS TO VERIFY:
{', '.join(thread_names)}

VALIDATE:
1. Character name consistency across entire book
2. Timeline coherence from start to finish
3. Plot thread completion (all threads resolved)
4. Character arc completion
5. World rule consistency
6. Setup/payoff validation

OUTPUT JSON:
{{
  "overall_status": "PASS/WARNING/FAIL",
  "total_word_count": 0,

  "character_consistency": {{
    "score": 95,
    "issues": [],
    "notes": ""
  }},

  "timeline_consistency": {{
    "score": 95,
    "issues": [],
    "notes": ""
  }},

  "plot_resolution": {{
    "resolved": 5,
    "unresolved": 0,
    "threads_status": []
  }},

  "character_arcs": {{
    "complete": [],
    "incomplete": []
  }},

  "world_consistency": {{
    "violations": [],
    "notes": ""
  }},

  "strengths": [],
  "weaknesses": [],
  "recommendations": []
}}
"""
        return self.model_handler.generate_with_gemini_json(prompt, temperature=0.2)


def main():
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 13: Final Validation")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script13FinalValidation(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
