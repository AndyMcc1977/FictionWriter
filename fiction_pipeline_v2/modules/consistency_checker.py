"""
Validation logic for consistency checking.
"""

import re
import json
import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class ChangeRequest:
    """Single required change to scene."""

    def __init__(self, change_data: Dict):
        self.change_id = change_data.get('change_id', 'unknown')
        self.type = change_data.get('type', 'unknown')
        self.severity = change_data.get('severity', 'medium')
        self.location = change_data.get('location', '')
        self.current_text = change_data.get('current_text', '')
        self.required_change = change_data.get('required_change', '')
        self.reason = change_data.get('reason', '')
        self.context = change_data.get('context', '')
        self.action = change_data.get('action', 'replace')

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            'change_id': self.change_id,
            'type': self.type,
            'severity': self.severity,
            'location': self.location,
            'current_text': self.current_text,
            'required_change': self.required_change,
            'reason': self.reason,
            'context': self.context,
            'action': self.action
        }


class ValidationResult:
    """Enhanced validation result with change requests."""

    def __init__(self, scene_id: str):
        self.scene_id = scene_id
        self.status = "PASS"
        self.changes: List[ChangeRequest] = []
        self.approvals: List[Dict] = []
        self.categories: Dict[str, Dict] = {}

    def add_change(self, change: ChangeRequest) -> None:
        """Add a required change."""
        self.changes.append(change)
        if change.severity == "critical":
            self.status = "REQUIRES_CHANGES"
        elif self.status == "PASS" and change.severity == "medium":
            self.status = "WARNING"

    def add_approval(self, category: str, note: str) -> None:
        """Add an approval note."""
        self.approvals.append({"category": category, "note": note})

    def add_category(self, category: str, errors: List[Dict]) -> None:
        """Add validation results for a category."""
        status = "PASS"
        if any(e.get('severity') == 'high' or e.get('severity') == 'critical' for e in errors):
            status = "FAIL"
        elif errors:
            status = "WARNING"

        self.categories[category] = {
            'status': status,
            'issues_found': len(errors),
            'errors': errors
        }

        # Add as change requests
        for error in errors:
            if error.get('severity') in ['high', 'critical']:
                self.add_change(ChangeRequest(error))

    def add_warning(self, category: str, message: str) -> None:
        """Add a warning."""
        if category not in self.categories:
            self.categories[category] = {'status': 'WARNING', 'issues_found': 0, 'errors': []}
        self.categories[category]['errors'].append({
            'type': 'warning',
            'severity': 'low',
            'message': message
        })
        self.categories[category]['issues_found'] += 1

    def has_required_changes(self) -> bool:
        """Check if there are required changes."""
        return len(self.changes) > 0

    def has_critical_errors(self) -> bool:
        """Check if there are critical errors."""
        return any(c.severity == "critical" for c in self.changes)

    def to_dict(self) -> Dict:
        """Convert to dictionary for saving."""
        return {
            'scene_id': self.scene_id,
            'status': self.status,
            'changes': [c.to_dict() for c in self.changes],
            'approvals': self.approvals,
            'categories': self.categories,
            'total_changes': len(self.changes),
            'critical_changes': sum(1 for c in self.changes if c.severity == 'critical')
        }


class ConsistencyChecker:
    """Validation logic for scene consistency."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def validate_character_names(self, scene_text: str,
                                 character_reference: List[Dict]) -> List[Dict]:
        """Check all character names match canonical forms."""
        errors = []

        for char in character_reference:
            canonical = char.get('canonical_name', '')
            narration_name = char.get('name_variants', {}).get('use_in_narration', canonical)
            never_use = char.get('name_variants', {}).get('never_use', [])

            # Check for forbidden names
            for forbidden in never_use:
                # Use word boundaries to avoid false positives
                pattern = r'\b' + re.escape(forbidden) + r'\b'
                matches = list(re.finditer(pattern, scene_text, re.IGNORECASE))

                for match in matches:
                    # Get context (50 chars before/after)
                    start = max(0, match.start() - 50)
                    end = min(len(scene_text), match.end() + 50)
                    context = scene_text[start:end]

                    # Check if in dialogue
                    in_dialogue = self._is_in_dialogue(scene_text, match.start())

                    errors.append({
                        'change_id': f"name_{len(errors) + 1:03d}",
                        'type': 'character_name_error',
                        'severity': 'critical' if not in_dialogue else 'medium',
                        'character': canonical,
                        'current_text': match.group(),
                        'required_change': narration_name,
                        'reason': f"Use '{narration_name}' in narration, never '{forbidden}'",
                        'context': context,
                        'location': f"position {match.start()}",
                        'action': 'replace'
                    })

        return errors

    def _is_in_dialogue(self, text: str, position: int) -> bool:
        """Check if a position in text is within dialogue."""
        # Simple heuristic: count quotes before position
        before = text[:position]
        quote_count = before.count('"') + before.count('"') + before.count('"')
        return quote_count % 2 == 1

    def validate_timeline(self, scene_text: str,
                         timeline_requirements: Dict) -> List[Dict]:
        """Check timeline consistency."""
        errors = []

        # Check for time references that contradict requirements
        expected_duration = timeline_requirements.get('duration_minutes', 30)
        time_of_day = timeline_requirements.get('time_of_day', '')

        # Look for explicit time mentions that might contradict
        time_patterns = [
            (r'(\d+)\s*hours?\s*(?:had\s+)?passed', 'hours'),
            (r'(\d+)\s*minutes?\s*(?:had\s+)?passed', 'minutes'),
        ]

        for pattern, unit in time_patterns:
            matches = re.finditer(pattern, scene_text, re.IGNORECASE)
            for match in matches:
                amount = int(match.group(1))
                if unit == 'hours':
                    amount *= 60

                if abs(amount - expected_duration) > expected_duration * 0.5:
                    errors.append({
                        'change_id': f"time_{len(errors) + 1:03d}",
                        'type': 'timeline_inconsistency',
                        'severity': 'medium',
                        'current_text': match.group(),
                        'required_change': f"Approximately {expected_duration} minutes",
                        'reason': f"Scene duration is {expected_duration} minutes",
                        'context': scene_text[max(0, match.start()-30):match.end()+30],
                        'location': f"position {match.start()}",
                        'action': 'replace'
                    })

        return errors

    def validate_character_knowledge(self, scene_text: str,
                                     character_reference: List[Dict]) -> List[Dict]:
        """Check that characters don't know things they shouldn't."""
        errors = []
        # This would require AI analysis - return empty for now
        # The actual validation will be done by Gemini in the full pipeline
        return errors

    def validate_emotional_arcs(self, scene_text: str,
                               character_reference: List[Dict]) -> List[Dict]:
        """Check emotional progression consistency."""
        errors = []
        # This requires AI analysis - return empty for now
        return errors

    def validate_world_rules(self, scene_text: str,
                            world_rules: List[Dict]) -> List[Dict]:
        """Check world rules are followed."""
        errors = []

        for rule in world_rules:
            if rule.get('importance') == 'critical':
                specifics = rule.get('specifics', [])
                for specific in specifics:
                    # Check for violations based on rule type
                    if 'No ' in specific:
                        forbidden = specific.replace('No ', '').strip()
                        if forbidden.lower() in scene_text.lower():
                            errors.append({
                                'change_id': f"rule_{len(errors) + 1:03d}",
                                'type': 'world_rule_violation',
                                'severity': 'critical',
                                'current_text': forbidden,
                                'required_change': 'Remove or replace',
                                'reason': f"World rule violation: {specific}",
                                'context': '',
                                'location': 'multiple',
                                'action': 'remove'
                            })

        return errors

    def validate_mandatory_elements(self, scene_text: str,
                                   mandatory_elements: List[str]) -> List[Dict]:
        """Check that all mandatory elements are present."""
        errors = []

        for element in mandatory_elements:
            # Simple check - look for key words from element
            key_words = element.lower().split()
            found = any(word in scene_text.lower() for word in key_words if len(word) > 3)

            if not found:
                errors.append({
                    'change_id': f"elem_{len(errors) + 1:03d}",
                    'type': 'missing_mandatory_element',
                    'severity': 'high',
                    'current_text': '',
                    'required_change': f"Include: {element}",
                    'reason': f"Mandatory element missing: {element}",
                    'context': '',
                    'location': 'scene',
                    'action': 'add'
                })

        return errors

    def validate_word_count(self, scene_text: str, target: int) -> Optional[Dict]:
        """Check word count is within acceptable range."""
        word_count = len(scene_text.split())
        min_count = int(target * 0.75)
        max_count = int(target * 1.25)

        if word_count < min_count or word_count > max_count:
            return {
                'type': 'word_count',
                'severity': 'low',
                'actual': word_count,
                'target': target,
                'range': f"{min_count}-{max_count}",
                'message': f"Word count {word_count} outside range ({min_count}-{max_count})"
            }
        return None

    def run_all_validations(self, scene_text: str,
                           scene_context: Dict) -> ValidationResult:
        """Run all validation checks on a scene."""
        result = ValidationResult(scene_context.get('scene_id', 'unknown'))

        # Character names
        char_ref = scene_context.get('character_reference', [])
        name_errors = self.validate_character_names(scene_text, char_ref)
        result.add_category('character_names', name_errors)

        # Timeline
        timeline_req = scene_context.get('timeline_position', {})
        timeline_errors = self.validate_timeline(scene_text, timeline_req)
        result.add_category('timeline', timeline_errors)

        # World rules
        world_rules = scene_context.get('world_rules_active', [])
        world_errors = self.validate_world_rules(scene_text, world_rules)
        result.add_category('world_rules', world_errors)

        # Mandatory elements
        mandatory = scene_context.get('mandatory_story_elements', [])
        element_errors = self.validate_mandatory_elements(scene_text, mandatory)
        result.add_category('mandatory_elements', element_errors)

        # Word count
        target_words = scene_context.get('writing_directives', {}).get('word_count', 800)
        wc_error = self.validate_word_count(scene_text, target_words)
        if wc_error:
            result.add_warning('word_count', wc_error['message'])

        return result
