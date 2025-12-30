"""
Assemble final video using FFmpeg
Combines images with proper duration + audio
"""

import os
import json
import subprocess
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def get_audio_duration(audio_path: str) -> float:
    """Get audio duration using ffprobe."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return float(result.stdout.strip())


def timestamp_to_seconds(ts: str) -> float:
    """Convert M:SS or MM:SS to seconds."""
    parts = ts.split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(ts)


def create_image_video(image_path: str, duration: float, output_path: str) -> bool:
    """Create a video segment from a single image."""
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", image_path,
        "-t", str(duration),
        "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "23",
        "-r", "24",
        "-pix_fmt", "yuv420p",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def assemble_video(manifest_path: Path, output_path: Path):
    """Assemble video from manifest."""

    with open(manifest_path) as f:
        manifest = json.load(f)

    timeline = manifest.get("image_timeline", [])
    audio_path = Path("test_episode/audio/narration.mp3")

    if not audio_path.exists():
        print(f"ERROR: Audio not found at {audio_path}")
        return None

    # Get audio duration
    audio_duration = get_audio_duration(str(audio_path))
    print(f"Audio duration: {audio_duration:.2f} seconds")

    # Calculate image durations based on timeline
    images_with_duration = []
    for i, item in enumerate(timeline):
        start = timestamp_to_seconds(item["timestamp"])

        # Calculate end time
        if i + 1 < len(timeline):
            end = timestamp_to_seconds(timeline[i + 1]["timestamp"])
        else:
            end = audio_duration

        duration = end - start
        if duration <= 0:
            continue

        # Handle relative paths
        image_path = Path("test_episode") / item["image"]
        if not image_path.exists():
            image_path = Path("test_episode/images") / Path(item["image"]).name

        if image_path.exists():
            images_with_duration.append({
                "path": str(image_path.absolute()),
                "duration": duration,
                "description": item.get("description", "")
            })
            print(f"  [{item['timestamp']}] {duration:.1f}s - {item.get('description', '')[:40]}...")

    if not images_with_duration:
        print("ERROR: No valid images found!")
        return None

    # Create temp directory for segments
    temp_dir = Path("test_episode/temp")
    temp_dir.mkdir(parents=True, exist_ok=True)

    # Create video segments for each image
    print(f"\nCreating {len(images_with_duration)} video segments...")
    segment_paths = []

    for i, img in enumerate(images_with_duration):
        segment_path = temp_dir / f"segment_{i:02d}.mp4"
        print(f"  Segment {i+1}: {img['duration']:.1f}s")

        if create_image_video(img['path'], img['duration'], str(segment_path)):
            segment_paths.append(segment_path)
        else:
            print(f"    ERROR creating segment {i}")

    if not segment_paths:
        print("ERROR: No segments created!")
        return None

    # Create concat file
    concat_file = temp_dir / "concat.txt"
    with open(concat_file, "w") as f:
        for seg in segment_paths:
            f.write(f"file '{seg.absolute()}'\n")

    # Concatenate segments and add audio
    print("\nConcatenating segments and adding audio...")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-i", str(audio_path.absolute()),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        "-map", "0:v",
        "-map", "1:a",
        "-shortest",
        "-movflags", "+faststart",
        str(output_path)
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

    # Cleanup temp files
    for seg in segment_paths:
        seg.unlink(missing_ok=True)
    concat_file.unlink(missing_ok=True)

    if result.returncode == 0:
        file_size = output_path.stat().st_size / (1024 * 1024)
        print(f"\nSUCCESS: Video created!")
        print(f"File size: {file_size:.2f} MB")

        # Verify duration
        final_duration = get_audio_duration(str(output_path))
        print(f"Duration: {final_duration:.2f} seconds ({final_duration/60:.1f} min)")

        return str(output_path)
    else:
        print(f"\nERROR: FFmpeg failed")
        print(result.stderr[-500:] if result.stderr else "No error output")
        return None


if __name__ == "__main__":
    print("\n" + "="*50)
    print("VIDEO ASSEMBLY")
    print("="*50 + "\n")

    manifest_path = Path("test_episode/episode_manifest.json")
    output_path = Path("test_episode/output/episode.mp4")

    result = assemble_video(manifest_path, output_path)

    if result:
        print("\n" + "="*50)
        print("Video assembly complete!")
        print(f"Output: {result}")
        print("="*50)
