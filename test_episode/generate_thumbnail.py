"""
Generate YouTube thumbnail for episode
Uses Keeper image + title overlay
"""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance


def create_thumbnail(keeper_image_path: str, title: str, output_path: str):
    """Create a YouTube thumbnail with Keeper image and title."""

    # Load and resize Keeper image to 1280x720 (YouTube thumbnail size)
    img = Image.open(keeper_image_path)

    # Resize to cover 1280x720
    target_width, target_height = 1280, 720
    img_ratio = img.width / img.height
    target_ratio = target_width / target_height

    if img_ratio > target_ratio:
        # Image is wider - fit height
        new_height = target_height
        new_width = int(new_height * img_ratio)
    else:
        # Image is taller - fit width
        new_width = target_width
        new_height = int(new_width / img_ratio)

    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # Center crop to 1280x720
    left = (new_width - target_width) // 2
    top = (new_height - target_height) // 2
    img = img.crop((left, top, left + target_width, top + target_height))

    # Darken the image slightly for text contrast
    enhancer = ImageEnhance.Brightness(img)
    img = enhancer.enhance(0.7)

    # Add vignette effect
    draw = ImageDraw.Draw(img, 'RGBA')

    # Create gradient overlay on bottom third for title
    for y in range(target_height // 2, target_height):
        alpha = int(180 * (y - target_height // 2) / (target_height // 2))
        draw.rectangle([(0, y), (target_width, y + 1)], fill=(0, 0, 0, alpha))

    # Convert back to RGB for text
    img = img.convert('RGB')
    draw = ImageDraw.Draw(img)

    # Try to load a nice font, fall back to default
    try:
        # Try common Windows fonts
        font_large = ImageFont.truetype("arial.ttf", 72)
        font_small = ImageFont.truetype("arial.ttf", 36)
    except:
        try:
            font_large = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 72)
            font_small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 36)
        except:
            font_large = ImageFont.load_default()
            font_small = ImageFont.load_default()

    # Add title text with shadow
    title_lines = []
    words = title.split()
    current_line = ""
    for word in words:
        test_line = f"{current_line} {word}".strip()
        if len(test_line) > 25:
            if current_line:
                title_lines.append(current_line)
            current_line = word
        else:
            current_line = test_line
    if current_line:
        title_lines.append(current_line)

    # Position title at bottom
    y_position = target_height - 100 - (len(title_lines) * 80)

    for line in title_lines:
        # Get text size for centering
        bbox = draw.textbbox((0, 0), line, font=font_large)
        text_width = bbox[2] - bbox[0]
        x_position = (target_width - text_width) // 2

        # Draw shadow
        draw.text((x_position + 3, y_position + 3), line, font=font_large, fill=(0, 0, 0))
        # Draw text
        draw.text((x_position, y_position), line, font=font_large, fill=(255, 255, 255))

        y_position += 80

    # Add "The Keeper" branding at top
    draw.text((23, 23), "THE KEEPER", font=font_small, fill=(0, 0, 0))
    draw.text((20, 20), "THE KEEPER", font=font_small, fill=(200, 180, 140))

    # Save thumbnail
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, "JPEG", quality=95)

    print(f"Thumbnail saved: {output_path}")
    return output_path


if __name__ == "__main__":
    print("\n" + "="*50)
    print("THUMBNAIL GENERATOR")
    print("="*50 + "\n")

    # Load episode manifest for title
    with open("test_episode/episode_manifest.json") as f:
        manifest = json.load(f)

    title = manifest.get("title", "Untitled")

    # Use mysterious Keeper expression for thumbnail
    keeper_image = "assets/keeper/mysterious.jpg"
    output_path = "test_episode/output/thumbnail.jpg"

    create_thumbnail(keeper_image, title, output_path)

    print("\n" + "="*50)
    print("Thumbnail generation complete!")
    print("="*50)
