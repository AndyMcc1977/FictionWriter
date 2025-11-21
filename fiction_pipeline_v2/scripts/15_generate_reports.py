#!/usr/bin/env python3
"""
Script 15: Generate Reports

Purpose: Create reference documents and reports
Model: Minimal (mostly formatting)
Inputs: All databases, validation reports, final manuscript
Outputs: output/final_manuscript/*.html, *.json
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

sys.path.append(str(Path(__file__).parent.parent))

logger = logging.getLogger(__name__)


class Script15GenerateReports:
    """Report generation implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 15: Generate Reports")

            output_dir = self.base_dir / self.config['paths']['output']['final_manuscript']
            output_dir.mkdir(parents=True, exist_ok=True)

            # Load data
            databases = self._load_databases()
            validations = self._load_validations()
            usage_stats = self._get_usage_stats()

            # Generate generation report
            report = self._generate_report(databases, validations, usage_stats)
            report_path = output_dir / 'generation_report.html'
            self._save_html_report(report, report_path)
            logger.info(f"Generated report: {report_path}")

            # Generate character reference
            char_ref = self._generate_character_reference(databases)
            char_path = output_dir / 'character_reference.json'
            with open(char_path, 'w') as f:
                json.dump(char_ref, f, indent=2)
            logger.info(f"Generated character reference: {char_path}")

            # Generate timeline document
            timeline = self._generate_timeline_doc(databases)
            timeline_path = output_dir / 'timeline.json'
            with open(timeline_path, 'w') as f:
                json.dump(timeline, f, indent=2)
            logger.info(f"Generated timeline: {timeline_path}")

            logger.info("Script 15 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 15 failed: {e}")
            return False

    def _load_databases(self) -> Dict:
        """Load database files."""
        db_dir = self.base_dir / 'database'
        databases = {}

        for filename in db_dir.glob('*.json'):
            with open(filename, 'r') as f:
                databases[filename.stem] = json.load(f)

        return databases

    def _load_validations(self) -> Dict:
        """Load validation reports."""
        val_dir = self.base_dir / 'output' / 'validation_reports'
        validations = {}

        final_path = val_dir / 'final_validation.json'
        if final_path.exists():
            with open(final_path, 'r') as f:
                validations['final'] = json.load(f)

        return validations

    def _get_usage_stats(self) -> Dict:
        """Get API usage statistics (if available)."""
        # Would be populated by model_handler during run
        return {
            'claude': {'calls': 0, 'cost': 0.0},
            'gemini': {'calls': 0, 'cost': 0.0},
            'total_cost': 0.0
        }

    def _generate_report(self, databases: Dict, validations: Dict, usage: Dict) -> Dict:
        """Generate the main report data."""
        # Count scenes and chapters
        scene_history = databases.get('scene_history', {}).get('scene_history', [])
        num_scenes = len(scene_history)
        num_chapters = len(set(s.get('chapter', 0) for s in scene_history))

        # Count characters
        characters = databases.get('characters', {}).get('characters', {})
        num_chars = len(characters)

        # Get validation status
        final_val = validations.get('final', {})

        report = {
            'title': 'Fiction Pipeline Generation Report',
            'generated_at': datetime.now().isoformat(),
            'summary': {
                'chapters': num_chapters,
                'scenes': num_scenes,
                'characters': num_chars,
                'estimated_words': num_scenes * 800
            },
            'validation': {
                'status': final_val.get('overall_status', 'N/A'),
                'character_consistency': final_val.get('character_consistency', {}).get('score', 'N/A'),
                'timeline_consistency': final_val.get('timeline_consistency', {}).get('score', 'N/A')
            },
            'cost': {
                'claude': usage.get('claude', {}).get('cost', 0),
                'gemini': usage.get('gemini', {}).get('cost', 0),
                'total': usage.get('total_cost', 0)
            },
            'characters': list(characters.keys()),
            'recommendations': final_val.get('recommendations', [])
        }

        return report

    def _save_html_report(self, report: Dict, output_path: Path) -> None:
        """Save report as HTML."""
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>{report['title']}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        h1 {{ color: #333; }}
        .section {{ margin: 20px 0; padding: 15px; background: #f5f5f5; }}
        .metric {{ display: inline-block; margin: 10px 20px; }}
        .metric-value {{ font-size: 24px; font-weight: bold; color: #2196F3; }}
        .metric-label {{ font-size: 12px; color: #666; }}
    </style>
</head>
<body>
    <h1>{report['title']}</h1>
    <p>Generated: {report['generated_at']}</p>

    <div class="section">
        <h2>Summary</h2>
        <div class="metric">
            <div class="metric-value">{report['summary']['chapters']}</div>
            <div class="metric-label">Chapters</div>
        </div>
        <div class="metric">
            <div class="metric-value">{report['summary']['scenes']}</div>
            <div class="metric-label">Scenes</div>
        </div>
        <div class="metric">
            <div class="metric-value">{report['summary']['estimated_words']:,}</div>
            <div class="metric-label">Est. Words</div>
        </div>
        <div class="metric">
            <div class="metric-value">{report['summary']['characters']}</div>
            <div class="metric-label">Characters</div>
        </div>
    </div>

    <div class="section">
        <h2>Validation</h2>
        <p>Status: <strong>{report['validation']['status']}</strong></p>
        <p>Character Consistency: {report['validation']['character_consistency']}%</p>
        <p>Timeline Consistency: {report['validation']['timeline_consistency']}%</p>
    </div>

    <div class="section">
        <h2>Cost</h2>
        <p>Claude: ${report['cost']['claude']:.2f}</p>
        <p>Gemini: ${report['cost']['gemini']:.2f}</p>
        <p><strong>Total: ${report['cost']['total']:.2f}</strong></p>
    </div>
</body>
</html>
"""
        with open(output_path, 'w') as f:
            f.write(html)

    def _generate_character_reference(self, databases: Dict) -> Dict:
        """Generate character reference document."""
        characters = databases.get('characters', {}).get('characters', {})
        reference = {'characters': []}

        for char_id, char in characters.items():
            entry = {
                'name': char.get('canonical_name', ''),
                'importance': char.get('importance', 'supporting'),
                'description': char.get('physical_description', {}),
                'traits': char.get('personality_traits', []),
                'arc': char.get('character_arc', {})
            }
            reference['characters'].append(entry)

        return reference

    def _generate_timeline_doc(self, databases: Dict) -> Dict:
        """Generate timeline document."""
        timeline = databases.get('timeline', {}).get('timeline', {})
        return {
            'story_start': timeline.get('story_start'),
            'story_end': timeline.get('story_end'),
            'total_days': timeline.get('total_story_days'),
            'events': timeline.get('events', [])
        }


def main():
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 15: Generate Reports")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script15GenerateReports(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
