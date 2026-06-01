"""AI commentary generation with Ollama + rule-based fallback."""

from __future__ import annotations

import logging
import random

logger = logging.getLogger(__name__)

TEMPLATES: dict[str, list[str]] = {
    "sports": [
        "Incredible moment! The action reaches fever pitch at this point.",
        "What a play! The crowd erupts as the game reaches its climax.",
        "Unbelievable athleticism on display — this is what sport is all about.",
        "A defining moment in this contest — the energy is electric.",
        "Pure drama! This is the kind of moment that makes history.",
    ],
    "lecture": [
        "Key insight delivered here — a moment worth revisiting.",
        "A brilliant explanation that cuts straight to the heart of the topic.",
        "The speaker lands a pivotal concept — this is essential viewing.",
        "An aha moment — the kind of clarity that transforms understanding.",
        "Core knowledge distilled perfectly — bookmark this section.",
    ],
    "podcast": [
        "The conversation hits a peak — a standout exchange.",
        "A candid revelation surfaces — the dialogue reaches its most compelling point.",
        "Fascinating perspective shared here — the kind of insight listeners crave.",
        "The hosts click on a powerful topic — genuine chemistry on display.",
        "A thought-provoking moment — this will spark conversations.",
    ],
    "wedding": [
        "A beautiful moment captured — pure emotion on display.",
        "Love fills the frame — a memory that will last a lifetime.",
        "Tears of joy and heartfelt laughter — the perfect wedding moment.",
        "An unforgettable instant — the kind that makes memories eternal.",
        "Pure magic caught on camera — this is what celebrations are made of.",
    ],
    "gaming": [
        "Huge play! This is what the crowd came to see.",
        "An incredible sequence — skill and split-second decision making at its finest.",
        "Game-changing moment! The momentum shifts in spectacular fashion.",
        "Clutch performance under pressure — this player delivers when it counts.",
        "Unreal! The highlights don't get better than this.",
    ],
    "cooking": [
        "Masterful technique on show — a critical step in the dish.",
        "Perfection takes shape — culinary artistry in its finest moment.",
        "The dish comes alive right here — a transformative step in the recipe.",
        "Expert hands at work — this technique elevates the entire creation.",
        "A defining moment in the recipe — flavours align beautifully.",
    ],
    "conference": [
        "An important point lands — the room takes notice.",
        "A powerful statement that shifts the conversation entirely.",
        "Industry-defining insight shared — this will be widely referenced.",
        "The speaker commands attention — a pivotal moment in the session.",
        "A breakthrough idea articulated — the audience leans in.",
    ],
    "general": [
        "A highlight moment — the excitement peaks right here.",
        "Something special unfolds — this is a moment to remember.",
        "The energy surges — an unmistakable peak in the action.",
        "A standout instant captured in full — compelling from start to finish.",
        "The moment everyone will be talking about — don't miss this.",
    ],
}

OLLAMA_PROMPT = """You are a professional sports and event commentator.
Generate a single sentence of exciting commentary for a highlight clip from a {content_type} video.
The highlight occurs at {timestamp:.1f} seconds and has an excitement score of {score:.2f}/1.0.
Reply with only the commentary sentence, no quotes, no explanation."""


def _try_ollama(content_type: str, timestamp: float, score: float) -> str | None:
    """Attempt to generate commentary via Ollama. Returns None on any failure."""
    try:
        import ollama
        prompt = OLLAMA_PROMPT.format(
            content_type=content_type,
            timestamp=timestamp,
            score=score,
        )
        response = ollama.chat(
            model="llama3.2",
            messages=[{"role": "user", "content": prompt}],
        )
        text = response["message"]["content"].strip()
        if text:
            logger.info("Ollama commentary generated for %.1fs", timestamp)
            return text
    except Exception as exc:
        logger.debug("Ollama unavailable: %s", exc)
    return None


def generate_commentary(
    content_type: str,
    timestamp: float,
    score: float,
    used_texts: set[str] | None = None,
) -> str:
    """
    Generate a commentary line for a highlight moment.

    Tries Ollama first; falls back to a randomly selected rule-based template.
    Avoids repeating commentary within the same job if used_texts is provided.
    """
    if used_texts is None:
        used_texts = set()

    text = _try_ollama(content_type, timestamp, score)
    if text and text not in used_texts:
        used_texts.add(text)
        return text

    pool = TEMPLATES.get(content_type, TEMPLATES["general"])
    available = [t for t in pool if t not in used_texts]
    if not available:
        available = pool

    chosen = random.choice(available)
    used_texts.add(chosen)
    return chosen
