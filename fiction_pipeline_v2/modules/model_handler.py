"""
Unified AI model interface.
Handles both Claude and Gemini APIs.
"""

import os
import time
import logging
import json
from typing import Dict, List, Optional, Any
from anthropic import Anthropic
import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class ModelHandler:
    """Unified interface for AI models."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config

        # Initialize Claude
        self.claude_client = Anthropic(
            api_key=os.environ.get("ANTHROPIC_API_KEY")
        )

        # Initialize Gemini
        genai.configure(api_key=os.environ.get("GOOGLE_API_KEY"))

        self.usage_stats = {
            'claude': {'calls': 0, 'input_tokens': 0, 'output_tokens': 0, 'cost': 0.0},
            'gemini': {'calls': 0, 'input_tokens': 0, 'output_tokens': 0, 'cost': 0.0}
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=60)
    )
    def generate_with_claude(
        self,
        messages: List[Dict],
        temperature: float = 0.8,
        max_tokens: int = 16000
    ) -> str:
        """Generate with Claude Sonnet 4.5."""
        model = self.config.get('claude', {}).get('model', 'claude-sonnet-4-5-20250929')

        response = self.claude_client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=messages
        )

        # Track usage
        self.usage_stats['claude']['calls'] += 1
        self.usage_stats['claude']['input_tokens'] += response.usage.input_tokens
        self.usage_stats['claude']['output_tokens'] += response.usage.output_tokens

        # Calculate cost
        pricing = self.config.get('claude', {}).get('pricing', {'input': 3.0, 'output': 15.0})
        input_cost = response.usage.input_tokens / 1_000_000 * pricing['input']
        output_cost = response.usage.output_tokens / 1_000_000 * pricing['output']
        self.usage_stats['claude']['cost'] += input_cost + output_cost

        logger.info(f"Claude call: {response.usage.input_tokens} in, {response.usage.output_tokens} out")

        return response.content[0].text

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=60)
    )
    def generate_with_gemini(
        self,
        prompt: str,
        temperature: float = 0.3,
        max_output_tokens: int = 16384
    ) -> str:
        """Generate with Gemini 2.5 Pro."""
        model_name = self.config.get('gemini', {}).get('model', 'gemini-2.5-pro')
        model = genai.GenerativeModel(model_name)

        response = model.generate_content(
            prompt,
            generation_config={
                'temperature': temperature,
                'max_output_tokens': max_output_tokens
            }
        )

        # Track usage
        self.usage_stats['gemini']['calls'] += 1

        # Approximate token counting
        if hasattr(response, 'usage_metadata'):
            input_tokens = getattr(response.usage_metadata, 'prompt_token_count', 0)
            output_tokens = getattr(response.usage_metadata, 'candidates_token_count', 0)
            self.usage_stats['gemini']['input_tokens'] += input_tokens
            self.usage_stats['gemini']['output_tokens'] += output_tokens

            # Calculate cost
            pricing = self.config.get('gemini', {}).get('pricing', {'input': 0.075, 'output': 0.30})
            input_cost = input_tokens / 1_000_000 * pricing['input']
            output_cost = output_tokens / 1_000_000 * pricing['output']
            self.usage_stats['gemini']['cost'] += input_cost + output_cost

        logger.info(f"Gemini call completed")

        return response.text

    def generate_with_gemini_json(
        self,
        prompt: str,
        temperature: float = 0.3
    ) -> Dict:
        """Generate with Gemini and parse JSON response."""
        response_text = self.generate_with_gemini(prompt, temperature)

        # Extract JSON from response
        try:
            # Try to find JSON in response
            if '```json' in response_text:
                json_str = response_text.split('```json')[1].split('```')[0]
            elif '```' in response_text:
                json_str = response_text.split('```')[1].split('```')[0]
            else:
                json_str = response_text

            return json.loads(json_str.strip())
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.debug(f"Response text: {response_text}")
            raise

    def get_usage_stats(self) -> Dict:
        """Get current usage statistics."""
        return self.usage_stats.copy()

    def get_total_cost(self) -> float:
        """Get total cost across all models."""
        return self.usage_stats['claude']['cost'] + self.usage_stats['gemini']['cost']

    def reset_stats(self) -> None:
        """Reset usage statistics."""
        self.usage_stats = {
            'claude': {'calls': 0, 'input_tokens': 0, 'output_tokens': 0, 'cost': 0.0},
            'gemini': {'calls': 0, 'input_tokens': 0, 'output_tokens': 0, 'cost': 0.0}
        }

    def log_usage_summary(self) -> None:
        """Log a summary of API usage."""
        logger.info("=" * 50)
        logger.info("API Usage Summary")
        logger.info("=" * 50)
        logger.info(f"Claude: {self.usage_stats['claude']['calls']} calls, "
                   f"{self.usage_stats['claude']['input_tokens']} input tokens, "
                   f"{self.usage_stats['claude']['output_tokens']} output tokens, "
                   f"${self.usage_stats['claude']['cost']:.2f}")
        logger.info(f"Gemini: {self.usage_stats['gemini']['calls']} calls, "
                   f"{self.usage_stats['gemini']['input_tokens']} input tokens, "
                   f"{self.usage_stats['gemini']['output_tokens']} output tokens, "
                   f"${self.usage_stats['gemini']['cost']:.2f}")
        logger.info(f"Total Cost: ${self.get_total_cost():.2f}")
        logger.info("=" * 50)
