"""
Scene history operations.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class SceneHistoryManager:
    """Manage scene history database."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.history = self.load()

    def load(self) -> Dict:
        """Load scene history database."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                return json.load(f)
        return {"scene_history": []}

    def save(self) -> None:
        """Save scene history database."""
        with open(self.db_path, 'w') as f:
            json.dump(self.history, f, indent=2)

    def add_scene_entry(self, scene_data: Dict) -> str:
        """Add new scene to history."""
        scene_id = scene_data['scene_id']
        self.history['scene_history'].append(scene_data)
        self.save()
        logger.info(f"Added scene history: {scene_id}")
        return scene_id

    def get_scene_entry(self, scene_id: str) -> Optional[Dict]:
        """Get scene history entry by ID."""
        for scene in self.history['scene_history']:
            if scene.get('scene_id') == scene_id:
                return scene
        return None

    def get_all_scenes(self) -> List[Dict]:
        """Get all scene history entries."""
        return self.history['scene_history']

    def get_scenes_for_chapter(self, chapter: int) -> List[Dict]:
        """Get all scenes for a chapter."""
        return [s for s in self.history['scene_history'] if s.get('chapter') == chapter]

    def get_previous_scenes(self, scene_id: str) -> List[Dict]:
        """Get all scenes before a given scene."""
        result = []
        for scene in self.history['scene_history']:
            if scene.get('scene_id') == scene_id:
                break
            result.append(scene)
        return result

    def get_last_n_scenes(self, n: int) -> List[Dict]:
        """Get the last n scenes."""
        return self.history['scene_history'][-n:]

    def get_character_scenes(self, char_id: str) -> List[Dict]:
        """Get all scenes featuring a character."""
        return [s for s in self.history['scene_history']
                if char_id in s.get('characters_present', [])]

    def get_pov_scenes(self, char_id: str) -> List[Dict]:
        """Get all scenes from a character's POV."""
        return [s for s in self.history['scene_history']
                if s.get('pov_character') == char_id]

    def summarize_history(self, max_scenes: int = 10) -> str:
        """Create a text summary of recent scene history."""
        recent = self.get_last_n_scenes(max_scenes)
        summaries = []

        for scene in recent:
            scene_id = scene.get('scene_id', 'unknown')
            scene_name = scene.get('scene_name', 'Untitled')
            what_happened = scene.get('what_happened', [])

            if what_happened:
                events = "; ".join(what_happened[:3])
                if len(what_happened) > 3:
                    events += f" (and {len(what_happened) - 3} more events)"
            else:
                events = "No events recorded"

            summaries.append(f"{scene_id} ({scene_name}): {events}")

        return "\n".join(summaries)

    def summarize_for_character(self, char_id: str, max_scenes: int = 5) -> str:
        """Summarize recent history from a character's perspective."""
        scenes = self.get_character_scenes(char_id)[-max_scenes:]
        summaries = []

        for scene in scenes:
            scene_id = scene.get('scene_id')
            experiences = []

            # Get emotional moments for this character
            for moment in scene.get('emotional_moments', []):
                if moment.get('character') == char_id:
                    experiences.append(moment.get('moment', ''))

            # Get events
            events = scene.get('what_happened', [])[:2]

            summary = f"{scene_id}: "
            if experiences:
                summary += f"Felt {'; '.join(experiences)}. "
            if events:
                summary += f"Events: {'; '.join(events)}"

            summaries.append(summary)

        return "\n".join(summaries)

    def get_new_information_since(self, scene_id: str) -> List[str]:
        """Get all new information revealed since a scene."""
        collecting = False
        info = []

        for scene in self.history['scene_history']:
            if scene.get('scene_id') == scene_id:
                collecting = True
                continue
            if collecting:
                info.extend(scene.get('new_information_revealed', []))

        return info

    def get_foreshadowing_planted(self) -> List[Dict]:
        """Get all foreshadowing elements planted so far."""
        result = []
        for scene in self.history['scene_history']:
            for foreshadow in scene.get('foreshadowing_planted', []):
                result.append({
                    'scene': scene.get('scene_id'),
                    **foreshadow
                })
        return result

    def get_scene_ending_state(self, scene_id: str) -> Optional[Dict]:
        """Get the ending state of a specific scene."""
        scene = self.get_scene_entry(scene_id)
        if scene:
            return scene.get('scene_ending_state')
        return None

    def get_last_scene_for_character(self, char_id: str) -> Optional[Dict]:
        """Get the most recent scene featuring a character."""
        scenes = self.get_character_scenes(char_id)
        return scenes[-1] if scenes else None

    def count_scenes(self) -> int:
        """Get total number of scenes."""
        return len(self.history['scene_history'])

    def get_word_count_total(self) -> int:
        """Get estimated total word count from all scenes."""
        # This would need actual word counts stored in scene data
        return self.count_scenes() * 800  # Estimate
