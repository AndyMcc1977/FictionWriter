"""
Context assembly for scene generation.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


class ContextBuilder:
    """Build complete context for scene generation."""

    def __init__(self, base_dir: Path):
        self.base_dir = Path(base_dir)

    def build_scene_context(self, scene_id: str, scene_plan: Dict,
                           databases: Dict) -> Dict:
        """Assemble everything needed to write a scene."""
        chapter_num, scene_num = self._parse_scene_id(scene_id)

        # Get characters in scene
        character_ids = scene_plan.get('characters_present', [])
        character_reference = self._build_character_reference(
            character_ids, databases
        )

        # Get location details
        location_id = scene_plan.get('location_id', scene_plan.get('location', ''))
        location = databases.get('world_elements', {}).get('locations', {}).get(location_id, {})

        # Get world rules
        world_rules = self._get_relevant_world_rules(databases)

        # Get scene history summary
        scene_history_summary = self._summarize_scene_history(scene_id, databases)

        # Get plot context
        plot_context = self._get_plot_context(chapter_num, databases)

        # Get timeline position
        timeline_info = scene_plan.get('timestamp', {})

        # Build complete context
        context = {
            "scene_id": scene_id,
            "scene_plan": scene_plan,
            "character_reference": character_reference,
            "location_details": location,
            "world_rules_active": world_rules,
            "timeline_position": timeline_info,
            "scene_history_summary": scene_history_summary,
            "plot_context": plot_context,

            "writing_directives": {
                "pov": scene_plan.get('pov_character'),
                "tense": "past",
                "word_count": scene_plan.get('word_count_target', 800),
                "tone": scene_plan.get('emotional_tone', 'neutral'),
                "pacing": scene_plan.get('pacing', 'moderate'),
                "scene_beats": scene_plan.get('scene_beats', [])
            },

            "consistency_enforcement": {
                "character_names": self._build_name_enforcement(character_reference),
                "timeline": timeline_info,
                "world_rules": world_rules,
                "emotional_continuity": scene_plan.get('emotional_requirements', {}),
                "knowledge_boundaries": self._build_knowledge_boundaries(character_reference)
            },

            "mandatory_story_elements": scene_plan.get('mandatory_elements', [])
        }

        return context

    def _parse_scene_id(self, scene_id: str) -> tuple:
        """Parse scene ID into chapter and scene numbers."""
        # Format: ch01_sc02
        parts = scene_id.replace('ch', '').replace('sc', '').split('_')
        if len(parts) >= 2:
            return int(parts[0]), int(parts[1])
        return 1, 1

    def _build_character_reference(self, character_ids: List[str],
                                  databases: Dict) -> List[Dict]:
        """Build character reference for prompt."""
        result = []
        characters_db = databases.get('characters', {}).get('characters', {})
        states_db = databases.get('character_states', {}).get('character_states', {})

        for char_id in character_ids:
            char = characters_db.get(char_id, {})
            state = states_db.get(char_id, {})

            if char:
                result.append({
                    'character_id': char_id,
                    'canonical_name': char.get('canonical_name', ''),
                    'name_variants': char.get('name_variants', {}),
                    'use_in_narration': char.get('name_variants', {}).get('use_in_narration', ''),
                    'never_use': char.get('name_variants', {}).get('never_use', []),
                    'physical_description': char.get('physical_description', {}),
                    'personality_traits': char.get('personality_traits', []),
                    'speech_patterns': char.get('speech_patterns', {}),
                    'emotional_state': state.get('emotional_state', {}),
                    'knowledge_state': state.get('knowledge_state', {}),
                    'location_state': state.get('location_state', {}),
                    'recent_experiences': state.get('recent_experiences', [])
                })

        return result

    def _get_relevant_world_rules(self, databases: Dict) -> List[Dict]:
        """Get critical world rules."""
        rules = databases.get('world_elements', {}).get('world_rules', {})
        return [r for r in rules.values() if r.get('importance') == 'critical']

    def _summarize_scene_history(self, scene_id: str, databases: Dict) -> str:
        """Create narrative summary of previous scenes."""
        history = databases.get('scene_history', {}).get('scene_history', [])

        summaries = []
        for scene in history:
            if scene.get('scene_id') == scene_id:
                break

            what_happened = scene.get('what_happened', [])
            if what_happened:
                scene_summary = f"{scene.get('scene_id')}: {'; '.join(what_happened[:3])}"
                summaries.append(scene_summary)

        # Keep last 5 scenes
        return "\n".join(summaries[-5:]) if summaries else "This is the first scene."

    def _get_plot_context(self, chapter: int, databases: Dict) -> Dict:
        """Get active plot threads for chapter."""
        threads = databases.get('plot_threads', {}).get('plot_threads', {})
        active = []

        for thread in threads.values():
            setup = thread.get('setup', {})
            resolution = thread.get('resolution', {})
            setup_ch = setup.get('chapter', 0)
            resolution_ch = resolution.get('chapter', 999)

            if setup_ch <= chapter <= resolution_ch:
                active.append({
                    'name': thread.get('name'),
                    'type': thread.get('type'),
                    'status': thread.get('status'),
                    'active_clues': thread.get('active_clues', [])
                })

        return {'active_threads': active}

    def _build_name_enforcement(self, character_reference: List[Dict]) -> Dict:
        """Build explicit name usage rules."""
        rules = {}
        for char in character_reference:
            name = char.get('canonical_name', '')
            rules[name] = {
                'use_in_narration': char.get('use_in_narration', name),
                'never_use': char.get('never_use', []),
                'dialogue_variants': char.get('name_variants', {}).get('use_in_dialogue_others', [])
            }
        return rules

    def _build_knowledge_boundaries(self, character_reference: List[Dict]) -> Dict:
        """Build knowledge boundaries for each character."""
        boundaries = {}
        for char in character_reference:
            name = char.get('canonical_name', '')
            knowledge = char.get('knowledge_state', {})
            boundaries[name] = {
                'knows': knowledge.get('knows', []),
                'does_not_know': knowledge.get('questions', []),
                'false_beliefs': knowledge.get('false_beliefs', [])
            }
        return boundaries

    def build_chapter_starting_context(self, chapter_num: int,
                                      databases: Dict) -> str:
        """Build context for starting a new chapter."""
        # Get story summary so far
        history = databases.get('scene_history', {}).get('scene_history', [])
        chapter_scenes = [s for s in history if s.get('chapter', 0) < chapter_num]

        summary_parts = []

        # Summarize each previous chapter
        prev_chapters = {}
        for scene in chapter_scenes:
            ch = scene.get('chapter', 0)
            if ch not in prev_chapters:
                prev_chapters[ch] = []
            prev_chapters[ch].extend(scene.get('what_happened', []))

        for ch in sorted(prev_chapters.keys()):
            events = prev_chapters[ch][:5]  # Top 5 events per chapter
            summary_parts.append(f"Chapter {ch}: {'; '.join(events)}")

        # Get character states
        states = databases.get('character_states', {}).get('character_states', {})
        char_summaries = []
        for char_id, state in states.items():
            name = state.get('character_name', char_id)
            emotional = state.get('emotional_state', {}).get('current_primary', 'neutral')
            location = state.get('location_state', {}).get('current_location', 'unknown')
            char_summaries.append(f"{name}: {emotional}, at {location}")

        context = f"""
=== STORY SO FAR ===
{chr(10).join(summary_parts) if summary_parts else 'Beginning of story'}

=== CURRENT CHARACTER STATES ===
{chr(10).join(char_summaries) if char_summaries else 'No character states yet'}

=== STARTING CHAPTER {chapter_num} ===
"""
        return context

    def format_character_names_for_prompt(self, character_reference: List[Dict]) -> str:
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

        return "\n".join(lines)

    def format_scene_beats_for_prompt(self, scene_beats: List[Dict]) -> str:
        """Format scene beats for the prompt."""
        lines = []
        for i, beat in enumerate(scene_beats, 1):
            beat_type = beat.get('type', 'development')
            description = beat.get('description', '')
            word_count = beat.get('word_count', 200)

            lines.append(f"{i}. {beat_type.upper()} (~{word_count} words)")
            lines.append(f"   {description}")

        return "\n".join(lines)
