"""Main pipeline orchestrator - runs complete episode generation"""
import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()


class PipelineOrchestrator:
    """Orchestrate the complete episode generation pipeline."""

    def __init__(self, base_path: Optional[Path] = None):
        if base_path is None:
            base_path = Path(__file__).parent.parent
        self.base_path = base_path
        self.episodes_path = base_path / "episodes"
        self.episodes_path.mkdir(exist_ok=True)

    def generate_episode_id(self) -> str:
        """Generate a unique episode ID."""
        # Count existing episodes
        existing = list(self.episodes_path.glob("EP-*"))
        next_num = len(existing) + 1
        return f"EP-{next_num:03d}"

    def create_episode_directory(self, episode_id: str, title: str) -> Path:
        """Create directory structure for an episode."""
        from src.utils.helpers import sanitize_filename

        safe_title = sanitize_filename(title)
        episode_dir = self.episodes_path / f"{episode_id}-{safe_title}"

        # Create subdirectories
        (episode_dir / "images").mkdir(parents=True, exist_ok=True)
        (episode_dir / "audio").mkdir(parents=True, exist_ok=True)
        (episode_dir / "output").mkdir(parents=True, exist_ok=True)

        return episode_dir

    def run_script_generation(self, story: dict, output_path: Path) -> dict:
        """Generate script from story using Gemini."""
        print("\n[1/6] Generating script...")

        # Import the script generator
        script_gen_path = self.base_path / "test_episode" / "generate_script.py"

        # Load the generator module
        import importlib.util
        spec = importlib.util.spec_from_file_location("generate_script", script_gen_path)
        gen_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen_module)

        # Generate script
        script = gen_module.generate_keeper_script(story)

        # Save script
        with open(output_path, "w") as f:
            json.dump(script, f, indent=2)

        print(f"  Script generated: {script.get('title', 'Untitled')}")
        print(f"  Word count: {script.get('word_count', 'Unknown')}")

        return script

    def run_image_generation(self, script: dict, output_dir: Path) -> list[str]:
        """Generate scene images using Gemini Imagen."""
        print("\n[2/6] Generating images...")

        # Import the image generator
        image_gen_path = self.base_path / "test_episode" / "generate_scenes.py"

        if not image_gen_path.exists():
            print("  Image generator not found, skipping...")
            return []

        import importlib.util
        spec = importlib.util.spec_from_file_location("generate_scenes", image_gen_path)
        gen_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen_module)

        # Generate images
        image_prompts = script.get("image_prompts", [])
        generated = []

        for i, prompt in enumerate(image_prompts):
            try:
                result = gen_module.generate_scene_image(
                    prompt,  # Pass full prompt dict
                    output_dir,  # Pass directory Path
                    i + 1,  # Pass 1-based index
                )
                if result:
                    generated.append(str(result))
                    print(f"  Generated: scene_{i+1:02d}.png")
            except Exception as e:
                print(f"  Error generating scene {i+1}: {e}")

        return generated

    def run_audio_generation(self, script_path: Path, output_path: Path) -> Optional[str]:
        """Generate narration audio using ElevenLabs."""
        print("\n[3/6] Generating audio...")

        # Import the audio generator
        audio_gen_path = self.base_path / "test_episode" / "generate_audio.py"

        if not audio_gen_path.exists():
            print("  Audio generator not found, skipping...")
            return None

        import importlib.util
        spec = importlib.util.spec_from_file_location("generate_audio", audio_gen_path)
        gen_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen_module)

        # Generate audio
        result = gen_module.generate_audio(script_path, output_path)

        if result:
            print(f"  Audio generated: {output_path.name}")
        return result

    def run_manifest_generation(
        self,
        script_path: Path,
        output_path: Path,
        images_dir: Path,
        audio_path: Path,
    ) -> dict:
        """Generate episode manifest."""
        print("\n[4/6] Generating manifest...")

        from src.pipeline.manifest_generator import ManifestGenerator

        generator = ManifestGenerator()
        manifest = generator.generate_manifest(
            script_path,
            output_path=output_path,
            images_dir=images_dir,
            audio_path=audio_path,
        )

        print(f"  Manifest generated with {len(manifest['images'])} scenes")
        return manifest

    def run_video_assembly(self, manifest_path: Path, output_path: Path) -> Optional[str]:
        """Assemble final video using FFmpeg."""
        print("\n[5/6] Assembling video...")

        # Import the video assembler
        video_gen_path = self.base_path / "test_episode" / "assemble_video.py"

        if not video_gen_path.exists():
            print("  Video assembler not found, skipping...")
            return None

        import importlib.util
        spec = importlib.util.spec_from_file_location("assemble_video", video_gen_path)
        gen_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen_module)

        # Assemble video
        result = gen_module.assemble_video(manifest_path, output_path)

        if result:
            print(f"  Video assembled: {output_path.name}")
        return result

    def run_thumbnail_generation(self, script: dict, output_path: Path) -> Optional[str]:
        """Generate video thumbnail."""
        print("\n[6/6] Generating thumbnail...")

        # Import the thumbnail generator
        thumb_gen_path = self.base_path / "test_episode" / "generate_thumbnail.py"

        if not thumb_gen_path.exists():
            print("  Thumbnail generator not found, skipping...")
            return None

        import importlib.util
        spec = importlib.util.spec_from_file_location("generate_thumbnail", thumb_gen_path)
        gen_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gen_module)

        # Find a Keeper image to use
        keeper_image = self.base_path / "assets" / "keeper_expressions" / "keeper_neutral.png"
        if not keeper_image.exists():
            # Try alternative locations
            for alt in ["assets/keeper/mysterious.jpg", "assets/keeper_neutral.png"]:
                alt_path = self.base_path / alt
                if alt_path.exists():
                    keeper_image = alt_path
                    break

        if not keeper_image.exists():
            print("  No Keeper image found for thumbnail, skipping...")
            return None

        # Generate thumbnail
        title = script.get("title", "Untitled")
        try:
            result = gen_module.create_thumbnail(str(keeper_image), title, str(output_path))
            if result:
                print(f"  Thumbnail generated: {output_path.name}")
            return result
        except Exception as e:
            print(f"  Thumbnail error: {e}")
            return None

    def run_pipeline(
        self,
        story: dict,
        skip_images: bool = False,
        skip_audio: bool = False,
        skip_video: bool = False,
    ) -> dict:
        """Run the complete pipeline for a story."""
        print("=" * 60)
        print("THE KEEPER - Episode Pipeline")
        print("=" * 60)

        # Generate episode ID and create directory
        episode_id = self.generate_episode_id()
        title = story.get("title", "Untitled Story")
        episode_dir = self.create_episode_directory(episode_id, title)

        print(f"\nEpisode: {episode_id}")
        print(f"Title: {title}")
        print(f"Directory: {episode_dir}")

        results = {
            "episode_id": episode_id,
            "title": title,
            "directory": str(episode_dir),
            "status": "in_progress",
        }

        # Save original story
        story_path = episode_dir / "story.json"
        with open(story_path, "w") as f:
            json.dump(story, f, indent=2)

        # Step 1: Generate script
        script_path = episode_dir / "script.json"
        script = self.run_script_generation(story, script_path)
        results["script"] = str(script_path)

        # Step 2: Generate images
        if not skip_images:
            images_dir = episode_dir / "images"
            images = self.run_image_generation(script, images_dir)
            results["images"] = images
        else:
            print("\n[2/6] Skipping image generation...")

        # Step 3: Generate audio
        audio_path = episode_dir / "audio" / "narration.mp3"
        if not skip_audio:
            audio = self.run_audio_generation(script_path, audio_path)
            results["audio"] = audio
        else:
            print("\n[3/6] Skipping audio generation...")

        # Step 4: Generate manifest
        manifest_path = episode_dir / "manifest.json"
        manifest = self.run_manifest_generation(
            script_path,
            manifest_path,
            episode_dir / "images",
            audio_path,
        )
        results["manifest"] = str(manifest_path)

        # Step 5: Assemble video
        video_path = episode_dir / "output" / "final.mp4"
        if not skip_video:
            video = self.run_video_assembly(manifest_path, video_path)
            results["video"] = video
        else:
            print("\n[5/6] Skipping video assembly...")

        # Step 6: Generate thumbnail
        thumbnail_path = episode_dir / "output" / "thumbnail.png"
        thumbnail = self.run_thumbnail_generation(script, thumbnail_path)
        results["thumbnail"] = thumbnail

        results["status"] = "complete"
        results["completed_at"] = datetime.now().isoformat()

        # Save results
        results_path = episode_dir / "pipeline_results.json"
        with open(results_path, "w") as f:
            json.dump(results, f, indent=2)

        print("\n" + "=" * 60)
        print("Pipeline Complete!")
        print("=" * 60)
        print(f"Episode: {episode_id}")
        print(f"Directory: {episode_dir}")

        return results


def main():
    parser = argparse.ArgumentParser(description="Run The Keeper episode pipeline")
    parser.add_argument("--story", type=Path, help="Path to story JSON file")
    parser.add_argument("--skip-images", action="store_true", help="Skip image generation")
    parser.add_argument("--skip-audio", action="store_true", help="Skip audio generation")
    parser.add_argument("--skip-video", action="store_true", help="Skip video assembly")

    args = parser.parse_args()

    orchestrator = PipelineOrchestrator()

    if args.story:
        # Load story from file
        with open(args.story) as f:
            story = json.load(f)
    else:
        # Use sample story
        sample_path = Path("test_episode/sample_story.json")
        if sample_path.exists():
            with open(sample_path) as f:
                story = json.load(f)
        else:
            print("No story provided and no sample found.")
            print("Usage: python -m src.orchestrator --story path/to/story.json")
            sys.exit(1)

    results = orchestrator.run_pipeline(
        story,
        skip_images=args.skip_images,
        skip_audio=args.skip_audio,
        skip_video=args.skip_video,
    )

    print(f"\nResults saved to: {results['directory']}/pipeline_results.json")


if __name__ == "__main__":
    main()
