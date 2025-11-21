#!/usr/bin/env python3
"""
Script 01: Validate Inputs

Purpose: Validate all input files exist and are properly formatted
Model: None (Python logic)
Inputs: input/story_outline.txt, input/writing_style.txt
Outputs: output/logs/01_validation_report.json
"""

import os
import sys
import re
import json
import logging
from pathlib import Path
from typing import Dict, Any

sys.path.append(str(Path(__file__).parent.parent))

logger = logging.getLogger(__name__)


class Script01ValidateInputs:
    """Input validation implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 01: Validate Inputs")

            validation_report = {
                'status': 'PASS',
                'checks': {}
            }

            # Check outline
            outline_result = self.validate_outline()
            validation_report['checks']['outline'] = outline_result
            if not outline_result['valid']:
                validation_report['status'] = 'FAIL'

            # Check style guide
            style_result = self.validate_style_guide()
            validation_report['checks']['style_guide'] = style_result
            if not style_result['valid']:
                validation_report['status'] = 'FAIL'

            # Check API keys
            api_result = self.validate_api_keys()
            validation_report['checks']['api_keys'] = api_result
            if not api_result['valid']:
                validation_report['status'] = 'FAIL'

            # Check config
            config_result = self.validate_config()
            validation_report['checks']['config'] = config_result
            if not config_result['valid']:
                validation_report['status'] = 'FAIL'

            # Save report
            report_path = self.base_dir / 'output' / 'logs' / '01_validation_report.json'
            report_path.parent.mkdir(parents=True, exist_ok=True)
            with open(report_path, 'w') as f:
                json.dump(validation_report, f, indent=2)

            if validation_report['status'] == 'PASS':
                logger.info("Script 01 completed successfully - all inputs valid")
                return True
            else:
                logger.error("Script 01 failed - validation errors found")
                for check_name, result in validation_report['checks'].items():
                    if not result['valid']:
                        logger.error(f"  {check_name}: {result.get('error', 'Invalid')}")
                return False

        except Exception as e:
            logger.error(f"Script 01 failed: {e}")
            return False

    def validate_outline(self) -> Dict[str, Any]:
        """Validate story outline."""
        outline_path = self.base_dir / self.config['paths']['input']['outline']

        if not outline_path.exists():
            return {"valid": False, "error": f"Outline file not found: {outline_path}"}

        with open(outline_path, 'r', encoding='utf-8') as f:
            text = f.read()

        word_count = len(text.split())

        # Check word count
        min_words = self.config.get('stage_config', {}).get('01_validate', {}).get('min_outline_words', 5000)
        max_words = self.config.get('stage_config', {}).get('01_validate', {}).get('max_outline_words', 10000)

        if word_count < min_words:
            return {"valid": False, "error": f"Outline too short: {word_count} words (min: {min_words})"}
        if word_count > max_words:
            return {"valid": False, "error": f"Outline too long: {word_count} words (max: {max_words})"}

        # Check for chapter markers
        chapter_patterns = [
            r'^\s*CHAPTER\s+\d+',
            r'^\s*Chapter\s+\d+',
            r'^\s*#{1,6}\s*Chapter\s+\d+'
        ]

        chapter_count = 0
        for pattern in chapter_patterns:
            matches = re.findall(pattern, text, re.MULTILINE | re.IGNORECASE)
            chapter_count = max(chapter_count, len(matches))

        min_chapters = self.config.get('stage_config', {}).get('01_validate', {}).get('min_chapters', 10)
        if chapter_count < min_chapters:
            return {"valid": False, "error": f"Too few chapters: {chapter_count} (min: {min_chapters})"}

        return {
            "valid": True,
            "word_count": word_count,
            "chapter_count": chapter_count
        }

    def validate_style_guide(self) -> Dict[str, Any]:
        """Validate writing style guide."""
        style_path = self.base_dir / self.config['paths']['input']['style']

        if not style_path.exists():
            return {"valid": False, "error": f"Style guide not found: {style_path}"}

        with open(style_path, 'r', encoding='utf-8') as f:
            text = f.read()

        word_count = len(text.split())

        if word_count < 100:
            return {"valid": False, "error": f"Style guide too short: {word_count} words"}

        return {
            "valid": True,
            "word_count": word_count
        }

    def validate_api_keys(self) -> Dict[str, Any]:
        """Validate API keys are set."""
        anthropic_key = os.environ.get('ANTHROPIC_API_KEY')
        google_key = os.environ.get('GOOGLE_API_KEY')

        errors = []
        if not anthropic_key:
            errors.append("ANTHROPIC_API_KEY not set")
        if not google_key:
            errors.append("GOOGLE_API_KEY not set")

        if errors:
            return {"valid": False, "error": "; ".join(errors)}

        return {"valid": True}

    def validate_config(self) -> Dict[str, Any]:
        """Validate configuration."""
        required_sections = ['paths', 'stage_config', 'validation']

        missing = []
        for section in required_sections:
            if section not in self.config:
                missing.append(section)

        if missing:
            return {"valid": False, "error": f"Missing config sections: {missing}"}

        return {"valid": True}


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 01: Validate Inputs")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    # Setup logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    # Load config
    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    # Run script
    script = Script01ValidateInputs(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
