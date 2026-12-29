"""Conversational instinct ("taste") hill-climber & Gujarati<->English Language Teacher."""

from .tutor import (
    GujjuTutor,
    TasteTranslator,
    detect_lang_with_gujlish,
    format_lesson,
    g2p_pronunciation,
    gujlish_to_gujarati,
)

__all__ = [
    "GujjuTutor",
    "TasteTranslator",
    "detect_lang_with_gujlish",
    "format_lesson",
    "g2p_pronunciation",
    "gujlish_to_gujarati",
]
