#!/usr/bin/env python3
"""
Script 14: Assemble Manuscript

Purpose: Combine chapters into final DOCX
Model: None (document assembly)
Inputs: output/chapters/*_edited.docx
Outputs: output/final_manuscript/[title]_complete.docx
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.document_handler import DocumentHandler

logger = logging.getLogger(__name__)


class Script14AssembleManuscript:
    """Manuscript assembly implementation."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.doc_handler = DocumentHandler(config)

    def run(self) -> bool:
        """Main execution method."""
        try:
            logger.info("Starting Script 14: Assemble Manuscript")

            # Get chapter files
            chapters_dir = self.base_dir / self.config['paths']['output']['chapters']
            chapter_files = sorted(chapters_dir.glob('chapter_*_edited.docx'))

            if not chapter_files:
                # Fall back to draft files
                chapter_files = sorted(chapters_dir.glob('chapter_*_draft.docx'))

            if not chapter_files:
                logger.error("No chapter files found to assemble")
                return False

            logger.info(f"Assembling {len(chapter_files)} chapters")

            # Get metadata
            metadata = self._get_metadata()

            # Output path
            output_dir = self.base_dir / self.config['paths']['output']['final_manuscript']
            output_dir.mkdir(parents=True, exist_ok=True)

            title = metadata.get('title', 'untitled').replace(' ', '_')
            output_path = output_dir / f"{title}_complete.docx"

            # Assemble
            self.doc_handler.assemble_manuscript(chapter_files, metadata, output_path)

            # Calculate stats
            total_words = sum(self.doc_handler.get_word_count(f) for f in chapter_files)

            logger.info(f"Assembled manuscript: {output_path}")
            logger.info(f"Total chapters: {len(chapter_files)}")
            logger.info(f"Total words: {total_words}")

            logger.info("Script 14 completed successfully")
            return True

        except Exception as e:
            logger.error(f"Script 14 failed: {e}")
            return False

    def _get_metadata(self) -> Dict:
        """Get manuscript metadata."""
        metadata = {
            'title': self.config.get('story_metadata', {}).get('title', 'Untitled Novel'),
            'author': os.environ.get('AUTHOR_NAME',
                      self.config.get('story_metadata', {}).get('author', 'Anonymous'))
        }

        # Try to get title from outline if not in config
        if metadata['title'] == 'Untitled Novel':
            outline_path = self.base_dir / self.config['paths']['input']['outline']
            if outline_path.exists():
                with open(outline_path, 'r', encoding='utf-8') as f:
                    first_line = f.readline().strip()
                    if first_line and len(first_line) < 100:
                        metadata['title'] = first_line.strip('#').strip()

        return metadata


def main():
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 14: Assemble Manuscript")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    script = Script14AssembleManuscript(config)
    success = script.run()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
