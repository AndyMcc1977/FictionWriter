"""
DOCX document operations.
"""

import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.style import WD_STYLE_TYPE

logger = logging.getLogger(__name__)


class DocumentHandler:
    """Handle DOCX document operations."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def create_document(self) -> Document:
        """Create a new document with standard formatting."""
        doc = Document()

        # Set page margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)

        return doc

    def add_title_page(self, doc: Document, metadata: Dict) -> None:
        """Add title page to document."""
        # Title
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title.add_run(metadata.get('title', 'Untitled'))
        title_run.bold = True
        title_run.font.size = Pt(24)

        # Spacing
        doc.add_paragraph()
        doc.add_paragraph()

        # Author
        author = doc.add_paragraph()
        author.alignment = WD_ALIGN_PARAGRAPH.CENTER
        author_run = author.add_run(f"by {metadata.get('author', 'Unknown')}")
        author_run.font.size = Pt(14)

    def add_chapter_heading(self, doc: Document, chapter_num: int,
                           chapter_title: Optional[str] = None) -> None:
        """Add chapter heading."""
        heading_text = f"Chapter {chapter_num}"
        if chapter_title:
            heading_text += f": {chapter_title}"

        heading = doc.add_heading(heading_text, level=1)
        heading.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def add_scene_break(self, doc: Document) -> None:
        """Add scene break marker."""
        break_para = doc.add_paragraph()
        break_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        break_para.add_run("* * *")
        break_para.paragraph_format.space_before = Pt(12)
        break_para.paragraph_format.space_after = Pt(12)

    def add_prose(self, doc: Document, text: str,
                  first_paragraph: bool = False) -> None:
        """Add prose text to document."""
        paragraphs = text.split('\n\n')

        for i, para_text in enumerate(paragraphs):
            if not para_text.strip():
                continue

            para = doc.add_paragraph()

            # First paragraph of chapter: no indent
            # Other paragraphs: standard indent
            if not (first_paragraph and i == 0):
                para.paragraph_format.first_line_indent = Inches(0.5)

            # Line spacing
            para.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

            # Add text
            run = para.add_run(para_text.strip())
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)

    def save_chapter(self, chapter_num: int, scenes: List[str],
                    output_dir: Path, chapter_title: Optional[str] = None) -> Path:
        """Save a chapter as DOCX."""
        doc = self.create_document()

        # Add chapter heading
        self.add_chapter_heading(doc, chapter_num, chapter_title)

        # Add scenes
        for i, scene_text in enumerate(scenes):
            if i > 0:
                self.add_scene_break(doc)

            self.add_prose(doc, scene_text, first_paragraph=(i == 0))

        # Save
        filename = f"chapter_{chapter_num:02d}_draft.docx"
        output_path = Path(output_dir) / filename
        doc.save(output_path)

        logger.info(f"Saved chapter to {output_path}")
        return output_path

    def assemble_manuscript(self, chapter_files: List[Path],
                           metadata: Dict, output_path: Path) -> Path:
        """Assemble all chapters into final manuscript."""
        doc = self.create_document()

        # Title page
        self.add_title_page(doc, metadata)
        doc.add_page_break()

        # Chapters
        for i, chapter_file in enumerate(chapter_files):
            if i > 0:
                doc.add_page_break()

            # Load chapter
            chapter_doc = Document(chapter_file)

            # Copy content
            for element in chapter_doc.element.body:
                doc.element.body.append(element)

        # Save
        doc.save(output_path)
        logger.info(f"Assembled manuscript to {output_path}")
        return output_path

    def get_word_count(self, doc_path: Path) -> int:
        """Get word count from a document."""
        doc = Document(doc_path)
        text = []
        for para in doc.paragraphs:
            text.append(para.text)
        full_text = ' '.join(text)
        return len(full_text.split())

    def extract_text(self, doc_path: Path) -> str:
        """Extract all text from a document."""
        doc = Document(doc_path)
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        return '\n\n'.join(paragraphs)

    def create_chapter_from_text(self, chapter_num: int, text: str,
                                output_dir: Path) -> Path:
        """Create a chapter document from plain text."""
        doc = self.create_document()

        self.add_chapter_heading(doc, chapter_num)
        self.add_prose(doc, text, first_paragraph=True)

        filename = f"chapter_{chapter_num:02d}_draft.docx"
        output_path = Path(output_dir) / filename
        doc.save(output_path)

        return output_path
