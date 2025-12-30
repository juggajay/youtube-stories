"""
The Keeper Thumbnail Generator v3 - Reference Style Match

Style goals (from reference):
1. Keeper is LARGE - close-up portrait, no full chair
2. Left side is DARK/BLACK - pure contrast for text
3. Text is BOLD and CHUNKY - stacked vertically
4. Keeper BLENDS into dark background - soft edges, no hard cutout
5. Overall DARK and MOODY - dramatic lighting
6. Small lamp glow in corner (optional)
7. GRAINY HOUSE background behind Keeper (faded, sepia)
"""

import os
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import numpy as np
from dotenv import load_dotenv

load_dotenv()

from google import genai
from google.genai import types

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

# === STYLE CONFIGURATION ===

# Colors
TEXT_COLOR = (255, 204, 0)      # Bold yellow like reference
SHADOW_COLOR = (0, 0, 0)        # Pure black shadow
BG_DARK = (15, 12, 10)          # Near-black warm
BG_LIGHT = (60, 50, 40)         # Dark sepia for right side


def generate_house_background(output_path: Path) -> Path:
    """Generate a Southern Gothic house image for background."""

    prompt = (
        "Old Southern Gothic plantation house exterior at twilight, "
        "warm sepia tones, amber lighting, grainy vintage photograph style, "
        "atmospheric fog, silhouette against dark sky, "
        "no people, empty space on left side, moody and haunting"
    )

    print("Generating house background...")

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
                print(f"  House background saved: {output_path}")
                return output_path

        print("  ERROR: No image in response")
        return None

    except Exception as e:
        print(f"  ERROR: {type(e).__name__}: {e}")
        return None


def add_film_grain(img: Image.Image, intensity: float = 0.15) -> Image.Image:
    """Add film grain texture to image."""
    img_array = np.array(img).astype(np.float32)

    # Generate noise
    noise = np.random.normal(0, intensity * 255, img_array.shape)

    # Add noise
    noisy = img_array + noise
    noisy = np.clip(noisy, 0, 255).astype(np.uint8)

    return Image.fromarray(noisy)


def process_house_background(house_img: Image.Image, target_size: tuple) -> Image.Image:
    """Process house image: resize, blur slightly, darken."""

    target_width, target_height = target_size

    # Resize to cover
    img_ratio = house_img.width / house_img.height
    target_ratio = target_width / target_height

    if img_ratio > target_ratio:
        new_height = target_height
        new_width = int(new_height * img_ratio)
    else:
        new_width = target_width
        new_height = int(new_width / img_ratio)

    house_img = house_img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # Center crop
    left = (new_width - target_width) // 2
    top = (new_height - target_height) // 2
    house_img = house_img.crop((left, top, left + target_width, top + target_height))

    # Slight blur (out of focus effect)
    house_img = house_img.filter(ImageFilter.GaussianBlur(radius=2))

    # Light darken only - keep house visible
    enhancer = ImageEnhance.Brightness(house_img)
    house_img = enhancer.enhance(0.75)

    return house_img


def create_gradient_background(width: int, height: int) -> Image.Image:
    """Create dark-to-warm gradient (black left, sepia right)."""
    bg = Image.new('RGB', (width, height), BG_DARK)
    draw = ImageDraw.Draw(bg)

    # Horizontal gradient - dark left to slightly lighter right
    for x in range(width):
        # Start transitioning at 40% from left
        if x > width * 0.4:
            progress = (x - width * 0.4) / (width * 0.6)
            r = int(BG_DARK[0] + (BG_LIGHT[0] - BG_DARK[0]) * progress)
            g = int(BG_DARK[1] + (BG_LIGHT[1] - BG_DARK[1]) * progress)
            b = int(BG_DARK[2] + (BG_LIGHT[2] - BG_DARK[2]) * progress)
            draw.line([(x, 0), (x, height)], fill=(r, g, b))

    return bg


def crop_to_portrait(keeper_img: Image.Image) -> Image.Image:
    """Crop Keeper image to upper body/face portrait style."""
    width, height = keeper_img.size

    # Find the bounding box of non-transparent pixels
    if keeper_img.mode == 'RGBA':
        bbox = keeper_img.getbbox()
        if bbox:
            # Crop to content first
            keeper_img = keeper_img.crop(bbox)
            width, height = keeper_img.size

    # Now crop to upper 60% (face and upper body, less chair)
    crop_height = int(height * 0.65)
    keeper_img = keeper_img.crop((0, 0, width, crop_height))

    return keeper_img


def add_soft_edges(img: Image.Image, fade_pixels: int = 80) -> Image.Image:
    """Add soft fade to edges so Keeper blends into dark background."""
    if img.mode != 'RGBA':
        img = img.convert('RGBA')

    width, height = img.size

    # Get alpha channel
    r, g, b, a = img.split()

    # Create edge fade mask
    for x in range(width):
        for y in range(height):
            pixel_alpha = a.getpixel((x, y))
            if pixel_alpha > 0:
                # Fade left edge
                if x < fade_pixels:
                    factor = x / fade_pixels
                    new_alpha = int(pixel_alpha * factor)
                    a.putpixel((x, y), new_alpha)
                # Fade bottom edge
                if y > height - fade_pixels:
                    factor = (height - y) / fade_pixels
                    new_alpha = int(a.getpixel((x, y)) * factor)
                    a.putpixel((x, y), new_alpha)

    return Image.merge('RGBA', (r, g, b, a))


def add_lamp_glow(img: Image.Image, position: tuple) -> Image.Image:
    """Add subtle orange lamp glow in corner."""
    overlay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Draw radial glow
    x, y = position
    for radius in range(100, 0, -2):
        alpha = int(40 * (1 - radius / 100))
        # Warm orange glow
        draw.ellipse(
            [x - radius, y - radius, x + radius, y + radius],
            fill=(255, 150, 50, alpha)
        )

    return Image.alpha_composite(img.convert('RGBA'), overlay)


def create_thumbnail(
    keeper_cutout_path: str,
    title: str,
    output_path: str,
    house_image_path: str = None,
) -> str:
    """
    Create thumbnail matching the reference style.
    """
    target_width, target_height = 1280, 720

    # === 1. CREATE BASE WITH HOUSE BACKGROUND ===

    # Generate or load house background
    if house_image_path and Path(house_image_path).exists():
        house_img = Image.open(house_image_path).convert('RGB')
    else:
        # Generate new house background
        house_path = Path(output_path).parent / "house_background.png"
        generate_house_background(house_path)
        house_img = Image.open(house_path).convert('RGB')

    # Process house (blur, darken, grain, sepia)
    house_processed = process_house_background(house_img, (target_width, target_height))

    # Start with dark gradient base
    thumbnail = create_gradient_background(target_width, target_height)

    # Blend house into right side (fade from left)
    house_rgba = house_processed.convert('RGBA')
    for x in range(target_width):
        # House fades in from center to right
        if x > target_width * 0.25:
            alpha = int(255 * (x - target_width * 0.25) / (target_width * 0.75))
            for y in range(target_height):
                r, g, b, _ = house_rgba.getpixel((x, y))
                house_rgba.putpixel((x, y), (r, g, b, alpha))
        else:
            for y in range(target_height):
                r, g, b, _ = house_rgba.getpixel((x, y))
                house_rgba.putpixel((x, y), (r, g, b, 0))

    thumbnail = thumbnail.convert('RGBA')
    thumbnail = Image.alpha_composite(thumbnail, house_rgba)

    # === 2. LOAD AND PROCESS KEEPER ===
    keeper = Image.open(keeper_cutout_path).convert('RGBA')

    # Crop to portrait (upper body only)
    keeper = crop_to_portrait(keeper)

    # Scale Keeper to be LARGE (85% of thumbnail height)
    keeper_target_height = int(target_height * 0.95)
    keeper_ratio = keeper.width / keeper.height
    keeper_new_width = int(keeper_target_height * keeper_ratio)
    keeper_new_height = keeper_target_height

    keeper = keeper.resize((keeper_new_width, keeper_new_height), Image.Resampling.LANCZOS)

    # Add soft edges for blending
    keeper = add_soft_edges(keeper, fade_pixels=60)

    # Position: Right side, lamp touching edge
    keeper_x = target_width - keeper_new_width + 200  # Push further right so lamp hits edge
    keeper_y = (target_height - keeper_new_height) // 2 + 30

    # Composite Keeper onto background
    thumbnail.paste(keeper, (keeper_x, keeper_y), keeper)

    # === 3. ADD SUBTLE LAMP GLOW (bottom right corner) ===
    thumbnail = add_lamp_glow(thumbnail, (target_width - 80, target_height - 60))

    # === 4. DARKEN LEFT SIDE MORE (ensure text contrast) ===
    darken_overlay = Image.new('RGBA', (target_width, target_height), (0, 0, 0, 0))
    darken_draw = ImageDraw.Draw(darken_overlay)
    for x in range(int(target_width * 0.5)):
        alpha = int(80 * (1 - x / (target_width * 0.5)))
        darken_draw.line([(x, 0), (x, target_height)], fill=(0, 0, 0, alpha))
    thumbnail = Image.alpha_composite(thumbnail, darken_overlay)

    thumbnail = thumbnail.convert('RGB')

    # === 5. ADD BOLD TEXT ===
    draw = ImageDraw.Draw(thumbnail)

    # Try to load bold font
    try:
        # Look for Impact or similar bold font
        font_paths = [
            "C:/Windows/Fonts/impact.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/Arial Bold.ttf",
        ]
        font_title = None
        for fp in font_paths:
            if Path(fp).exists():
                font_title = ImageFont.truetype(fp, 110)
                break
        if not font_title:
            font_title = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 100)
    except:
        font_title = ImageFont.load_default()

    # Split title into words, one per line (stacked vertically)
    words = title.upper().split()

    # Calculate total height for vertical centering
    line_height = 120
    total_height = len(words) * line_height
    y_start = (target_height - total_height) // 2

    x_pos = 40  # Left margin

    for i, word in enumerate(words):
        y_pos = y_start + (i * line_height)

        # Draw shadow (offset)
        draw.text((x_pos + 4, y_pos + 4), word, font=font_title, fill=SHADOW_COLOR)
        # Draw text
        draw.text((x_pos, y_pos), word, font=font_title, fill=TEXT_COLOR)

    # === 6. SAVE ===
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    thumbnail.save(output_path, "PNG")

    print(f"Thumbnail saved: {output_path}")
    return output_path


def generate_test_thumbnails():
    """Generate 3 test thumbnails in reference style."""

    print("\n" + "=" * 60)
    print("KEEPER THUMBNAIL v3 - REFERENCE STYLE")
    print("=" * 60)

    test_cases = [
        {
            "title": "He Never Existed",
            "keeper": "assets/keeper_cutouts/mysterious.png",
            "output": "test_episode/output/thumb_v3_test_1.png",
        },
        {
            "title": "What She Buried",
            "keeper": "assets/keeper_cutouts/haunted.png",
            "output": "test_episode/output/thumb_v3_test_2.png",
        },
        {
            "title": "The Last Secret",
            "keeper": "assets/keeper_cutouts/sorrow.png",
            "output": "test_episode/output/thumb_v3_test_3.png",
        },
    ]

    for i, test in enumerate(test_cases, 1):
        print(f"\n--- Test {i}/3: {test['title']} ---")
        create_thumbnail(
            keeper_cutout_path=test["keeper"],
            title=test["title"],
            output_path=test["output"],
        )

    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    generate_test_thumbnails()
