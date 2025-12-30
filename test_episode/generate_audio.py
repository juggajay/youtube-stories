"""
Generate audio narration using ElevenLabs API
"""

import os
import json
import re
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")

# Install elevenlabs if needed
try:
    from elevenlabs import ElevenLabs
except ImportError:
    print("Installing elevenlabs...")
    import subprocess
    subprocess.check_call(["pip", "install", "elevenlabs"])
    from elevenlabs import ElevenLabs

client = ElevenLabs(api_key=ELEVENLABS_API_KEY)


def process_script_for_audio(script_text: str) -> str:
    """
    Process pacing markers into SSML-like pauses.
    ElevenLabs handles natural pauses, but we can add explicit breaks.
    Also strips any errant sensory markers that shouldn't be read aloud.
    """

    processed = script_text

    # FIRST: Strip any sensory markers that shouldn't be read aloud
    # These are errors from the LLM - sensory details should be prose, not markers
    processed = re.sub(r'\[SOUND[^\]]*\]', '', processed)
    processed = re.sub(r'\[SMELL[^\]]*\]', '', processed)
    processed = re.sub(r'\[TOUCH[^\]]*\]', '', processed)
    processed = re.sub(r'\[TASTE[^\]]*\]', '', processed)
    processed = re.sub(r'\[TEMPERATURE[^\]]*\]', '', processed)
    processed = re.sub(r'\[SIGHT[^\]]*\]', '', processed)

    # Also strip any other bracketed markers that aren't our pacing markers
    # But preserve [PAUSE], [LONG PAUSE], [BEAT], [SLOWER], [HUSHED]
    # This catches things like [sound of crickets] with lowercase
    processed = re.sub(r'\[sound[^\]]*\]', '', processed, flags=re.IGNORECASE)
    processed = re.sub(r'\[smell[^\]]*\]', '', processed, flags=re.IGNORECASE)
    processed = re.sub(r'\[touch[^\]]*\]', '', processed, flags=re.IGNORECASE)
    processed = re.sub(r'\[taste[^\]]*\]', '', processed, flags=re.IGNORECASE)
    processed = re.sub(r'\[temperature[^\]]*\]', '', processed, flags=re.IGNORECASE)

    # Convert pacing markers to natural pauses
    # ElevenLabs respects ellipsis and punctuation for pacing

    # [LONG PAUSE] -> extended pause with ellipsis
    processed = re.sub(r'\[LONG PAUSE\]', '... ... ...', processed)

    # [PAUSE] -> medium pause
    processed = re.sub(r'\[PAUSE\]', '...', processed)

    # [BEAT] -> brief hesitation
    processed = re.sub(r'\[BEAT\]', '..', processed)

    # [SLOWER] -> we'll just leave a note, ElevenLabs handles pacing
    processed = re.sub(r'\[SLOWER\]', '', processed)

    # [HUSHED] -> we'll adjust this section (ElevenLabs doesn't support inline volume)
    processed = re.sub(r'\[HUSHED\]', '', processed)

    # Clean up any double spaces left behind
    processed = re.sub(r'  +', ' ', processed)

    return processed


def generate_audio(script_path: Path, output_path: Path):
    """Generate audio from script using ElevenLabs."""

    # Load script
    with open(script_path) as f:
        script_data = json.load(f)

    script_text = script_data.get("script_text", "")
    title = script_data.get("title", "Untitled")

    if not script_text:
        print("ERROR: No script text found!")
        return None

    # Process for audio
    processed_text = process_script_for_audio(script_text)

    print(f"Generating audio for: {title}")
    print(f"Text length: {len(processed_text)} characters")
    print(f"Voice ID: {ELEVENLABS_VOICE_ID}")
    print("\nGenerating... (this may take a minute)")

    try:
        # Generate audio using ElevenLabs
        audio_generator = client.text_to_speech.convert(
            voice_id=ELEVENLABS_VOICE_ID,
            text=processed_text,
            model_id="eleven_multilingual_v2",
            voice_settings={
                "stability": 0.7,
                "similarity_boost": 0.8,
                "style": 0.4,
                "use_speaker_boost": True
            }
        )

        # Save audio file
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "wb") as f:
            for chunk in audio_generator:
                f.write(chunk)

        # Get file size
        file_size = output_path.stat().st_size / (1024 * 1024)  # MB

        print(f"\nSUCCESS: Audio saved to {output_path}")
        print(f"File size: {file_size:.2f} MB")

        return str(output_path)

    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")
        return None


if __name__ == "__main__":
    print("\n" + "="*50)
    print("ELEVENLABS AUDIO GENERATOR")
    print("="*50)

    script_path = Path("test_episode/episode_script.json")
    output_path = Path("test_episode/audio/narration.mp3")

    result = generate_audio(script_path, output_path)

    if result:
        print("\n" + "="*50)
        print("Audio generation complete!")
        print("="*50)
