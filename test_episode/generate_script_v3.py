"""
Generate a Keeper script from a sample story using Google Gemini
Uses Master Prompt v3
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# Load the v3 master prompt
PROMPT_PATH = Path(__file__).parent.parent / "docs/prompts/keeper_master_prompt_v3.md"
with open(PROMPT_PATH) as f:
    KEEPER_SYSTEM_PROMPT = f.read()


def generate_keeper_script(story_data: dict) -> dict:
    """Generate a Keeper-style script from a story."""

    story_text = story_data.get("original_text", "")
    source_type = story_data.get("source_type", "reality")

    user_prompt = f"""Transform this story into a Keeper narration.

SOURCE TYPE: {source_type}
{"(Honor core facts, dramatize emotion)" if source_type == "reality" else "(Full creative license)"}

STORY:
{story_text}

Remember:
- Execute the Chain of Thought process BEFORE writing
- Frame the source ONCE, then drop it
- Escalating DISCOVERIES in The Dig, not escalating searches
- Reversal must land at 70-75% of script
- "Honey" 3-4 times MAXIMUM
- Vary your senses (not all smell)
- Target 1,400-1,800 words

Return ONLY valid JSON."""

    print("Generating script with Keeper persona (v3 prompt)...")

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            {"role": "user", "parts": [{"text": KEEPER_SYSTEM_PROMPT}]},
            {"role": "model", "parts": [{"text": "I understand. I am The Keeper. I will transform stories into Southern Gothic narrations following all the rules in the v3 prompt. I'll execute the Chain of Thought process, ensure the reversal lands at 70-75%, limit 'Honey' usage, vary sensory details, and output only valid JSON."}]},
            {"role": "user", "parts": [{"text": user_prompt}]}
        ],
        config=types.GenerateContentConfig(
            temperature=0.8,
            max_output_tokens=4096,
        )
    )

    # Extract JSON from response
    response_text = response.text

    # Clean up response if needed
    if "```json" in response_text:
        response_text = response_text.split("```json")[1].split("```")[0]
    elif "```" in response_text:
        response_text = response_text.split("```")[1].split("```")[0]

    try:
        script_data = json.loads(response_text.strip())
        print(f"Script generated: {script_data.get('title', 'Untitled')}")
        print(f"Word count: {script_data.get('word_count', 'Unknown')}")
        print(f"Reversal timestamp: {script_data.get('reversal_timestamp', 'Unknown')}")
        return script_data
    except json.JSONDecodeError as e:
        print(f"JSON parse error: {e}")
        print(f"Raw response: {response_text[:500]}...")
        return {"error": str(e), "raw": response_text}


if __name__ == "__main__":
    # Load sample story
    story_path = Path("test_episode/sample_story.json")
    with open(story_path) as f:
        story_data = json.load(f)

    print(f"\n{'='*60}")
    print("THE KEEPER - Script Generation (v3 Prompt)")
    print(f"{'='*60}")
    print(f"Story: {story_data['title']}")
    print(f"Source: {story_data['source_type']}")
    print(f"{'='*60}\n")

    # Generate script
    script = generate_keeper_script(story_data)

    # Save script
    output_path = Path("test_episode/episode_script_v3.json")
    with open(output_path, "w") as f:
        json.dump(script, f, indent=2)

    print(f"\nScript saved to: {output_path}")

    # Print preview
    if "script_text" in script:
        print(f"\n{'='*60}")
        print("SCRIPT PREVIEW (first 800 chars):")
        print(f"{'='*60}")
        print(script["script_text"][:800] + "...")

        # Count "honey" usage
        honey_count = script["script_text"].lower().count("honey")
        print(f"\n'Honey' count: {honey_count}")

        # Check reversal position
        word_count = script.get("word_count", 0)
        print(f"Word count: {word_count}")
