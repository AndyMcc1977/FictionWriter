"""
Timeline operations.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class TimelineManager:
    """Manage timeline database."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.timeline_data = self.load()

    def load(self) -> Dict:
        """Load timeline database."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                return json.load(f)
        return {
            "timeline": {
                "story_start": None,
                "story_end": None,
                "total_story_days": 0,
                "current_time": None,
                "current_chapter": 0,
                "current_scene": 0,
                "events": [],
                "time_skips": [],
                "validation_notes": {}
            }
        }

    def save(self) -> None:
        """Save timeline database."""
        with open(self.db_path, 'w') as f:
            json.dump(self.timeline_data, f, indent=2)

    def get_timeline(self) -> Dict:
        """Get the full timeline."""
        return self.timeline_data.get('timeline', {})

    def set_story_bounds(self, start: str, end: str) -> None:
        """Set story start and end times."""
        self.timeline_data['timeline']['story_start'] = start
        self.timeline_data['timeline']['story_end'] = end
        self.save()

    def add_event(self, event_data: Dict) -> str:
        """Add new event to timeline."""
        event_id = event_data['event_id']
        self.timeline_data['timeline']['events'].append(event_data)
        self.save()
        logger.info(f"Added event: {event_data.get('event', event_id)}")
        return event_id

    def get_event(self, event_id: str) -> Optional[Dict]:
        """Get event by ID."""
        for event in self.timeline_data['timeline']['events']:
            if event.get('event_id') == event_id:
                return event
        return None

    def get_events_for_scene(self, scene_id: str) -> List[Dict]:
        """Get all events for a specific scene."""
        result = []
        for event in self.timeline_data['timeline']['events']:
            if event.get('scene_id') == scene_id:
                result.append(event)
        return result

    def get_events_for_chapter(self, chapter: int) -> List[Dict]:
        """Get all events for a chapter."""
        result = []
        for event in self.timeline_data['timeline']['events']:
            if event.get('chapter') == chapter:
                result.append(event)
        return result

    def get_current_time(self) -> Optional[str]:
        """Get current story time."""
        return self.timeline_data['timeline'].get('current_time')

    def update_current_time(self, time: str, chapter: int, scene: int) -> None:
        """Update current story time."""
        self.timeline_data['timeline']['current_time'] = time
        self.timeline_data['timeline']['current_chapter'] = chapter
        self.timeline_data['timeline']['current_scene'] = scene
        self.save()

    def add_time_skip(self, skip_data: Dict) -> None:
        """Add a time skip between scenes."""
        self.timeline_data['timeline']['time_skips'].append(skip_data)
        self.save()

    def get_time_skip_before(self, scene_id: str) -> Optional[Dict]:
        """Get time skip that occurs before a scene."""
        for skip in self.timeline_data['timeline']['time_skips']:
            if skip.get('before_scene') == scene_id:
                return skip
        return None

    def get_character_location_at_time(self, char_id: str, time: str) -> Optional[str]:
        """Get where a character was at a specific time."""
        # Find events in chronological order
        for event in sorted(self.timeline_data['timeline']['events'],
                          key=lambda e: e.get('timestamp', {}).get('absolute', '')):
            if event.get('timestamp', {}).get('absolute', '') > time:
                break
            if char_id in event.get('characters_present', []):
                return event.get('location')
        return None

    def validate_character_can_be_present(self, char_id: str, location: str,
                                         time: str, travel_times: Dict) -> bool:
        """Validate that a character can be at a location at a given time."""
        # Get previous location
        prev_location = None
        prev_time = None

        for event in sorted(self.timeline_data['timeline']['events'],
                          key=lambda e: e.get('timestamp', {}).get('absolute', '')):
            if event.get('timestamp', {}).get('absolute', '') >= time:
                break
            if char_id in event.get('characters_present', []):
                prev_location = event.get('location')
                prev_time = event.get('timestamp', {}).get('absolute')

        if prev_location is None or prev_location == location:
            return True

        # Check travel time (simplified - would need more complex time parsing in production)
        # This is a placeholder for actual travel time validation
        return True

    def get_events_in_range(self, start_time: str, end_time: str) -> List[Dict]:
        """Get all events within a time range."""
        result = []
        for event in self.timeline_data['timeline']['events']:
            event_time = event.get('timestamp', {}).get('absolute', '')
            if start_time <= event_time <= end_time:
                result.append(event)
        return result

    def validate_no_paradoxes(self) -> List[Dict]:
        """Check for timeline paradoxes (character in two places at once)."""
        paradoxes = []
        # Group events by timestamp
        events_by_time = {}
        for event in self.timeline_data['timeline']['events']:
            time = event.get('timestamp', {}).get('absolute', '')
            if time not in events_by_time:
                events_by_time[time] = []
            events_by_time[time].append(event)

        # Check for characters in multiple locations at same time
        for time, events in events_by_time.items():
            char_locations = {}
            for event in events:
                location = event.get('location')
                for char_id in event.get('characters_present', []):
                    if char_id in char_locations and char_locations[char_id] != location:
                        paradoxes.append({
                            'character': char_id,
                            'time': time,
                            'location_1': char_locations[char_id],
                            'location_2': location
                        })
                    char_locations[char_id] = location

        return paradoxes

    def get_timeline_position_for_scene(self, scene_id: str) -> Dict:
        """Get timeline context for a specific scene."""
        events = self.get_events_for_scene(scene_id)
        if events:
            event = events[0]
            return {
                'absolute': event.get('timestamp', {}).get('absolute'),
                'story_day': event.get('timestamp', {}).get('story_day'),
                'time_of_day': event.get('timestamp', {}).get('time_of_day'),
                'duration_minutes': event.get('duration_minutes')
            }
        return {}
