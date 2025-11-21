"""
Plot thread tracking operations.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class PlotManager:
    """Manage plot threads database."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.plot_data = self.load()

    def load(self) -> Dict:
        """Load plot database."""
        if self.db_path.exists():
            with open(self.db_path, 'r') as f:
                return json.load(f)
        return {
            "plot_threads": {},
            "setup_payoff_pairs": {}
        }

    def save(self) -> None:
        """Save plot database."""
        with open(self.db_path, 'w') as f:
            json.dump(self.plot_data, f, indent=2)

    # Plot thread methods
    def add_plot_thread(self, thread_data: Dict) -> str:
        """Add new plot thread."""
        thread_id = thread_data['thread_id']
        self.plot_data['plot_threads'][thread_id] = thread_data
        self.save()
        logger.info(f"Added plot thread: {thread_data.get('name', thread_id)}")
        return thread_id

    def get_plot_thread(self, thread_id: str) -> Optional[Dict]:
        """Get plot thread by ID."""
        return self.plot_data['plot_threads'].get(thread_id)

    def get_all_plot_threads(self) -> Dict[str, Dict]:
        """Get all plot threads."""
        return self.plot_data['plot_threads']

    def get_main_plot(self) -> Optional[Dict]:
        """Get the main plot thread."""
        for thread in self.plot_data['plot_threads'].values():
            if thread.get('type') == 'main_plot':
                return thread
        return None

    def get_subplots(self) -> List[Dict]:
        """Get all subplot threads."""
        result = []
        for thread in self.plot_data['plot_threads'].values():
            if thread.get('type') != 'main_plot':
                result.append(thread)
        return result

    def get_active_threads(self, chapter: int) -> List[Dict]:
        """Get all threads active at a given chapter."""
        result = []
        for thread in self.plot_data['plot_threads'].values():
            if thread.get('status') == 'active':
                setup = thread.get('setup', {})
                resolution = thread.get('resolution', {})
                setup_chapter = setup.get('chapter', 0)
                resolution_chapter = resolution.get('chapter', 999)

                if setup_chapter <= chapter <= resolution_chapter:
                    result.append(thread)
        return result

    def add_development(self, thread_id: str, development: Dict) -> None:
        """Add a development to a plot thread."""
        thread = self.get_plot_thread(thread_id)
        if thread:
            if 'developments' not in thread:
                thread['developments'] = []
            thread['developments'].append(development)
            self.save()

    def update_thread_status(self, thread_id: str, status: str) -> None:
        """Update the status of a plot thread."""
        thread = self.get_plot_thread(thread_id)
        if thread:
            thread['status'] = status
            self.save()

    def add_clue(self, thread_id: str, clue: str) -> None:
        """Add a clue to a plot thread."""
        thread = self.get_plot_thread(thread_id)
        if thread:
            if 'active_clues' not in thread:
                thread['active_clues'] = []
            if clue not in thread['active_clues']:
                thread['active_clues'].append(clue)
            self.save()

    def resolve_red_herring(self, thread_id: str, herring_index: int, resolution_chapter: int) -> None:
        """Mark a red herring as resolved."""
        thread = self.get_plot_thread(thread_id)
        if thread and 'red_herrings' in thread:
            if herring_index < len(thread['red_herrings']):
                thread['red_herrings'][herring_index]['resolved'] = f"ch{resolution_chapter:02d}"
                self.save()

    # Setup/Payoff methods
    def add_setup_payoff(self, sp_data: Dict) -> str:
        """Add new setup/payoff pair."""
        sp_id = sp_data['id']
        self.plot_data['setup_payoff_pairs'][sp_id] = sp_data
        self.save()
        logger.info(f"Added setup/payoff: {sp_data.get('element', sp_id)}")
        return sp_id

    def get_setup_payoff(self, sp_id: str) -> Optional[Dict]:
        """Get setup/payoff pair by ID."""
        return self.plot_data['setup_payoff_pairs'].get(sp_id)

    def get_all_setup_payoffs(self) -> Dict[str, Dict]:
        """Get all setup/payoff pairs."""
        return self.plot_data['setup_payoff_pairs']

    def get_planted_setups(self) -> List[Dict]:
        """Get all setups that have been planted but not paid off."""
        result = []
        for sp in self.plot_data['setup_payoff_pairs'].values():
            if sp.get('status') == 'planted':
                result.append(sp)
        return result

    def mark_payoff_complete(self, sp_id: str) -> None:
        """Mark a setup/payoff as complete."""
        sp = self.get_setup_payoff(sp_id)
        if sp:
            sp['status'] = 'complete'
            self.save()

    def get_pending_payoffs_for_chapter(self, chapter: int) -> List[Dict]:
        """Get all payoffs expected in a chapter."""
        result = []
        for sp in self.plot_data['setup_payoff_pairs'].values():
            if sp.get('status') == 'planted':
                payoff = sp.get('payoff', {})
                if payoff.get('chapter') == chapter:
                    result.append(sp)
        return result

    # Utility methods
    def get_plot_summary(self, chapter: int) -> Dict:
        """Get a summary of plot state at a given chapter."""
        active_threads = self.get_active_threads(chapter)
        pending_payoffs = self.get_pending_payoffs_for_chapter(chapter)

        return {
            'active_threads': active_threads,
            'pending_payoffs': pending_payoffs,
            'planted_setups': self.get_planted_setups()
        }

    def validate_all_threads_resolved(self) -> List[Dict]:
        """Check that all plot threads are resolved."""
        unresolved = []
        for thread in self.plot_data['plot_threads'].values():
            if thread.get('status') != 'resolved':
                unresolved.append(thread)
        return unresolved

    def validate_all_payoffs_complete(self) -> List[Dict]:
        """Check that all setups have payoffs."""
        incomplete = []
        for sp in self.plot_data['setup_payoff_pairs'].values():
            if sp.get('status') != 'complete':
                incomplete.append(sp)
        return incomplete
