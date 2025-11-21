#!/usr/bin/env python3
"""
Script 10c: Validate Scene

Purpose: Comprehensive validation of generated scene with change list
Model: Gemini 2.5 Pro
Inputs: Generated scene prose, scene context, databases
Outputs: ValidationResult with detailed change requests
"""

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler
from modules.consistency_checker import ConsistencyChecker, ValidationResult, ChangeRequest

logger = logging.getLogger(__name__)


def validate_scene_with_gemini(
    model_handler: ModelHandler,
    scene_text: str,
    scene_context: Dict
) -> ValidationResult:
    """
    Validate scene and create detailed change list using Gemini.

    Args:
        model_handler: The model handler instance
        scene_text: Generated scene prose
        scene_context: Scene context with requirements

    Returns:
        ValidationResult with change requests
    """
    # Format requirements for prompt
    char_ref = scene_context.get('character_reference', [])
    char_names_text = format_character_name_requirements(char_ref)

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

For each issue found, create a change request with:
1. change_id: Unique ID (change_001, change_002, etc.)
2. type: Issue type (character_name_error, timeline_error, knowledge_violation, etc.)
3. severity: critical (must fix), medium (should fix), low (minor improvement)
4. location: Where in the text
5. current_text: The problematic text (exact quote)
6. required_change: What it should be instead
7. reason: Why this change is needed
8. context: Surrounding text
9. action: What to do (replace, add, remove, rephrase)

ALSO identify what is CORRECT.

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

  "validation_categories": {{
    "character_names": {{"status": "PASS/FAIL", "issues_found": 0}},
    "timeline": {{"status": "PASS/FAIL", "issues_found": 0}},
    "character_knowledge": {{"status": "PASS/FAIL", "issues_found": 0}},
    "emotional_arcs": {{"status": "PASS/FAIL", "issues_found": 0}},
    "world_rules": {{"status": "PASS/FAIL", "issues_found": 0}},
    "mandatory_elements": {{"status": "PASS/FAIL", "missing": []}}
  }},

  "overall_status": "PASS/REQUIRES_CHANGES",
  "total_changes_required": 0,
  "critical_changes": 0,
  "recommendation": "Approve scene / Rewrite with change list"
}}

Be specific and precise. Don't be pedantic - only flag real issues.
Output valid JSON only.
"""

    try:
        validation_data = model_handler.generate_with_gemini_json(prompt, temperature=0.2)

        # Build ValidationResult object
        result = ValidationResult(scene_context.get('scene_id', 'unknown'))

        for change_data in validation_data.get('changes_required', []):
            change = ChangeRequest(change_data)
            result.add_change(change)

        for approval in validation_data.get('elements_correct', []):
            result.add_approval(approval.get('category', 'general'), approval.get('note', ''))

        # Set overall status
        if validation_data.get('critical_changes', 0) > 0:
            result.status = "REQUIRES_CHANGES"
        elif validation_data.get('total_changes_required', 0) > 0:
            result.status = "WARNING"
        else:
            result.status = "PASS"

        return result

    except Exception as e:
        logger.error(f"Validation failed: {e}")
        # Return empty validation result on error
        result = ValidationResult(scene_context.get('scene_id', 'unknown'))
        result.status = "ERROR"
        return result


def format_character_name_requirements(character_reference: List[Dict]) -> str:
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


def verify_changes_applied(
    model_handler: ModelHandler,
    revised_scene: str,
    requested_changes: List[ChangeRequest],
    scene_context: Dict
) -> ValidationResult:
    """
    Verify that Claude applied the requested changes.

    Args:
        model_handler: The model handler instance
        revised_scene: The rewritten scene
        requested_changes: List of changes that were requested
        scene_context: Scene context

    Returns:
        ValidationResult with verification status
    """
    changes_text = []
    for change in requested_changes:
        changes_text.append({
            'change_id': change.change_id,
            'current_text': change.current_text,
            'required_change': change.required_change
        })

    prompt = f"""
Verify that requested changes were applied to this rewritten scene.

=== ORIGINAL CHANGE REQUESTS ===
{json.dumps(changes_text, indent=2)}

=== REVISED SCENE ===
{revised_scene}

=== VERIFICATION TASK ===

For each change, verify if it was applied:

OUTPUT JSON:
{{
  "scene_id": "{scene_context.get('scene_id', 'unknown')}",
  "change_verification": [
    {{
      "change_id": "change_001",
      "status": "applied/not_applied/partially_applied",
      "satisfactory": true/false
    }}
  ],
  "new_issues_introduced": [],
  "overall_status": "PASS/REQUIRES_ATTENTION",
  "changes_applied": 0,
  "changes_not_applied": 0
}}
"""

    try:
        verification_data = model_handler.generate_with_gemini_json(prompt, temperature=0.2)

        result = ValidationResult(scene_context.get('scene_id', 'unknown'))

        # Check if all changes were applied
        for check in verification_data.get('change_verification', []):
            if not check.get('satisfactory', False):
                result.add_change(ChangeRequest({
                    'change_id': check.get('change_id'),
                    'type': 'change_not_applied',
                    'severity': 'critical',
                    'location': 'unknown',
                    'current_text': '',
                    'required_change': 'Manual review needed',
                    'reason': 'Change was not properly applied',
                    'context': '',
                    'action': 'review'
                }))

        return result

    except Exception as e:
        logger.error(f"Verification failed: {e}")
        result = ValidationResult(scene_context.get('scene_id', 'unknown'))
        result.status = "ERROR"
        return result


class Script10cValidateScene:
    """Standalone validation script."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def validate(self, scene_text: str, scene_context: Dict) -> ValidationResult:
        """Validate a scene."""
        return validate_scene_with_gemini(self.model_handler, scene_text, scene_context)


def main():
    """CLI entry point - for testing validation."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 10c: Validate Scene")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    parser.add_argument("--scene-id", type=str, required=True, help="Scene ID to validate")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    base_dir = Path(__file__).parent.parent

    # Load scene text
    scene_path = base_dir / config['paths']['output']['scenes'] / f"{args.scene_id}.txt"
    if not scene_path.exists():
        logger.error(f"Scene not found: {scene_path}")
        sys.exit(1)

    with open(scene_path, 'r', encoding='utf-8') as f:
        scene_text = f.read()

    # Load scene context
    context_path = base_dir / config['paths']['output']['scene_contexts'] / f"{args.scene_id}_context.json"
    if context_path.exists():
        with open(context_path, 'r') as f:
            scene_context = json.load(f)
    else:
        scene_context = {'scene_id': args.scene_id}

    # Validate
    script = Script10cValidateScene(config)
    result = script.validate(scene_text, scene_context)

    # Output
    print("\n" + "=" * 50)
    print("VALIDATION RESULT")
    print("=" * 50)
    print(json.dumps(result.to_dict(), indent=2))

    sys.exit(0 if result.status == "PASS" else 1)


if __name__ == "__main__":
    main()
