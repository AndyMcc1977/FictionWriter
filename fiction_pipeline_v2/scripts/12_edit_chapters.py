#!/usr/bin/env python3
"""
Script 12: Edit Chapters

Purpose: Polish chapters for publication quality
Model: Gemini 2.5 Pro
Inputs: output/chapters/*_draft.docx, style guide, character database
Outputs: output/chapters/*_edited.docx
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler
from modules.document_handler import DocumentHandler

logger = logging.getLogger(__name__)


class Script12EditChapters:
    """Chapter editing implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)
        self.doc_handler = DocumentHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 12: Edit Chapters")

            # Load style guide
            style_path = self.base_dir / self.config['paths']['input']['style']
            with open(style_path, 'r', encoding='utf-8') as f:
                style_guide = f.read()

            # Load character names
            char_path = self.base_dir / 'database' / 'characters.json'
            with open(char_path, 'r') as f:
                characters = json.load(f)

            char_names = self._format_character_names(characters)

            # Get chapter files
            chapters_dir = self.base_dir / self.config['paths']['output']['chapters']
            chapter_files = sorted(chapters_dir.glob('chapter_*_draft.docx'))

            if not chapter_files:
                logger.warning("No chapter files found to edit")
                return True

            # Edit each chapter
            for chapter_file in chapter_files:
                chapter_num = int(chapter_file.stem.split('_')[1])
                logger.info(f"Editing Chapter {chapter_num}...")

                # Extract text
                chapter_text = self.doc_handler.extract_text(chapter_file)

                # Edit
                edited_text = self._edit_chapter(chapter_text, style_guide, char_names)

                # Save edited version
                output_path = chapters_dir / f"chapter_{chapter_num:02d}_edited.docx"
                self.doc_handler.create_chapter_from_text(chapter_num, edited_text, chapters_dir)

                # Rename to _edited
                draft_output = chapters_dir / f"chapter_{chapter_num:02d}_draft.docx"
                if draft_output != chapter_file:
                    draft_output.unlink(missing_ok=True)
                edited_output = chapters_dir / f"chapter_{chapter_num:02d}_edited.docx"
                temp = chapters_dir / f"chapter_{chapter_num:02d}_draft.docx"
                if temp.exists():
                    temp.rename(edited_output)

                logger.info(f"  Edited {len(edited_text.split())} words")

            logger.info("Script 12 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 12 failed: {e}")
            return False

    def _format_character_names(self, characters: Dict) -> str:
        """Format character names for prompt."""
        lines = []
        for char in characters.get('characters', {}).values():
            name = char.get('canonical_name', '')
            narration = char.get('name_variants', {}).get('use_in_narration', name)
            never = char.get('name_variants', {}).get('never_use', [])

            lines.append(f"- {name}: use '{narration}' in narration")
            if never:
                lines.append(f"  NEVER use: {', '.join(never)}")

        return "\n".join(lines)

    def _edit_chapter(self, chapter_text: str, style_guide: str, char_names: str) -> str:
        """Edit chapter using Gemini."""
        prompt = f"""
Edit this chapter for publication quality.

CHARACTER NAME REFERENCE (ENFORCE):
{char_names}

STYLE GUIDE:
{style_guide}

CHAPTER TEXT:
{chapter_text}

EDITING PRIORITIES:
1. Fix ANY character name inconsistencies (highest priority)
2. Improve prose quality (flow, rhythm, variety)
3. Strengthen show-don't-tell
4. Polish dialogue authenticity
5. Optimize pacing
6. Deepen emotional resonance
7. Enhance sensory details
8. Remove clichés

CRITICAL RULES:
- PRESERVE all plot points
- PRESERVE character actions and dialogue meaning
- FIX any character name errors
- MAINTAIN author voice

OUTPUT: The fully edited chapter text only. No commentary.
"""
        return self.model_handler.generate_with_gemini(prompt, temperature=0.5)


def main():
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 12: Edit Chapters")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script12EditChapters(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
