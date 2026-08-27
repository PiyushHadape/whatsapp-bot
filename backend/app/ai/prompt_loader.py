"""
Prompt Loader — selects the correct master prompt based on bot category.

To add a new category (e.g. clinic, salon, hotel):
1. Create app/ai/prompts/clinic_prompt.py with SYSTEM_PROMPT
2. Add "clinic" to _PROMPT_MAP below
"""

import logging
from typing import Optional

from .prompts import gym_prompt, restaurant_prompt, grocery_prompt

logger = logging.getLogger(__name__)

# ── Category → Master Prompt mapping ────────────────────────────────────────
# Add new categories here. No other file needs to change.

_PROMPT_MAP = {
    "gym": gym_prompt.SYSTEM_PROMPT,
    "restaurant": restaurant_prompt.SYSTEM_PROMPT,
    "grocery": grocery_prompt.SYSTEM_PROMPT,
}


def get_master_prompt(category: str) -> Optional[str]:
    """
    Return the master prompt template for a given business category.
    Returns None if category is not registered.
    """
    prompt = _PROMPT_MAP.get(category.lower())
    if not prompt:
        logger.warning(f"No master prompt found for category: {category}")
    return prompt


def get_supported_categories():
    """Return list of supported bot categories."""
    return list(_PROMPT_MAP.keys())
