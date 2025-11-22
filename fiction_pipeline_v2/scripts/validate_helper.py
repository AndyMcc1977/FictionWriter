"""
Validation helper functions for scene validation.
Provides the validate_scene_with_gemini function for use by 10a.
"""

import json
import logging
from typing import Dict, Any, List

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler
from modules.consistency_checker import ValidationResult, ChangeRequest

logger = logging.getLogger(__name__)


def validate_scene_with_gemini(
    model_handler: ModelHandler,
    scene_text: str,
    scene_context: Dict
) -> ValidationResult:
    """
    Validate scene and create detailed change list using Gemini.
    """
    # Format requirements
    char_ref = scene_context.get('character_reference', [])
    char_names_text = _format_character_name_requirements(char_ref)

    timeline_req = scene_context.get('timeline_position', {})
    mandatory_elements = scene_context.get('mandatory_story_elements', [])

    prompt = f"""
You are a narrative quality control assistant. Analyze this scene and create a detailed list of required changes.

=== SCENE TEXT ===
{scene_text}

=== EXPECTED REQUIREMENTS ===

CHARACTER NAMES (CRITICAL):
{char_names_text}

TIMELINE REQUIREMENTS:
- Duration: {timeline_req.get('duration_minutes', 30)} minutes
- Time of day: {timeline_req.get('time_of_day', 'unknown')}

MANDATORY ELEMENTS:
{json.dumps(mandatory_elements, indent=2)}

=== VALIDATION TASK ===

Perform comprehensive validation and create a structured change list.

OUTPUT FORMAT (strict JSON):
{{
  "scene_id": "{scene_context.get('scene_id', 'unknown')}",
  "overall_assessment": "brief summary",
  "word_count": {len(scene_text.split())},

  "changes_required": [
    {{
      "change_id": "change_001",
      "type": "character_name_error",
      "severity": "critical",
      "location": "paragraph X",
      "current_text": "problematic text",
      "required_change": "correct text",
      "reason": "explanation",
      "context": "surrounding text",
      "action": "replace"
    }}
  ],

  "elements_correct": [
    {{
      "category": "character_voice",
      "note": "What's working well"
    }}
  ],

  "overall_status": "PASS/REQUIRES_CHANGES",
  "total_changes_required": 0,
  "critical_changes": 0
}}

Be specific and precise. Only flag real issues.
Output valid JSON only.
"""

    try:
        validation_data = model_handler.generate_with_gemini_json(prompt, temperature=0.2)

        result = ValidationResult(scene_context.get('scene_id', 'unknown'))

        for change_data in validation_data.get('changes_required', []):
            change = ChangeRequest(change_data)
            result.add_change(change)

        for approval in validation_data.get('elements_correct', []):
            result.add_approval(approval.get('category', 'general'), approval.get('note', ''))

        if validation_data.get('critical_changes', 0) > 0:
            result.status = "REQUIRES_CHANGES"
        elif validation_data.get('total_changes_required', 0) > 0:
            result.status = "WARNING"
        else:
            result.status = "PASS"

        return result

    except Exception as e:
        logger.error(f"Validation failed: {e}")
        result = ValidationResult(scene_context.get('scene_id', 'unknown'))
        result.status = "ERROR"
        return result


def _format_character_name_requirements(character_reference: List[Dict]) -> str:
    """Format character name requirements for validation prompt."""
    lines = []
    for char in character_reference:
        name = char.get('canonical_name', '')
        narration = char.get('use_in_narration', name)
        never = char.get('never_use', [])

        lines.append(f"Character: {name}")
        lines.append(f"  - Use in narration: '{narration}'")
        if never:
            lines.append(f"  - NEVER use these names: {', '.join(never)}")
        lines.append("")

    return "\n".join(lines) if lines else "No specific character name requirements"
