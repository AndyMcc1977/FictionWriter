#!/usr/bin/env python3
"""
Script 10b: Generate Scene Prose

Purpose: Generate actual prose for ONE scene (~800 words)
Model: Claude Sonnet 4.5 - THIS IS THE ONLY SCRIPT THAT USES CLAUDE!
Inputs: Conversation history, scene context
Outputs: Raw prose text
"""

import os
import sys
import logging
from pathlib import Path
from typing import Dict, Any, List

sys.path.append(str(Path(__file__).parent.parent))

from modules.model_handler import ModelHandler

logger = logging.getLogger(__name__)


def generate_scene_prose(
    model_handler: ModelHandler,
    conversation_history: List[Dict],
    config: Dict[str, Any]
) -> str:
    """
    Generate scene prose using Claude.

    This is the ONLY function in the entire pipeline that uses Claude!
    All other AI operations use Gemini for cost optimization.

    Args:
        model_handler: The model handler instance
        conversation_history: List of conversation messages
        config: Pipeline configuration

    Returns:
        Generated scene prose text
    """
    temperature = config.get('claude', {}).get('temperature', {}).get('scene_generation', 0.8)
    max_tokens = config.get('claude', {}).get('max_tokens', 16000)

    scene_text = model_handler.generate_with_claude(
        conversation_history,
        temperature=temperature,
        max_tokens=max_tokens
    )

    logger.info(f"Generated {len(scene_text.split())} words")
    return scene_text


def build_scene_request(scene_plan: Dict, scene_context: Dict, style_guide: str) -> str:
    """
    Build the prompt for scene generation.

    Args:
        scene_plan: The scene plan from Script 08
        scene_context: The scene context from Script 09
        style_guide: The writing style guide

    Returns:
        Formatted prompt string
    """
    # Format character names
    char_ref = scene_context.get('character_reference', [])
    char_names_text = format_character_names_for_prompt(char_ref)

    # Format scene beats
    scene_beats = scene_context.get('writing_directives', {}).get('scene_beats', [])
    beats_text = format_scene_beats_for_prompt(scene_beats)

    # Format mandatory elements
    mandatory = scene_context.get('mandatory_story_elements', [])
    mandatory_text = "\n".join(f"- {elem}" for elem in mandatory) if mandatory else "None specified"

    # Build prompt
    prompt = f"""
Write Scene {scene_plan.get('scene_number', 1)}: {scene_plan.get('scene_name', 'Untitled')}

=== WRITING STYLE ===
{style_guide}

=== CHARACTER NAME REFERENCE (CRITICAL - ENFORCE STRICTLY) ===
{char_names_text}

=== SCENE CONTEXT ===
Location: {scene_context.get('location_details', {}).get('name', 'Unknown')}
Time: {scene_context.get('timeline_position', {}).get('absolute', 'Unknown')}
Duration: {scene_context.get('timeline_position', {}).get('duration_minutes', 30)} minutes
POV: {scene_context.get('writing_directives', {}).get('pov', 'Unknown')}

=== WHAT HAS HAPPENED SO FAR ===
{scene_context.get('scene_history_summary', 'This is the first scene.')}

=== CHARACTERS IN THIS SCENE ===
{format_character_states_for_prompt(char_ref)}

=== SCENE STRUCTURE ===
{beats_text}

=== MANDATORY ELEMENTS ===
{mandatory_text}

=== CONSISTENCY REQUIREMENTS ===
CHARACTER NAMES (NEVER VIOLATE):
{scene_context.get('consistency_enforcement', {}).get('character_names', {})}

KNOWLEDGE BOUNDARIES:
{scene_context.get('consistency_enforcement', {}).get('knowledge_boundaries', {})}

=== WRITE THE SCENE ===
Target: {scene_context.get('writing_directives', {}).get('word_count', 800)} words
Tone: {scene_context.get('writing_directives', {}).get('tone', 'neutral')}
Pacing: {scene_context.get('writing_directives', {}).get('pacing', 'moderate')}

Write immersive fiction with:
- Rich sensory details (show don't tell)
- Period-appropriate language
- Character voice consistency
- Smooth, engaging prose

Begin:
"""
    return prompt


def format_character_names_for_prompt(character_reference: List[Dict]) -> str:
    """Format character name rules for the prompt."""
    lines = []
    for char in character_reference:
        name = char.get('canonical_name', '')
        narration = char.get('use_in_narration', name)
        never = char.get('never_use', [])

        lines.append(f"- {name}:")
        lines.append(f"  Use in narration: '{narration}'")
        if never:
            lines.append(f"  NEVER use: {', '.join(never)}")

    return "\n".join(lines) if lines else "No specific name requirements"


def format_character_states_for_prompt(character_reference: List[Dict]) -> str:
    """Format character states for the prompt."""
    lines = []
    for char in character_reference:
        name = char.get('canonical_name', '')
        emotional = char.get('emotional_state', {})
        knowledge = char.get('knowledge_state', {})

        state_primary = emotional.get('current_primary', 'neutral')
        knows = knowledge.get('knows', [])[:3]  # First 3 items

        lines.append(f"- {name}:")
        lines.append(f"  Emotional state: {state_primary}")
        if knows:
            lines.append(f"  Knows: {'; '.join(knows)}")

    return "\n".join(lines) if lines else "No character state information"


def format_scene_beats_for_prompt(scene_beats: List[Dict]) -> str:
    """Format scene beats for the prompt."""
    lines = []
    for i, beat in enumerate(scene_beats, 1):
        beat_type = beat.get('type', 'development')
        description = beat.get('description', '')
        word_count = beat.get('word_count', 200)

        lines.append(f"{i}. {beat_type.upper()} (~{word_count} words)")
        lines.append(f"   {description}")

    return "\n".join(lines) if lines else "Write scene with natural flow"


class Script10bGenerateProse:
    """Standalone script for prose generation (called by 10a)."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_dir = Path(__file__).parent.parent
        self.model_handler = ModelHandler(config)

    def generate(self, conversation_history: List[Dict]) -> str:
        """Generate prose from conversation history."""
        return generate_scene_prose(
            self.model_handler,
            conversation_history,
            self.config
        )


def main():
    """CLI entry point - for testing individual scene generation."""
    import argparse
    import yaml

    parser = argparse.ArgumentParser(description="Script 10b: Generate Scene Prose")
    parser.add_argument("--config", type=str, default="config/pipeline_config.yaml")
    parser.add_argument("--scene-id", type=str, required=True, help="Scene ID to generate")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    config_path = Path(__file__).parent.parent / args.config
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    # Load scene context
    base_dir = Path(__file__).parent.parent
    context_path = base_dir / config['paths']['output']['scene_contexts'] / f"{args.scene_id}_context.json"

    if not context_path.exists():
        logger.error(f"Scene context not found: {context_path}")
        sys.exit(1)

    import json
    with open(context_path, 'r') as f:
        scene_context = json.load(f)

    # Load style guide
    style_path = base_dir / config['paths']['input']['style']
    with open(style_path, 'r', encoding='utf-8') as f:
        style_guide = f.read()

    # Build prompt
    scene_plan = scene_context.get('scene_plan', {})
    prompt = build_scene_request(scene_plan, scene_context, style_guide)

    # Generate
    script = Script10bGenerateProse(config)
    conversation = [{"role": "user", "content": prompt}]
    scene_text = script.generate(conversation)

    # Output
    print("\n" + "=" * 50)
    print("GENERATED SCENE")
    print("=" * 50)
    print(scene_text)

    sys.exit(0)


if __name__ == "__main__":
    main()
