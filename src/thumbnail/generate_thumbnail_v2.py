"""
The Keeper Thumbnail Generator v2 - Strict Protocol Mode

Core Rules:
1. Warmth Mandate: Backgrounds must be warm (sepia, amber, firelight) - never blue/cool
2. Right-Side Void: Keeper occupies right 40%, backgrounds need empty space on right
3. Focus Check: Backgrounds are blurred, Keeper is sharp
4. Text Legibility: Yellow/gold text on dimmed backgrounds
"""

import os
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# === STRICT PROTOCOL CONFIGURATION ===

LOCATIONS = {
    "house": "Exterior of an old Southern Gothic mansion, wide shot",
    "swamp": "Eerie swamp with cypress trees and spanish moss",
    "hallway": "Dark interior hallway with peeling wallpaper",
    "woods": "Deep forest treeline at twilight",
    "porch": "Old wooden porch with rocking chairs at dusk",
    "cemetery": "Old Southern cemetery with iron gates at night",
    "attic": "Dusty attic with old trunks and cobwebs",
    "church": "Abandoned country church exterior",
}

# MANDATORY style enforcers
STYLE_ENFORCERS = (
    ", warm sepia lighting, firelight atmosphere, deep shadows, "
    "grainy vintage photography style, cinematic composition, "
    "empty space on right side, out of focus background, "
    "southern gothic aesthetic, amber tones, no people"
)

# STRICT negative prompt filters
NEGATIVE_PROMPT = (
    "blue, moonlight, cyan, cool colors, daylight, bright, cartoon, "
    "3d render, sharp focus, messy, text, watermark, purple, neon, "
    "modern, clean, happy, cheerful"
)

# Text styling
TITLE_COLOR = (255, 215, 100)  # Gold/yellow for visibility
SHADOW_COLOR = (40, 30, 20)    # Warm dark shadow
BRAND_COLOR = (200, 180, 140)  # Muted gold for "THE KEEPER"


def get_background_prompt(setting_keyword: str) -> str:
    """Returns a strictly formatted prompt to ensure style consistency."""
    scene = LOCATIONS.get(setting_keyword, LOCATIONS["house"])
    return scene + STYLE_ENFORCERS


def generate_background(setting: str, output_path: Path) -> Path:
    """Generate a background image using Gemini with strict warm palette."""

    prompt = get_background_prompt(setting)

    print(f"Generating background: {setting}")
    print(f"Prompt: {prompt[:80]}...")

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp-image-generation",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            )
        )

        for part in response.candidates[0].content.parts:
            if part.inline_data is not None:
                with open(output_path, "wb") as f:
                    f.write(part.inline_data.data)
                print(f"  Background saved: {output_path}")
                return output_path

        print("  ERROR: No image in response")
        return None

    except Exception as e:
        print(f"  ERROR: {type(e).__name__}: {e}")
        return None


def process_background(bg_image: Image.Image) -> Image.Image:
    """
    Applies standard filters to ensure text legibility and focus.
    This is the "Safety Net" - fixes AI output that's too bright/sharp.
    """
    # 1. BLUR (Depth of Field) - Keeper pops out
    bg_blurred = bg_image.filter(ImageFilter.GaussianBlur(radius=8))

    # 2. DIMMING (Contrast Check) - Yellow text pops
    enhancer = ImageEnhance.Brightness(bg_blurred)
    bg_dimmed = enhancer.enhance(0.7)

    # 3. WARM COLOR SHIFT - Extra safety for color consistency
    # Slightly boost reds/yellows, reduce blues
    r, g, b = bg_dimmed.split()
    r = r.point(lambda x: min(255, int(x * 1.1)))  # Boost red
    b = b.point(lambda x: int(x * 0.85))           # Reduce blue
    bg_warm = Image.merge('RGB', (r, g, b))

    return bg_warm


def create_thumbnail(
    keeper_cutout_path: str,
    title: str,
    output_path: str,
    background_setting: str = "house",
    background_image_path: str = None,
) -> str:
    """
    Create a YouTube thumbnail following the strict Keeper protocol.

    Args:
        keeper_cutout_path: Path to transparent PNG of Keeper
        title: Episode title
        output_path: Where to save the thumbnail
        background_setting: Location keyword for AI generation
        background_image_path: Optional pre-generated background
    """

    target_width, target_height = 1280, 720

    # === 1. PREPARE BACKGROUND ===
    if background_image_path and Path(background_image_path).exists():
        bg = Image.open(background_image_path).convert('RGB')
    else:
        # Generate background on the fly
        bg_path = Path(output_path).parent / "temp_background.png"
        generate_background(background_setting, bg_path)
        bg = Image.open(bg_path).convert('RGB')

    # Resize background to cover thumbnail
    bg_ratio = bg.width / bg.height
    target_ratio = target_width / target_height

    if bg_ratio > target_ratio:
        new_height = target_height
        new_width = int(new_height * bg_ratio)
    else:
        new_width = target_width
        new_height = int(new_width / bg_ratio)

    bg = bg.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # Center crop
    left = (new_width - target_width) // 2
    top = (new_height - target_height) // 2
    bg = bg.crop((left, top, left + target_width, top + target_height))

    # Apply safety net processing (blur, dim, warm)
    bg = process_background(bg)

    # === 2. COMPOSITE KEEPER (Right 40%) ===
    keeper = Image.open(keeper_cutout_path).convert('RGBA')

    # Scale Keeper to fit right side (height-based)
    keeper_target_height = int(target_height * 0.95)  # 95% of thumbnail height
    keeper_ratio = keeper.width / keeper.height
    keeper_new_width = int(keeper_target_height * keeper_ratio)
    keeper_new_height = keeper_target_height

    keeper = keeper.resize((keeper_new_width, keeper_new_height), Image.Resampling.LANCZOS)

    # Position: Right side, bottom-aligned
    keeper_x = target_width - keeper_new_width + 50  # Slight overflow to right
    keeper_y = target_height - keeper_new_height

    # Convert bg to RGBA for compositing
    thumbnail = bg.convert('RGBA')
    thumbnail.paste(keeper, (keeper_x, keeper_y), keeper)

    # === 3. ADD GRADIENT FOR TEXT AREA (Left side) ===
    gradient = Image.new('RGBA', (target_width, target_height), (0, 0, 0, 0))
    gradient_draw = ImageDraw.Draw(gradient)

    # Left-side gradient (darker on left for text)
    for x in range(target_width // 2):
        alpha = int(120 * (1 - x / (target_width // 2)))
        gradient_draw.rectangle([(x, 0), (x + 1, target_height)], fill=(0, 0, 0, alpha))

    # Bottom gradient for title
    for y in range(target_height // 2, target_height):
        alpha = int(150 * (y - target_height // 2) / (target_height // 2))
        gradient_draw.rectangle([(0, y), (target_width // 2, y + 1)], fill=(0, 0, 0, alpha))

    thumbnail = Image.alpha_composite(thumbnail, gradient)
    thumbnail = thumbnail.convert('RGB')

    # === 4. ADD TEXT ===
    draw = ImageDraw.Draw(thumbnail)

    # Load fonts
    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 64)
        font_brand = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 32)
    except:
        font_title = ImageFont.load_default()
        font_brand = ImageFont.load_default()

    # Word-wrap title (max ~20 chars per line for left placement)
    title_lines = []
    words = title.upper().split()
    current_line = ""
    for word in words:
        test_line = f"{current_line} {word}".strip()
        if len(test_line) > 20:
            if current_line:
                title_lines.append(current_line)
            current_line = word
        else:
            current_line = test_line
    if current_line:
        title_lines.append(current_line)

    # Position title on LEFT side, vertically centered
    line_height = 75
    total_text_height = len(title_lines) * line_height
    y_start = (target_height - total_text_height) // 2 + 50

    for i, line in enumerate(title_lines):
        x_pos = 50  # Left aligned with padding
        y_pos = y_start + (i * line_height)

        # Draw shadow
        draw.text((x_pos + 3, y_pos + 3), line, font=font_title, fill=SHADOW_COLOR)
        # Draw text
        draw.text((x_pos, y_pos), line, font=font_title, fill=TITLE_COLOR)

    # Add "THE KEEPER" branding at top-left
    draw.text((53, 33), "THE KEEPER", font=font_brand, fill=SHADOW_COLOR)
    draw.text((50, 30), "THE KEEPER", font=font_brand, fill=BRAND_COLOR)

    # === 5. SAVE ===
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    thumbnail.save(output_path, "PNG", quality=95)

    print(f"Thumbnail saved: {output_path}")
    return output_path


def generate_test_thumbnails():
    """Generate 3 test thumbnails to validate the protocol."""

    print("\n" + "=" * 60)
    print("KEEPER THUMBNAIL PROTOCOL - TEST RUN")
    print("=" * 60)

    test_cases = [
        {
            "title": "The Man Who Wasn't There",
            "keeper": "assets/keeper_cutouts/mysterious.png",
            "setting": "house",
            "output": "test_episode/output/thumbnail_test_1.png",
        },
        {
            "title": "What Grandma Buried",
            "keeper": "assets/keeper_cutouts/haunted.png",
            "setting": "cemetery",
            "output": "test_episode/output/thumbnail_test_2.png",
        },
        {
            "title": "The Last Confession",
            "keeper": "assets/keeper_cutouts/sorrow.png",
            "setting": "church",
            "output": "test_episode/output/thumbnail_test_3.png",
        },
    ]

    for i, test in enumerate(test_cases, 1):
        print(f"\n--- Test {i}/3: {test['title']} ---")
        create_thumbnail(
            keeper_cutout_path=test["keeper"],
            title=test["title"],
            output_path=test["output"],
            background_setting=test["setting"],
        )

    print("\n" + "=" * 60)
    print("TEST COMPLETE - Review thumbnails at:")
    for test in test_cases:
        print(f"  {test['output']}")
    print("=" * 60)

    print("\n CHECKLIST:")
    print("  [ ] Is the Lamp Orange? (From Keeper PNG)")
    print("  [ ] Is the Background Warm? (Matches lamp)")
    print("  [ ] Is the Text Readable? (Dark background)")
    print("  [ ] Is the Keeper Sharp? (Clearer than background)")


if __name__ == "__main__":
    generate_test_thumbnails()
