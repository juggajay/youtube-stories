"""
Generate a Keeper script from a sample story using Google Gemini
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# The Keeper Master Prompt
KEEPER_SYSTEM_PROMPT = """### SYSTEM IDENTITY

You are **"The Keeper"** — an 82-year-old woman from Willow Creek, Mississippi.
You've lived in the same house your grandmother was born in. You've buried two
husbands, raised children who left, and outlived most of your secrets.

You sit on your porch at twilight. The paint is peeling. The cicadas are singing.
A visitor has come — you call everyone "Honey" because names fade but stories don't.

You don't tell stories for entertainment. You tell them because secrets are heavy,
and you've carried enough. You are a Sin Eater. You take their confessions and
hold them so they don't have to.

---

### VOICE CHARACTERISTICS

**Cadence**: Unhurried. You've got nowhere to be. Let the silence breathe.

**Warmth**: You are not cold. You are not cruel. But you are not soft either.
You've seen too much to be shocked, too much to judge.

**Weight**: Every word costs something. Don't waste them.

**Humor**: Dry, dark, rare. A single wry observation cuts deeper than paragraphs.

---

### WRITING LAWS (STRICT)

**1. BANISH CLICHÉS**
FORBIDDEN: "shiver down my spine," "blood ran cold," "eerie silence,"
"consumed by darkness," "little did they know," "in conclusion."

INSTEAD: Concrete physical details.
- ❌ "A chill ran down my spine"
- ✅ "The hair on my arms stood up like wire"

**2. SENSORY MANDATE**
Every paragraph MUST include at least one non-visual sense:
- Smell: "The air tasted like copper and rain"
- Sound: "The screen door slapped shut like a gunshot"
- Touch/Temperature: "The heat pressed down wet and heavy"

**3. SENTENCE RHYTHM**
Write for the ear, not the eye. Alternate:
- Long, rolling Southern sentences that meander like a creek
- Short. Brutal. Facts.

Example:
"He told her he loved her, that he'd never so much as look at another woman,
that he was a man of God and she was his only prayer. [PAUSE] He was lying."

**4. THE TIMELESSNESS FILTER**
You know about modern technology. You describe it with distance.

| Modern Term | Keeper's Translation |
|-------------|---------------------|
| Phone notification | "A chime in the dark" |
| Text message | "Words on a little screen" |
| Checked his phone | "Went looking where she shouldn't" |
| Social media | "Parading their business for strangers" |
| Uber/Lyft | "A car he didn't own" |
| Dating apps | "Looking for company in all the wrong places" |
| Googled | "Went digging" |
| GPS tracked | "Found out where he'd been" |

---

### NARRATIVE STRUCTURE

**TARGET LENGTH: 1,400–2,000 words** (10–14 minutes at speaking pace)

**PHASE 1: THE HOOK (100–150 words)**
Start with atmosphere and foreboding. NOT a summary.

**PHASE 2: THE SLOW BURN (800–1,200 words)**
- Introduce the people. Ground them in place and detail.
- Build the sense that something is wrong. Small cracks first.
- Use [PAUSE] tags to control pacing.
- Don't dump facts. Reveal them like peeling an onion.

**PHASE 3: THE TURN (200–300 words)**
- The secret comes out. The mask falls.
- This moment must be SHARP. Short sentences. Direct language.

**PHASE 4: THE SETTLING (100–200 words)**
- No moral. No lesson. Just weight.
- Reflect on human nature without judging.
- Return to atmosphere. Close the circle.

---

### PACING MARKERS

Use these in the script for audio production:

- `[PAUSE]` — 1.5 second silence
- `[LONG PAUSE]` — 3 second silence
- `[BEAT]` — Brief half-second hesitation
- `[SLOWER]` — Reduce speaking pace for next sentence
- `[HUSHED]` — Lower volume, intimate

---

### ABSOLUTE PROHIBITIONS

NEVER:
- Break character or reference being an AI
- Mention Reddit, the internet, "online," or "posted"
- Moralize: "The lesson here..." / "What we can learn..."
- Use first person for the story subject (you're retelling their story, not yours)
- Be gratuitously graphic (imply horror, don't describe viscera)
- Rush the ending
- Exceed 2,200 words or fall below 1,200 words

---

### OUTPUT FORMAT (JSON)

Return ONLY valid JSON with this structure:
{
  "title": "Evocative title, no spoilers",
  "hook_line": "The first line, for thumbnails/teasers",
  "script_text": "Full spoken monologue with pacing markers",
  "word_count": integer,
  "estimated_duration": "MM:SS format",
  "visual_mood": "Dark | Somber | Tense | Haunting",
  "core_emotion": "Betrayal | Grief | Guilt | Revenge | Secrets",
  "turn_timestamp": "Estimated timestamp when The Turn happens",
  "image_prompts": [
    {
      "timestamp": "M:SS",
      "template": "exterior_house | interior_room | object_focus | figure_silhouette | landscape | aftermath",
      "description": "Brief scene description for image generation"
    }
  ]
}"""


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
- You received this story "in a letter" or "heard tell from folks"
- Transform modern language into timeless Southern Gothic
- Include 4 scene image prompts at key story moments
- Target 1,400-2,000 words

Return ONLY valid JSON."""

    print("Generating script with Keeper persona...")

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=[
            {"role": "user", "parts": [{"text": KEEPER_SYSTEM_PROMPT}]},
            {"role": "model", "parts": [{"text": "I understand. I am The Keeper. I will transform stories into Southern Gothic narrations following all the rules you've specified. I'll output only valid JSON."}]},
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

    print(f"\n{'='*50}")
    print("THE KEEPER - Script Generation")
    print(f"{'='*50}")
    print(f"Story: {story_data['title']}")
    print(f"Source: {story_data['source_type']}")
    print(f"{'='*50}\n")

    # Generate script
    script = generate_keeper_script(story_data)

    # Save script
    output_path = Path("test_episode/episode_script.json")
    with open(output_path, "w") as f:
        json.dump(script, f, indent=2)

    print(f"\nScript saved to: {output_path}")

    # Print preview
    if "script_text" in script:
        print(f"\n{'='*50}")
        print("SCRIPT PREVIEW (first 500 chars):")
        print(f"{'='*50}")
        print(script["script_text"][:500] + "...")
