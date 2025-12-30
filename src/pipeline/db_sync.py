"""Airtable database synchronization"""
import os
from datetime import datetime
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

try:
    from pyairtable import Api, Table
except ImportError:
    Api = None
    Table = None


class AirtableSync:
    """Sync stories and episodes with Airtable."""

    # Status options
    STATUS_PENDING = "Pending"
    STATUS_APPROVED = "Approved"
    STATUS_REJECTED = "Rejected"
    STATUS_SCRIPTED = "Scripted"
    STATUS_RENDERED = "Rendered"
    STATUS_PUBLISHED = "Published"

    def __init__(self):
        if Api is None:
            raise ImportError("pyairtable not installed. Run: pip install pyairtable")

        api_key = os.getenv("AIRTABLE_API_KEY")
        base_id = os.getenv("AIRTABLE_BASE_ID")

        if not api_key or not base_id:
            raise ValueError("AIRTABLE_API_KEY and AIRTABLE_BASE_ID must be set in .env")

        self.api = Api(api_key)
        self.base_id = base_id

        # Initialize table references (will create if needed)
        self.stories_table = self.api.table(base_id, "Stories")
        self.episodes_table = self.api.table(base_id, "Episodes")

    def push_story(self, story: dict) -> dict:
        """Push a story to Airtable."""
        record = {
            "Title": story.get("title", "Untitled"),
            "Reddit_URL": story.get("url", ""),
            "Source_Type": story.get("source_type", "reality"),
            "Subreddit": story.get("subreddit", ""),
            "Original_Text": story.get("original_text", "")[:100000],  # Airtable limit
            "Status": self.STATUS_PENDING,
            "Upvotes": story.get("upvotes", 0),
            "Word_Count": story.get("word_count", 0),
            "Score": story.get("final_score", story.get("keeper_score", 0)),
        }

        result = self.stories_table.create(record)
        return result

    def push_stories(self, stories: list[dict]) -> list[dict]:
        """Push multiple stories to Airtable."""
        results = []
        for story in stories:
            try:
                result = self.push_story(story)
                results.append(result)
                print(f"  Pushed: {story.get('title', 'Untitled')[:40]}...")
            except Exception as e:
                print(f"  Error pushing story: {e}")
        return results

    def get_pending_stories(self) -> list[dict]:
        """Get stories pending approval."""
        records = self.stories_table.all(
            formula=f"{{Status}} = '{self.STATUS_PENDING}'"
        )
        return records

    def get_approved_stories(self) -> list[dict]:
        """Get approved stories ready for scripting."""
        records = self.stories_table.all(
            formula=f"{{Status}} = '{self.STATUS_APPROVED}'"
        )
        return records

    def update_story_status(self, record_id: str, status: str) -> dict:
        """Update a story's status."""
        return self.stories_table.update(record_id, {"Status": status})

    def create_episode(
        self,
        story_record_id: str,
        episode_id: str,
        title: str,
        script_json: str,
    ) -> dict:
        """Create an episode record linked to a story."""
        record = {
            "Episode_ID": episode_id,
            "Story": [story_record_id],  # Link to story
            "Title": title,
            "Script_JSON": script_json[:100000],
            "Status": self.STATUS_SCRIPTED,
        }
        return self.episodes_table.create(record)

    def update_episode(
        self,
        record_id: str,
        fields: dict,
    ) -> dict:
        """Update episode fields."""
        return self.episodes_table.update(record_id, fields)

    def mark_episode_rendered(
        self,
        record_id: str,
        video_path: str,
    ) -> dict:
        """Mark episode as rendered with video path."""
        return self.episodes_table.update(record_id, {
            "Status": self.STATUS_RENDERED,
            "Video_Path": video_path,
        })

    def mark_episode_published(
        self,
        record_id: str,
        youtube_url: str,
    ) -> dict:
        """Mark episode as published with YouTube URL."""
        return self.episodes_table.update(record_id, {
            "Status": self.STATUS_PUBLISHED,
            "YouTube_URL": youtube_url,
        })


if __name__ == "__main__":
    # Test connection
    try:
        sync = AirtableSync()
        print("Connected to Airtable!")

        # Check for pending stories
        pending = sync.get_pending_stories()
        print(f"Pending stories: {len(pending)}")

        approved = sync.get_approved_stories()
        print(f"Approved stories: {len(approved)}")

    except Exception as e:
        print(f"Error: {e}")
