"""Generate episode manifest from script"""
import json
from pathlib import Path
from typing import Optional

from ..utils.helpers import timestamp_to_seconds, seconds_to_timestamp


class ManifestGenerator:
    """Generate episode_manifest.json from episode_script.json."""

    # Map story phases to Keeper expressions
    PHASE_EXPRESSIONS = {
        "hook": "knowing",
        "before": "neutral",
        "crack": "concerned",
        "dig": "thoughtful",
        "reversal": "somber",
        "weight": "haunted",
    }

    # Default timing
    DEFAULT_IMAGE_DURATION = 8.0  # seconds per image if not calculated
    TRANSITION_DURATION = 1.0     # Ken Burns transition

    def __init__(self, keeper_expressions_dir: Optional[Path] = None):
        if keeper_expressions_dir is None:
            keeper_expressions_dir = Path("assets/keeper_expressions")
        self.expressions_dir = keeper_expressions_dir

    def get_expression_path(self, expression: str) -> str:
        """Get the path to a Keeper expression image."""
        # Look for the expression file
        for ext in [".png", ".jpg", ".webp"]:
            path = self.expressions_dir / f"keeper_{expression}{ext}"
            if path.exists():
                return str(path)

        # Fallback to neutral
        for ext in [".png", ".jpg", ".webp"]:
            path = self.expressions_dir / f"keeper_neutral{ext}"
            if path.exists():
                return str(path)

        return str(self.expressions_dir / "keeper_neutral.png")

    def calculate_image_durations(
        self,
        image_prompts: list[dict],
        total_duration: float,
    ) -> list[float]:
        """Calculate how long each image should display."""
        if not image_prompts:
            return []

        # Convert timestamps to seconds
        timestamps = []
        for prompt in image_prompts:
            ts = prompt.get("timestamp", "0:00")
            timestamps.append(timestamp_to_seconds(ts))

        # Calculate durations between timestamps
        durations = []
        for i, ts in enumerate(timestamps):
            if i < len(timestamps) - 1:
                # Duration until next image
                duration = timestamps[i + 1] - ts
            else:
                # Last image goes until end
                duration = total_duration - ts

            durations.append(max(duration, 3.0))  # Minimum 3 seconds

        return durations

    def generate_manifest(
        self,
        script_path: Path,
        output_path: Optional[Path] = None,
        images_dir: Optional[Path] = None,
        audio_path: Optional[Path] = None,
    ) -> dict:
        """Generate manifest from script."""
        with open(script_path) as f:
            script = json.load(f)

        # Parse estimated duration
        duration_str = script.get("estimated_duration", "10:00")
        total_duration = timestamp_to_seconds(duration_str)

        # Get image prompts
        image_prompts = script.get("image_prompts", [])
        durations = self.calculate_image_durations(image_prompts, total_duration)

        # Build image entries
        images = []
        for i, (prompt, duration) in enumerate(zip(image_prompts, durations)):
            phase = prompt.get("phase", "neutral")
            expression = self.PHASE_EXPRESSIONS.get(phase, "neutral")

            # Determine image path
            if images_dir:
                # Look for generated scene image
                scene_path = images_dir / f"scene_{i+1:02d}.png"
                if scene_path.exists():
                    image_path = str(scene_path)
                else:
                    image_path = f"images/scene_{i+1:02d}.png"
            else:
                image_path = f"images/scene_{i+1:02d}.png"

            image_entry = {
                "path": image_path,
                "duration": duration,
                "transition": "ken_burns",
                "phase": phase,
                "keeper_expression": self.get_expression_path(expression),
                "description": prompt.get("description", ""),
            }
            images.append(image_entry)

        # Build manifest
        manifest = {
            "title": script.get("title", "Untitled"),
            "duration": total_duration,
            "audio": {
                "narration": str(audio_path) if audio_path else "audio/narration.mp3",
                "background_music": "assets/audio/ambient_southern.mp3",
                "music_volume": 0.15,
            },
            "images": images,
            "keeper": {
                "position": "bottom_left",
                "size": 0.25,  # 25% of frame height
                "expressions_dir": str(self.expressions_dir),
            },
            "output": {
                "resolution": "1920x1080",
                "fps": 30,
                "format": "mp4",
                "codec": "libx264",
            },
            "metadata": {
                "hook_line": script.get("hook_line", ""),
                "visual_mood": script.get("visual_mood", ""),
                "core_emotion": script.get("core_emotion", ""),
            },
        }

        # Save if output path provided
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w") as f:
                json.dump(manifest, f, indent=2)

        return manifest


if __name__ == "__main__":
    generator = ManifestGenerator()

    script_path = Path("test_episode/episode_script.json")
    if script_path.exists():
        manifest = generator.generate_manifest(
            script_path,
            output_path=Path("test_episode/episode_manifest_auto.json"),
        )
        print(f"Generated manifest with {len(manifest['images'])} images")
        print(f"Total duration: {manifest['duration']}s")
    else:
        print(f"Script not found: {script_path}")
