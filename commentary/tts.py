"""Text-to-speech using edge-tts (Microsoft voices, free)."""

import asyncio
import logging
import os
import edge_tts

logger = logging.getLogger(__name__)

VOICES = {
    "sports":     "en-US-GuyNeural",
    "gaming":     "en-US-GuyNeural",
    "wedding":    "en-US-JennyNeural",
    "cooking":    "en-US-JennyNeural",
    "lecture":    "en-US-AriaNeural",
    "conference": "en-US-AriaNeural",
    "podcast":    "en-US-AriaNeural",
    "general":    "en-US-GuyNeural",
}


async def _synthesise(text: str, voice: str, output_path: str) -> None:
    """Run the edge-tts synthesis coroutine."""
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)


def text_to_speech(
    text: str,
    content_type: str,
    output_dir: str,
    filename: str,
) -> str:
    """
    Convert text to an MP3 audio file using edge-tts.

    Selects a voice appropriate for the content type.
    Returns the path to the generated MP3 file.
    """
    voice = VOICES.get(content_type, VOICES["general"])
    output_path = os.path.join(output_dir, filename)

    try:
        asyncio.run(_synthesise(text, voice, output_path))
        logger.info("TTS generated: %s (voice=%s)", output_path, voice)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(_synthesise(text, voice, output_path))
        finally:
            loop.close()
        logger.info("TTS generated via new loop: %s", output_path)
    except Exception as exc:
        logger.error("TTS failed for '%s': %s", text[:40], exc)
        raise

    return output_path
