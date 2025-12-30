"""
Composite Thumbnail Generator for The Keeper v2

High-CTR thumbnails with:
- Layer 0: AI-generated dark background (blurred)
- Layer 1: Keeper cutout (background removed) on right
- Layer 2: Heavy vignette blending everything
- Layer 3: HUGE yellow hook text on left
"""

import os
import io
import json
from pathlib import Path
from typing import Optional
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from dotenv import load_dotenv

load_dotenv()

# Try to import rembg for background removal
try:
    from rembg import remove as remove_bg, new_session
    # Use human segmentation model for better portrait results
    REMBG_SESSION = new_session("u2net_human_seg")
    HAS_REMBG = True
except ImportError:
    REMBG_SESSION = None
    HAS_REMBG = False
    print("Warning: rembg not installed. Keeper cutout will have hard edges.")

# Try to import Gemini for background generation
try:
    from google import genai
    from google.genai import types
    GEMINI_CLIENT = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    HAS_GEMINI = True
except ImportError:
    GEMINI_CLIENT = None
    HAS_GEMINI = False
    print("Warning: Gemini not available for background generation.")

# Background location prompts for "The Estate" universe
BACKGROUND_PROMPTS = {
    "house": "Southern Gothic mansion exterior at twilight, low angle shot, wraparound porch, columns, overgrown garden",
    "porch": "View from a Southern porch at night, looking out through railing into dark trees, rocking chair shadow, humid air",
    "swamp": "Dark Louisiana swamp, twisted cypress trees, spanish moss hanging, fog over black water, eerie reflection",
    "hallway": "Long dark hallway in abandoned Southern home, peeling floral wallpaper, single dim light at the end, dust motes",
    "barn": "Old wooden barn at night, weathered boards, partially collapsed roof, single lantern glow through gaps",
    "church": "Abandoned wooden country church, overgrown grass, broken steeple, moonlight through clouds",
    "cemetery": "Old Southern cemetery at night, iron fence, moss-covered tombstones, gnarled oak tree",
    "kitchen": "Old farmhouse kitchen, cast iron stove, dusty mason jars, single window with moonlight",
}

# Style unifier - appended to ALL background prompts for visual consistency
# FIX 2: Force WARM tones to match lamp (no blue moonlight)
STYLE_UNIFIER = ", heavy film grain, low contrast, sepia tones, warm darkness, brownish-green shadows, firelight atmosphere, slightly out of focus, Southern Gothic atmosphere, no people, no text, cinematic. Negative: blue, moonlight, cyan, cool tones"

# Setting keywords to auto-detect from story content
SETTING_KEYWORDS = {
    "house": ["family", "inheritance", "will", "mother", "father", "parents", "home", "estate"],
    "porch": ["confession", "gossip", "neighbor", "told me", "secret"],
    "swamp": ["buried", "body", "crime", "disappeared", "missing", "found"],
    "hallway": ["intruder", "break-in", "domestic", "heard footsteps", "door"],
    "barn": ["affair", "discovered", "hidden", "found letters", "shed"],
    "church": ["preacher", "congregation", "sunday", "sin", "baptism", "wedding"],
    "cemetery": ["grave", "funeral", "buried", "died", "death", "tombstone"],
    "kitchen": ["poison", "dinner", "meal", "cooked", "recipe"],
}

# Typography config
TEXT_COLOR = "#FFD700"  # Gold/Yellow
STROKE_COLOR = "#000000"  # Pure Black
SHADOW_COLOR = "#000000"  # Pure Black
SHADOW_OFFSET = 10  # Hard drop shadow offset in pixels

# Keeper asset mapping by mood/emotion
KEEPER_ASSET_MAP = {
    "shock": "shock.jpg",
    "secrets": "mysterious.jpg",
    "secret": "mysterious.jpg",
    "mysterious": "mysterious.jpg",
    "warning": "warning.jpg",
    "sad": "sorrow.jpg",
    "sorrow": "sorrow.jpg",
    "grief": "sorrow.jpg",
    "haunted": "haunted.jpg",
    "horror": "haunted.jpg",
    "disgust": "disgust.jpg",
    "betrayal": "disgust.jpg",
    "reflective": "reflective.jpg",
    "default": "default.jpg",
    "neutral": "default.jpg",
}


class ThumbnailGenerator:
    """Generate high-CTR composite thumbnails for The Keeper."""

    def __init__(self, assets_dir: Optional[Path] = None):
        if assets_dir is None:
            assets_dir = Path(__file__).parent.parent.parent / "assets"
        self.assets_dir = assets_dir
        self.keeper_dir = assets_dir / "keeper"
        self.fonts_dir = assets_dir / "fonts"
        self.cache_dir = assets_dir / "keeper_cutouts"
        self.cache_dir.mkdir(exist_ok=True)

        # Target size
        self.width = 1280
        self.height = 720

    def get_keeper_asset(self, mood: str) -> Path:
        """Get Keeper asset path based on mood."""
        mood_lower = mood.lower().strip()
        asset_name = KEEPER_ASSET_MAP.get(mood_lower, KEEPER_ASSET_MAP["default"])
        return self.keeper_dir / asset_name

    def detect_setting(self, story_text: str) -> str:
        """Auto-detect the best background setting from story content."""
        story_lower = story_text.lower()

        # Count keyword matches for each setting
        scores = {}
        for setting, keywords in SETTING_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in story_lower)
            if score > 0:
                scores[setting] = score

        # Return highest scoring setting, or default to "house"
        if scores:
            return max(scores, key=scores.get)
        return "house"

    def generate_background(self, setting: str = "house") -> Image.Image:
        """Generate a dark, moody background via Gemini.

        Args:
            setting: One of the BACKGROUND_PROMPTS keys (house, swamp, hallway, etc.)
        """
        if not HAS_GEMINI:
            print("Gemini not available, using fallback gradient background")
            return self._create_fallback_background()

        # Build prompt from setting + style unifier
        base_prompt = BACKGROUND_PROMPTS.get(setting, BACKGROUND_PROMPTS["house"])
        prompt = base_prompt + STYLE_UNIFIER

        print(f"Generating thumbnail background: {setting}...")

        try:
            response = GEMINI_CLIENT.models.generate_content(
                model="gemini-2.0-flash-exp-image-generation",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE", "TEXT"],
                )
            )

            # Extract image from response
            for part in response.candidates[0].content.parts:
                if part.inline_data is not None:
                    img_data = part.inline_data.data
                    img = Image.open(io.BytesIO(img_data)).convert("RGB")
                    print("Background generated successfully")
                    return img

            print("No image in response, using fallback")
            return self._create_fallback_background()

        except Exception as e:
            print(f"Background generation failed: {e}")
            return self._create_fallback_background()

    def _create_fallback_background(self) -> Image.Image:
        """Create a dark gradient fallback background."""
        img = Image.new("RGB", (self.width, self.height), (20, 15, 10))
        draw = ImageDraw.Draw(img)

        # Dark gradient from top to bottom
        for y in range(self.height):
            darkness = int(20 + (y / self.height) * 30)
            draw.line([(0, y), (self.width, y)], fill=(darkness, darkness - 5, darkness - 10))

        return img

    def get_keeper_cutout(self, mood: str) -> Image.Image:
        """Get Keeper with background removed (cached)."""
        keeper_path = self.get_keeper_asset(mood)
        cutout_path = self.cache_dir / f"{keeper_path.stem}_cutout.png"

        # Check cache first
        if cutout_path.exists():
            return Image.open(cutout_path).convert("RGBA")

        # Load original
        keeper = Image.open(keeper_path).convert("RGBA")

        # Remove background if rembg available
        if HAS_REMBG:
            print(f"Removing background from {keeper_path.name} (with alpha matting)...")
            # CRITICAL: Enable alpha_matting for clean hair edges
            keeper = remove_bg(
                keeper,
                session=REMBG_SESSION,
                alpha_matting=True,
                alpha_matting_foreground_threshold=240,
                alpha_matting_background_threshold=10,
                alpha_matting_erode_size=10,  # Removes "halo" artifacts
            )
            # Save to cache
            keeper.save(cutout_path, "PNG")
            print(f"Cached cutout: {cutout_path.name}")

        return keeper

    def prepare_keeper_closeup(self, keeper_img: Image.Image, target_height: int) -> Image.Image:
        """
        Crops the Keeper to focus on FACE and upper body (Medium Close-Up).
        Removes dead space (legs) for maximum face visibility.
        KEEPS THE LAMP on the right side.

        This is the #1 CTR factor: Eye Contact.
        """
        width, height = keeper_img.size

        # 1. SMART CROP - Focus on upper body, KEEP LAMP
        # Cut off: bottom 30% (legs), left 25% (empty space), keep ALL of right (lamp)
        left = int(width * 0.25)  # Aggressive left crop to zoom in
        top = int(height * 0.0)   # Keep the head
        right = width             # Keep full right side (lamp!)
        bottom = int(height * 0.70)  # Cut off more legs

        cropped = keeper_img.crop((left, top, right, bottom))

        # 2. SCALE UP - Fill the frame
        scale_factor = target_height / cropped.height
        new_width = int(cropped.width * scale_factor)

        final = cropped.resize((new_width, target_height), Image.Resampling.LANCZOS)

        return final

    def load_font(self, size: int) -> ImageFont.FreeTypeFont:
        """Load Bebas Neue font with fallbacks."""
        font_attempts = [
            self.fonts_dir / "BebasNeue-Regular.ttf",
            self.fonts_dir / "BebasNeue-Bold.ttf",
            "C:/Windows/Fonts/impact.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        for font_path in font_attempts:
            try:
                return ImageFont.truetype(str(font_path), size)
            except (OSError, IOError):
                continue
        return ImageFont.load_default()

    def resize_keep_aspect(self, img: Image.Image, height: int) -> Image.Image:
        """Resize image maintaining aspect ratio to target height."""
        aspect = img.width / img.height
        new_width = int(height * aspect)
        return img.resize((new_width, height), Image.Resampling.LANCZOS)

    def darken_image(self, img: Image.Image, factor: float = 0.5) -> Image.Image:
        """Darken the entire image."""
        enhancer = ImageEnhance.Brightness(img)
        return enhancer.enhance(factor)

    def apply_warm_filter(self, img: Image.Image) -> Image.Image:
        """
        FIX 2: Apply warm overlay to background to match lamp warmth.
        Eliminates blue/cool tone clash with orange lamplight.
        """
        img_rgba = img.convert("RGBA")
        # Semi-transparent warm brown overlay
        warm_filter = Image.new("RGBA", img_rgba.size, (40, 20, 0, 80))
        result = Image.alpha_composite(img_rgba, warm_filter)
        return result.convert("RGB")

    def feather_edges(self, img: Image.Image, radius: int = 2) -> Image.Image:
        """
        FIX 3: Blur the alpha channel to feather edges.
        Makes the Keeper blend better with background.
        """
        if img.mode != "RGBA":
            return img

        # Split into channels
        r, g, b, a = img.split()

        # Blur the alpha mask
        a_blurred = a.filter(ImageFilter.GaussianBlur(radius=radius))

        # Recombine
        img.putalpha(a_blurred)
        return img

    def create_text_backing_gradient(self, img: Image.Image) -> Image.Image:
        """
        Creates a LEFT-SIDE ONLY gradient for text backing.
        - PURE BLACK on left edge (100% opacity for text)
        - Fades to transparent by x=800
        - Right side (Keeper + lamp) fully visible

        CRITICAL: Gradient MUST be fully transparent by x=800
        so the lamp appears to "light" her face.
        """
        result = img.copy().convert("RGBA")
        width, height = result.size

        # Create gradient mask
        gradient = Image.new('L', (width, height), 0)
        draw = ImageDraw.Draw(gradient)

        # Percentage-based for resolution independence
        gradient_start_fade = width * 0.35  # ~448px on 1280 canvas
        gradient_end_fade = width * 0.50    # 640px (dead center)

        for x in range(width):
            if x < gradient_start_fade:
                # PURE BLACK section behind text
                opacity = 255
            elif x > gradient_end_fade:
                # PURE TRANSPARENT section for Keeper
                opacity = 0
            else:
                # Rapid fade transition in the middle
                progress = (x - gradient_start_fade) / (gradient_end_fade - gradient_start_fade)
                opacity = int(255 * (1 - progress))

            draw.line([(x, 0), (x, height)], fill=opacity)

        # Create black overlay and apply gradient as mask
        black_overlay = Image.new("RGBA", (width, height), (0, 0, 0, 255))
        black_overlay.putalpha(gradient)

        # Composite
        result = Image.alpha_composite(result, black_overlay)
        return result.convert("RGB")

    def calculate_font_size(self, line_index: int, total_lines: int) -> int:
        """
        Dynamic font sizing for hierarchy.
        Line 0 (lead-in) is smaller, lines 1+ (impact) are massive.
        """
        if line_index == 0 and total_lines > 1:
            # Lead-in word - smaller
            return 120
        else:
            # Impact words - massive
            return 180

    def draw_punch_text(
        self,
        draw: ImageDraw.Draw,
        lines: list[str],
        start_x: int,
        start_y: int,
    ):
        """
        Draw text with the 'YouTube Thumbnail Punch' effect:
        - Dynamic hierarchy sizing
        - Hard drop shadow (10px offset)
        - Heavy stroke (6% of font height)
        """
        current_y = start_y

        for i, line in enumerate(lines):
            # 1. Determine Size (hierarchy)
            size = self.calculate_font_size(i, len(lines))
            font = self.load_font(size)

            # 2. Dynamic Stroke (6% of font height for mobile readability)
            stroke_width = max(4, int(size * 0.06))

            # 3. Hard Drop Shadow (the "lift" effect)
            # Draw pure black text offset down/right BEFORE main text
            draw.text(
                (start_x + SHADOW_OFFSET, current_y + SHADOW_OFFSET),
                line,
                font=font,
                fill=SHADOW_COLOR,
            )

            # 4. Main Text with Heavy Stroke
            draw.text(
                (start_x, current_y),
                line,
                font=font,
                fill=TEXT_COLOR,
                stroke_width=stroke_width,
                stroke_fill=STROKE_COLOR,
            )

            # Move to next line (with some padding)
            line_height = size + 10
            current_y += line_height

    def create_thumbnail(
        self,
        mood: str,
        hook_text: str,
        output_path: Path,
        background_path: Optional[Path] = None,
        setting: str = "house",
        generate_bg: bool = True,
        story_text: str = "",
    ) -> Path:
        """
        Create high-CTR composite thumbnail.

        Args:
            mood: Story mood for Keeper expression selection
            hook_text: Short hook (3 words ideal)
            output_path: Where to save
            background_path: Optional existing background image
            setting: Background location (house, swamp, hallway, barn, church, cemetery, kitchen, porch)
            generate_bg: Whether to generate new background via AI
            story_text: Optional story text for auto-detecting setting
        """
        # Auto-detect setting from story if provided and setting is default
        if story_text and setting == "house":
            setting = self.detect_setting(story_text)
            print(f"Auto-detected setting: {setting}")

        # === LAYER 0: Background ===
        if background_path and background_path.exists():
            background = Image.open(background_path).convert("RGB")
        elif generate_bg and HAS_GEMINI:
            background = self.generate_background(setting)
        else:
            background = self._create_fallback_background()

        # Resize to canvas
        background = background.resize((self.width, self.height), Image.Resampling.LANCZOS)

        # Apply light blur - recognizable but soft (not fuzz)
        background = background.filter(ImageFilter.GaussianBlur(radius=8))

        # BOOST background brightness so house silhouette is visible
        background = self.darken_image(background, factor=1.3)

        # FIX 2: Apply warm filter to match lamp warmth
        background = self.apply_warm_filter(background)

        # Convert to RGBA for compositing
        canvas = background.convert("RGBA")

        # === LAYER 1: Keeper CLOSE-UP (Face dominates right side) ===
        keeper = self.get_keeper_cutout(mood)

        # CLOSE-UP: Crop to face/chest, then scale to fill frame
        # This maximizes eye contact - the #1 CTR factor
        keeper = self.prepare_keeper_closeup(keeper, target_height=self.height)

        # FIX 3: Feather edges for better blending
        keeper = self.feather_edges(keeper, radius=2)

        # Position: LAMP AT RIGHT EDGE
        # Push right to eliminate gap between lamp and edge
        x_pos = self.width - keeper.width + 180  # Push lamp flush to edge
        y_pos = self.height - keeper.height  # Flush bottom

        # FIX 1: Paste with alpha mask (3rd arg ensures proper transparency)
        canvas.paste(keeper, (x_pos, y_pos), keeper)

        # === LAYER 2: Left-Side Text Backing Gradient ===
        # Only darkens left side for text - keeps Keeper fully visible
        canvas = self.create_text_backing_gradient(canvas)

        # === LAYER 3: PUNCH TEXT (Left Side) ===
        draw = ImageDraw.Draw(canvas)

        # Split hook into words (each word = one line)
        words = hook_text.upper().split()

        # Calculate vertical positioning
        # Estimate total height based on hierarchy sizing
        total_height = 0
        for i in range(len(words)):
            size = self.calculate_font_size(i, len(words))
            total_height += size + 10  # line height

        # Center vertically with slight upward bias
        y_start = (self.height - total_height) // 2 - 20

        # Draw punch text with hierarchy, shadow, and stroke
        self.draw_punch_text(draw, words, start_x=50, start_y=y_start)

        # Save
        output_path.parent.mkdir(parents=True, exist_ok=True)
        canvas = canvas.convert("RGB")
        canvas.save(output_path, "PNG", quality=95)

        print(f"Thumbnail saved: {output_path}")
        return output_path

    def create_from_script(
        self,
        script: dict,
        scene_image_path: Path,
        output_path: Path,
        custom_hook: Optional[str] = None,
    ) -> Path:
        """
        Create thumbnail from script data.

        Args:
            script: Episode script dict
            scene_image_path: Path to scene image for background
            output_path: Where to save
            custom_hook: Override hook text (use short 2-3 word hook)
        """
        # Use custom hook or derive short hook from title
        if custom_hook:
            hook_text = custom_hook
        else:
            # Try to create a punchy short hook
            title = script.get("title", "A Secret")
            hook_text = title.upper()

        mood = script.get("core_emotion", "mysterious")

        return self.create_thumbnail(
            background_path=scene_image_path,
            mood=mood,
            hook_text=hook_text,
            output_path=output_path,
        )


def test_thumbnail():
    """Test thumbnail generation with new specs."""
    generator = ThumbnailGenerator()

    output_path = Path("episodes/EP-001-the-man-who-never-existed/output/thumbnail_v4.png")

    # Short, punchy 3-word hook
    hook = "HE NEVER EXISTED"

    # Option 1: Use existing scene image as background (faster for testing)
    scene_image = Path("episodes/EP-001-the-man-who-never-existed/images/scene_01.png")

    result = generator.create_thumbnail(
        mood="secrets",  # Use mysterious Keeper
        hook_text=hook,
        output_path=output_path,
        background_path=scene_image,  # Use existing image
        generate_bg=False,  # Don't call API
    )
    print(f"Generated: {result}")


def test_thumbnail_with_generated_bg():
    """Test with AI-generated background."""
    generator = ThumbnailGenerator()

    output_path = Path("episodes/EP-001-the-man-who-never-existed/output/thumbnail_v5.png")

    result = generator.create_thumbnail(
        mood="secrets",
        hook_text="HE NEVER EXISTED",
        output_path=output_path,
        generate_bg=True,  # Generate fresh background via AI
        scene_hint="abandoned Southern mansion",
    )
    print(f"Generated: {result}")


if __name__ == "__main__":
    test_thumbnail()
