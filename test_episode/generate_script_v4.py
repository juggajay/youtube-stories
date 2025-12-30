"""
Generate a Keeper script from a sample story using Google Gemini
Uses Master Prompt v4 - with foreshadowing, misdirection, and reveal improvements
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# Load the v4 master prompt
PROMPT_PATH = Path(__file__).parent.parent / "docs/prompts/keeper_master_prompt_v4.md"
with open(PROMPT_PATH) as f:
    KEEPER_SYSTEM_PROMPT = f.read()


def generate_keeper_script(story_data: dict) -> dict:
    """Generate a Keeper-style script from a story."""

    story_text = story_data.get("original_text", "")
    source_type = story_data.get("source_type", "reality")

    user_prompt = f"""Transform this story into a Keeper narration.

SOURCE TYPE: {source_type}
{"(Honor core facts, but ADD LAYERS - if the source is too obvious, invent a darker truth)" if source_type == "reality" else "(Full creative license - make it DISTURBING)"}

STORY:
{story_text}

CRITICAL REQUIREMENTS:
1. Execute the Chain of Thought process BEFORE writing
2. Design your MISDIRECTION - what false assumption will listeners have?
3. Design your FORESHADOWING - what detail planted early pays off later?
4. The reveal must REFRAME, not just EXPLAIN
5. Pass the "Oh No" test - the reveal should make listeners gasp
6. Include 2-3 DIALOGUE beats (characters speaking)
7. End with a CONCRETE IMAGE + Keeper reflection that hints at her own secrets
8. NO abstract endings about "weight" or "burden"

Return ONLY valid JSON."""

    print("Generating script with Keeper persona (v4 prompt)...")
    print("Features: Foreshadowing, Misdirection, Reframing Reveals, Dialogue, Strong Endings")

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            {"role": "user", "parts": [{"text": KEEPER_SYSTEM_PROMPT}]},
            {"role": "model", "parts": [{"text": "I understand. I am The Keeper. I will transform this story using the v4 prompt requirements:\n\n1. I'll design MISDIRECTION - leading listeners to a false assumption\n2. I'll plant FORESHADOWING that pays off in the reveal\n3. My reveal will REFRAME everything, not just explain it\n4. I'll include 2-3 dialogue beats where characters speak\n5. I'll end with a concrete image and hint at my own secrets\n6. I'll pass the 'Oh No' test - the reveal will make listeners gasp\n\nI'll execute the Chain of Thought process and output only valid JSON."}]},
            {"role": "user", "parts": [{"text": user_prompt}]}
        ],
        config=types.GenerateContentConfig(
            temperature=0.85,  # Slightly higher for more creativity
            max_output_tokens=5000,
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
        print(f"\nScript generated: {script_data.get('title', 'Untitled')}")
        print(f"Word count: {script_data.get('word_count', 'Unknown')}")
        print(f"Reversal timestamp: {script_data.get('reversal_timestamp', 'Unknown')}")

        # Print the creative elements
        if 'foreshadowing' in script_data:
            print(f"\nForeshadowing:")
            print(f"  Planted: {script_data['foreshadowing'].get('planted_detail', 'N/A')}")
            print(f"  Payoff: {script_data['foreshadowing'].get('payoff', 'N/A')}")

        if 'misdirection' in script_data:
            print(f"\nMisdirection:")
            print(f"  False assumption: {script_data['misdirection'].get('false_assumption', 'N/A')}")
            print(f"  Actual truth: {script_data['misdirection'].get('actual_truth', 'N/A')}")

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
    print("THE KEEPER - Script Generation (v4 Prompt)")
    print(f"{'='*60}")
    print(f"Story: {story_data['title']}")
    print(f"Source: {story_data['source_type']}")
    print(f"{'='*60}\n")

    # Generate script
    script = generate_keeper_script(story_data)

    # Save script
    output_path = Path("test_episode/episode_script_v4.json")
    with open(output_path, "w") as f:
        json.dump(script, f, indent=2)

    print(f"\n{'='*60}")
    print(f"Script saved to: {output_path}")
    print(f"{'='*60}")

    # Print preview
    if "script_text" in script:
        print(f"\nSCRIPT PREVIEW:")
        print(f"{'='*60}")

        # Print first 600 chars (the hook and before)
        print("\n[OPENING]")
        print(script["script_text"][:600])

        # Print last 600 chars (the weight/ending)
        print("\n\n[ENDING]")
        print("..." + script["script_text"][-600:])

        # Count elements
        honey_count = script["script_text"].lower().count("honey")
        dialogue_count = script["script_text"].count('"') // 2  # Rough estimate

        print(f"\n{'='*60}")
        print(f"'Honey' count: {honey_count}")
        print(f"Approximate dialogue beats: {dialogue_count}")
        print(f"Word count: {script.get('word_count', 0)}")
