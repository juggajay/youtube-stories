"""
Generate scene illustrations for episode using Google Gemini
"""

import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# Scene style prompt for painterly Southern Gothic
SCENE_STYLE = """Southern Gothic illustration, painterly oil painting style, muted sepia tones,
desaturated colors, atmospheric, soft focus edges, humid air texture,
melancholic mood, like a faded memory or daguerreotype come to life,
chiaroscuro lighting, heavy shadows, sense of decay and secrets,
inspired by Andrew Wyeth and Edward Hopper"""

SCENE_TEMPLATES = {
    "exterior_house": "An old Southern house, {description}, peeling paint, overgrown garden, humid evening atmosphere",
    "interior_room": "Inside an old Southern home, {description}, dust motes in dim light, heavy curtains, aged wood",
    "object_focus": "Close up of {description}, aged and weathered, telling a story, dramatic lighting",
    "figure_silhouette": "Silhouette of {description}, backlit by window or fading light, mysterious and melancholic",
    "landscape": "Southern landscape, {description}, Spanish moss, humid atmosphere, twilight",
    "aftermath": "{description}, sense of absence, something missing, melancholic stillness"
}


def generate_scene_image(scene_prompt: dict, output_dir: Path, index: int):
    """Generate a single scene illustration."""

    template = scene_prompt.get("template", "interior_room")
    description = scene_prompt.get("description", "")
    timestamp = scene_prompt.get("timestamp", "0:00")

    # Build full prompt
    base = SCENE_TEMPLATES.get(template, "{description}")
    scene_text = base.format(description=description)
    full_prompt = f"{scene_text}. {SCENE_STYLE}"

    print(f"\n[{timestamp}] Generating: {description[:50]}...")

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp-image-generation",
            contents=full_prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            )
        )

        # Save image from response
        for part in response.candidates[0].content.parts:
            if part.inline_data is not None:
                output_path = output_dir / f"scene_{index:02d}_{timestamp.replace(':', '-')}.png"
                with open(output_path, "wb") as f:
                    f.write(part.inline_data.data)
                print(f"  Saved: {output_path.name}")
                return str(output_path)

        print("  ERROR: No image in response")
        return None

    except Exception as e:
        print(f"  ERROR: {type(e).__name__}: {e}")
        return None


def generate_all_scenes(script_path: Path, output_dir: Path):
    """Generate all scene illustrations from a script."""

    # Load script
    with open(script_path) as f:
        script = json.load(f)

    image_prompts = script.get("image_prompts", [])

    if not image_prompts:
        print("No image prompts in script!")
        return []

    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Generating {len(image_prompts)} scene illustrations...")

    generated = []
    for i, prompt in enumerate(image_prompts):
        result = generate_scene_image(prompt, output_dir, i + 1)
        if result:
            generated.append({
                "path": result,
                "timestamp": prompt.get("timestamp"),
                "description": prompt.get("description"),
                "type": "scene"
            })

    return generated


if __name__ == "__main__":
    print("\n" + "="*50)
    print("SCENE ILLUSTRATION GENERATOR")
    print("="*50)

    script_path = Path("test_episode/episode_script.json")
    output_dir = Path("test_episode/images")

    scenes = generate_all_scenes(script_path, output_dir)

    # Save manifest
    manifest_path = Path("test_episode/image_manifest.json")
    with open(manifest_path, "w") as f:
        json.dump({"scene_images": scenes}, f, indent=2)

    print(f"\n{'='*50}")
    print(f"Generated {len(scenes)} scenes")
    print(f"Manifest saved to: {manifest_path}")
    print("="*50)
