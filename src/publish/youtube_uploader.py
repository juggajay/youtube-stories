"""YouTube video uploader with OAuth authentication"""
import os
import json
import pickle
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

try:
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
except ImportError:
    InstalledAppFlow = None
    build = None


class YouTubeUploader:
    """Upload videos to YouTube with OAuth authentication."""

    SCOPES = [
        "https://www.googleapis.com/auth/youtube",  # Full access including brand accounts
    ]

    # Default video settings
    DEFAULT_CATEGORY = "24"  # Entertainment
    DEFAULT_PRIVACY = "private"  # Start private, user can change

    def __init__(
        self,
        client_secrets_path: Optional[Path] = None,
        token_path: Optional[Path] = None,
    ):
        if InstalledAppFlow is None:
            raise ImportError(
                "Google API libraries not installed. Run: "
                "pip install google-api-python-client google-auth-oauthlib"
            )

        if client_secrets_path is None:
            client_secrets_path = Path("client_secret.json")
        if token_path is None:
            token_path = Path("token.pickle")

        self.client_secrets_path = client_secrets_path
        self.token_path = token_path
        self.youtube = None

    def authenticate(self) -> bool:
        """Authenticate with YouTube API."""
        credentials = None

        # Load existing token
        if self.token_path.exists():
            with open(self.token_path, "rb") as f:
                credentials = pickle.load(f)

        # Refresh or get new credentials
        if not credentials or not credentials.valid:
            if credentials and credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
            else:
                if not self.client_secrets_path.exists():
                    raise FileNotFoundError(
                        f"Client secrets not found: {self.client_secrets_path}\n"
                        "Download from Google Cloud Console."
                    )

                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.client_secrets_path),
                    self.SCOPES,
                )
                credentials = flow.run_local_server(port=0)

            # Save credentials
            with open(self.token_path, "wb") as f:
                pickle.dump(credentials, f)

        self.youtube = build("youtube", "v3", credentials=credentials)
        return True

    def list_channels(self) -> list[dict]:
        """List all channels accessible by authenticated user."""
        if self.youtube is None:
            self.authenticate()

        # Get channels the user owns or manages
        request = self.youtube.channels().list(
            part="snippet,contentDetails",
            mine=True
        )
        response = request.execute()

        channels = []
        for item in response.get("items", []):
            channels.append({
                "id": item["id"],
                "title": item["snippet"]["title"],
                "description": item["snippet"].get("description", ""),
            })

        return channels

    def select_channel(self) -> Optional[str]:
        """Interactively select a channel from available channels."""
        channels = self.list_channels()

        if not channels:
            print("No channels found!")
            return None

        if len(channels) == 1:
            print(f"Using channel: {channels[0]['title']}")
            return channels[0]["id"]

        print("\nAvailable channels:")
        for i, channel in enumerate(channels, 1):
            print(f"  {i}. {channel['title']} ({channel['id']})")

        while True:
            try:
                choice = input("\nSelect channel number: ").strip()
                idx = int(choice) - 1
                if 0 <= idx < len(channels):
                    selected = channels[idx]
                    print(f"Selected: {selected['title']}")
                    return selected["id"]
            except (ValueError, IndexError):
                pass
            print("Invalid choice. Try again.")

    def upload_video(
        self,
        video_path: Path,
        title: str,
        description: str,
        tags: Optional[list[str]] = None,
        category: str = None,
        privacy: str = None,
        thumbnail_path: Optional[Path] = None,
    ) -> dict:
        """Upload a video to YouTube."""
        if self.youtube is None:
            self.authenticate()

        if not video_path.exists():
            raise FileNotFoundError(f"Video not found: {video_path}")

        # Prepare metadata
        body = {
            "snippet": {
                "title": title[:100],  # YouTube limit
                "description": description[:5000],  # YouTube limit
                "tags": tags or ["storytelling", "southern gothic", "mystery"],
                "categoryId": category or self.DEFAULT_CATEGORY,
            },
            "status": {
                "privacyStatus": privacy or self.DEFAULT_PRIVACY,
                "selfDeclaredMadeForKids": False,
            },
        }

        # Upload video
        media = MediaFileUpload(
            str(video_path),
            chunksize=1024 * 1024,  # 1MB chunks
            resumable=True,
        )

        print(f"Uploading: {video_path.name}")
        request = self.youtube.videos().insert(
            part=",".join(body.keys()),
            body=body,
            media_body=media,
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                print(f"  Progress: {int(status.progress() * 100)}%")

        video_id = response["id"]
        video_url = f"https://youtube.com/watch?v={video_id}"

        print(f"Upload complete: {video_url}")

        # Upload thumbnail if provided
        if thumbnail_path and thumbnail_path.exists():
            self.set_thumbnail(video_id, thumbnail_path)

        return {
            "video_id": video_id,
            "url": video_url,
            "title": title,
        }

    def set_thumbnail(self, video_id: str, thumbnail_path: Path) -> bool:
        """Set custom thumbnail for a video."""
        if self.youtube is None:
            self.authenticate()

        if not thumbnail_path.exists():
            print(f"Thumbnail not found: {thumbnail_path}")
            return False

        print(f"Setting thumbnail: {thumbnail_path.name}")

        media = MediaFileUpload(str(thumbnail_path))
        self.youtube.thumbnails().set(
            videoId=video_id,
            media_body=media,
        ).execute()

        return True

    def generate_description(self, script: dict) -> str:
        """Generate YouTube description from script."""
        title = script.get("title", "")
        hook = script.get("hook_line", "")
        mood = script.get("visual_mood", "")
        emotion = script.get("core_emotion", "")

        description = f"""{hook}

A tale of {emotion.lower()} and secrets, told by The Keeper.

---

The Keeper shares stories whispered in the twilight - tales of family secrets,
small-town mysteries, and the weight of the past. Some say she knows more
than she lets on. Some say she's been here longer than anyone remembers.

Pull up a chair, honey. The Keeper has a story for you.

---

#SouthernGothic #Storytelling #Mystery #TheKeeper #TalesFromThePorch
"""
        return description

    def generate_tags(self, script: dict) -> list[str]:
        """Generate tags from script."""
        base_tags = [
            "The Keeper",
            "Southern Gothic",
            "storytelling",
            "mystery",
            "family secrets",
            "small town stories",
            "atmospheric",
            "creepy stories",
            "tales from the south",
        ]

        # Add mood-based tags
        mood = script.get("visual_mood", "").lower()
        if mood:
            base_tags.append(mood)

        emotion = script.get("core_emotion", "").lower()
        if emotion:
            base_tags.append(emotion)

        return base_tags[:15]  # YouTube limit


if __name__ == "__main__":
    uploader = YouTubeUploader()

    # Test authentication
    try:
        uploader.authenticate()
        print("YouTube authentication successful!")
    except Exception as e:
        print(f"Authentication failed: {e}")
