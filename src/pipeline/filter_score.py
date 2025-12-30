"""Story scoring and filtering"""
import json
from pathlib import Path
from typing import Optional


class StoryScorer:
    """Score and rank stories for The Keeper persona."""

    # Weights for different scoring factors
    WEIGHTS = {
        "keeper_score": 2.0,      # Custom keeper relevance score
        "upvotes": 0.001,         # Reddit upvotes (diminishing returns)
        "comments": 0.005,        # Engagement indicator
        "word_count": 0.001,      # Prefer longer stories (up to a point)
    }

    # Ideal word count range
    IDEAL_MIN_WORDS = 500
    IDEAL_MAX_WORDS = 2000

    def score_story(self, story: dict) -> float:
        """Calculate overall story score."""
        score = 0.0

        # Keeper relevance (already calculated)
        score += story.get("keeper_score", 0) * self.WEIGHTS["keeper_score"]

        # Social proof (logarithmic scaling)
        upvotes = story.get("upvotes", 0)
        if upvotes > 0:
            import math
            score += math.log10(upvotes) * 10

        # Engagement
        comments = story.get("num_comments", 0)
        if comments > 0:
            import math
            score += math.log10(comments) * 5

        # Word count (prefer ideal range)
        word_count = story.get("word_count", 0)
        if self.IDEAL_MIN_WORDS <= word_count <= self.IDEAL_MAX_WORDS:
            score += 20  # Bonus for ideal length
        elif word_count > self.IDEAL_MAX_WORDS:
            # Slight penalty for very long stories (harder to adapt)
            score -= (word_count - self.IDEAL_MAX_WORDS) * 0.001

        return score

    def rank_stories(self, stories: list[dict]) -> list[dict]:
        """Rank stories by score."""
        for story in stories:
            story["final_score"] = self.score_story(story)

        return sorted(stories, key=lambda x: x["final_score"], reverse=True)

    def filter_top_candidates(
        self,
        stories: list[dict],
        count: int = 10,
        min_score: float = 30.0,
    ) -> list[dict]:
        """Get top candidate stories."""
        ranked = self.rank_stories(stories)

        # Filter by minimum score
        filtered = [s for s in ranked if s["final_score"] >= min_score]

        return filtered[:count]

    def load_and_filter(
        self,
        input_path: Path,
        output_path: Optional[Path] = None,
        count: int = 10,
    ) -> list[dict]:
        """Load stories from JSON, filter, and optionally save."""
        with open(input_path) as f:
            stories = json.load(f)

        candidates = self.filter_top_candidates(stories, count=count)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w") as f:
                json.dump(candidates, f, indent=2)

        return candidates


if __name__ == "__main__":
    scorer = StoryScorer()
    input_path = Path("data/scraped_stories.json")

    if input_path.exists():
        candidates = scorer.load_and_filter(
            input_path,
            output_path=Path("data/approved_stories.json"),
            count=10,
        )
        print(f"Top {len(candidates)} candidates:")
        for i, story in enumerate(candidates, 1):
            print(f"{i}. [{story['final_score']:.1f}] {story['title'][:50]}...")
    else:
        print(f"No stories found at {input_path}")
