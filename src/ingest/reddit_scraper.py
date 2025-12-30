"""Reddit story scraper using PRAW"""
import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

try:
    import praw
except ImportError:
    praw = None


class RedditScraper:
    """Scrape stories from Reddit subreddits."""

    # Target subreddits for stories
    SUBREDDITS = [
        "confessions",
        "TrueOffMyChest",
        "relationships",
        "AmItheAsshole",
        "tifu",
        "nosleep",
        "LetsNotMeet",
    ]

    # Keywords that suggest good Keeper material
    KEEPER_KEYWORDS = [
        "secret", "never told", "confession", "family secret",
        "grandmother", "grandfather", "deathbed", "dying wish",
        "haunted", "creepy", "unexplained", "mystery",
        "southern", "small town", "rural", "country",
        "betrayal", "affair", "hidden", "buried",
        "inheritance", "will", "estate", "old house",
    ]

    def __init__(self):
        if praw is None:
            raise ImportError("PRAW not installed. Run: pip install praw")

        client_id = os.getenv("REDDIT_CLIENT_ID")
        client_secret = os.getenv("REDDIT_CLIENT_SECRET")
        user_agent = os.getenv("REDDIT_USER_AGENT", "TheKeeper/1.0")

        if not client_id or not client_secret:
            raise ValueError("REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET must be set in .env")

        self.reddit = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=user_agent,
        )

    def calculate_keeper_score(self, title: str, text: str) -> int:
        """Calculate how well a story fits The Keeper persona."""
        score = 0
        combined = (title + " " + text).lower()

        # Check for keywords
        for keyword in self.KEEPER_KEYWORDS:
            if keyword in combined:
                score += 10

        # Bonus for family-related stories
        if any(word in combined for word in ["family", "mother", "father", "sibling"]):
            score += 15

        # Bonus for confessional tone
        if any(phrase in combined for phrase in ["i never", "i always", "i finally"]):
            score += 10

        # Bonus for emotional weight
        if any(word in combined for word in ["guilt", "shame", "regret", "haunted"]):
            score += 15

        return score

    def scrape_subreddit(
        self,
        subreddit_name: str,
        limit: int = 50,
        min_upvotes: int = 500,
        min_words: int = 400,
    ) -> list[dict]:
        """Scrape stories from a subreddit."""
        stories = []
        subreddit = self.reddit.subreddit(subreddit_name)

        for submission in subreddit.hot(limit=limit):
            # Skip if not enough upvotes
            if submission.score < min_upvotes:
                continue

            # Skip if too short
            text = submission.selftext
            word_count = len(text.split())
            if word_count < min_words:
                continue

            # Skip removed/deleted posts
            if text in ["[removed]", "[deleted]", ""]:
                continue

            keeper_score = self.calculate_keeper_score(submission.title, text)

            story = {
                "reddit_id": submission.id,
                "title": submission.title,
                "original_text": text,
                "subreddit": subreddit_name,
                "upvotes": submission.score,
                "num_comments": submission.num_comments,
                "word_count": word_count,
                "keeper_score": keeper_score,
                "url": f"https://reddit.com{submission.permalink}",
                "created_utc": datetime.fromtimestamp(submission.created_utc).isoformat(),
                "scraped_at": datetime.now().isoformat(),
                "source_type": "reality",  # Reddit stories are "reality" based
            }
            stories.append(story)

        return stories

    def scrape_all(
        self,
        limit_per_sub: int = 25,
        min_upvotes: int = 500,
        min_words: int = 400,
    ) -> list[dict]:
        """Scrape from all target subreddits."""
        all_stories = []

        for subreddit in self.SUBREDDITS:
            try:
                print(f"Scraping r/{subreddit}...")
                stories = self.scrape_subreddit(
                    subreddit,
                    limit=limit_per_sub,
                    min_upvotes=min_upvotes,
                    min_words=min_words,
                )
                all_stories.extend(stories)
                print(f"  Found {len(stories)} stories")
            except Exception as e:
                print(f"  Error scraping r/{subreddit}: {e}")

        # Sort by keeper_score
        all_stories.sort(key=lambda x: x["keeper_score"], reverse=True)

        return all_stories

    def save_stories(self, stories: list[dict], output_path: Optional[Path] = None) -> Path:
        """Save scraped stories to JSON."""
        if output_path is None:
            output_path = Path("data/scraped_stories.json")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w") as f:
            json.dump(stories, f, indent=2)

        return output_path


if __name__ == "__main__":
    scraper = RedditScraper()
    stories = scraper.scrape_all()
    output = scraper.save_stories(stories)
    print(f"\nSaved {len(stories)} stories to {output}")

    # Show top 5
    print("\nTop 5 stories by Keeper score:")
    for i, story in enumerate(stories[:5], 1):
        print(f"{i}. [{story['keeper_score']}] {story['title'][:60]}...")
