#!/usr/bin/env python3
"""
Script 05: Analyze Plot Structure

Purpose: Identify and track all plot threads, setup/payoff pairs
Model: Gemini 2.5 Pro
Inputs: input/story_outline.txt, database/characters.json
Outputs: database/plot_threads.json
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


class Script05AnalyzePlot:
    """Plot structure analysis implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 05: Analyze Plot Structure")

            # Load inputs
            outline_path = self.base_dir / self.config['paths']['input']['outline']
            with open(outline_path, 'r', encoding='utf-8') as f:
                outline_text = f.read()

            characters_path = self.base_dir / 'database' / 'characters.json'
            with open(characters_path, 'r') as f:
                characters = json.load(f)

            # Analyze plot
            logger.info("Analyzing plot structure...")
            plot_data = self._analyze_plot(outline_text, characters)

            # Save
            output_path = self.base_dir / 'database' / 'plot_threads.json'
            with open(output_path, 'w') as f:
                json.dump(plot_data, f, indent=2)

            thread_count = len(plot_data.get('plot_threads', {}))
            sp_count = len(plot_data.get('setup_payoff_pairs', {}))
            logger.info(f"Identified {thread_count} plot threads, {sp_count} setup/payoff pairs")
            logger.info("Script 05 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 05 failed: {e}")
            return False

    def _analyze_plot(self, outline_text: str, characters: Dict) -> Dict:
        """Analyze plot structure."""
        # Get character names for context
        char_names = [c.get('canonical_name', '') for c in characters.get('characters', {}).values()]

        prompt = f"""
You are a narrative structure analyst. Analyze the plot structure of this story.

OUTLINE:
{outline_text}

CHARACTERS:
{', '.join(char_names)}

ANALYZE AND IDENTIFY:

1. MAIN PLOT THREAD - Central conflict/question
2. SUBPLOTS - Secondary storylines
3. SETUP/PAYOFF PAIRS - Elements planted for later payoff
4. RED HERRINGS - False leads
5. PACING - Act structure

OUTPUT as JSON:
{{
  "plot_threads": {{
    "thread_001": {{
      "thread_id": "thread_001",
      "name": "Thread Name",
      "type": "main_plot/subplot/romance_subplot/etc",
      "status": "active",
      "priority": "primary/secondary",
      "core_question": "Central question",
      "setup": {{
        "chapter": 1,
        "scene": 1,
        "description": "How thread starts"
      }},
      "developments": [
        {{
          "chapter": 1,
          "scene": 2,
          "development": "What happens",
          "evidence_revealed": []
        }}
      ],
      "active_clues": [],
      "red_herrings": [
        {{
          "herring": "False lead",
          "planted": "ch01_sc03",
          "resolved": "ch08_sc02"
        }}
      ],
      "resolution": {{
        "chapter": 18,
        "scene": 3,
        "how_resolved": "How it ends"
      }},
      "involved_characters": [],
      "pacing": {{
        "act_1_end": 6,
        "midpoint": 10,
        "act_2_end": 15,
        "climax": 18
      }}
    }}
  }},
  "setup_payoff_pairs": {{
    "sp_001": {{
      "id": "sp_001",
      "element": "Element name",
      "type": "clue/foreshadowing/character_trait",
      "setup": {{
        "chapter": 1,
        "scene": 1,
        "description": "How planted"
      }},
      "payoff": {{
        "chapter": 12,
        "scene": 1,
        "description": "How paid off"
      }},
      "status": "planted/complete"
    }}
  }}
}}

Be detailed and thorough. Output valid JSON only.
"""
        return self.model_handler.generate_with_gemini_json(prompt, temperature=0.3)


def main():
    """CLI entry point."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 05: Analyze Plot Structure")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script05AnalyzePlot(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
