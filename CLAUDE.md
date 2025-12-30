# CLAUDE.md - The Keeper

This file serves as the **Source of Truth** for The Keeper - an autonomous AI-generated Southern Gothic storytelling YouTube channel.

---

## Project Overview

An autonomous content pipeline that transforms Reddit stories into atmospheric Southern Gothic narration videos. The channel features "The Keeper" — an 82-year-old Southern woman who retells confessions and family secrets as oral folklore.

**Niche:** Digital Folklore / Southern Gothic Noir
**Target Audience:** US adults 25-55+, passive listeners, "second screen" content
**Content Format:** 8-15 minute single-narrator story videos
**Differentiator:** Southern Gothic tone + single consistent narrator archetype

---

## The Keeper - Voice Persona

### Character Identity

- **Age:** 82 years old
- **Location:** Willow Creek, Mississippi
- **Backstory:** Lived in the same house her grandmother was born in. Buried two husbands, raised children who left, outlived most of her secrets.
- **Role:** A "Sin Eater" — she takes confessions and holds them so others don't have to carry the weight.

### Voice Characteristics

| Attribute | Description |
|-----------|-------------|
| **Cadence** | Unhurried but deliberate. Choosing words carefully. |
| **Warmth** | Not cold, not cruel, but not soft. Seen too much to be shocked. |
| **Weight** | Every word costs something. Don't waste them. |
| **Humor** | Dry, dark, rare. A single wry observation cuts deeper than paragraphs. |

### ElevenLabs Configuration

```python
VOICE_CONFIG = {
    "voice_id": "ENV_VAR",  # Set ELEVENLABS_VOICE_ID in .env
    "model": "eleven_multilingual_v2",
    "settings": {
        "stability": 0.7,
        "similarity_boost": 0.8,
        "style": 0.4,
        "use_speaker_boost": True
    }
}
```

### Keeper Expression Library

Located in `assets/keeper/` with 8 locked expressions:

| Expression | Use Case |
|------------|----------|
| `default.jpg` | Standard narration |
| `mysterious.jpg` | Opening, teasing secrets |
| `haunted.jpg` | Painful memories, weight |
| `shock.jpg` | Reveal moments |
| `sorrow.jpg` | Tragic consequences |
| `warning.jpg` | Cautionary beats |
| `disgust.jpg` | Moral judgment |
| `reflective.jpg` | Closing, looking back |

**CRITICAL:** These images use a locked seed (42) for character consistency. Do not regenerate.

---

## Architecture Principle: Modular Design

**Components communicate ONLY via standardized JSON contracts.**

Each module is a black box. The script generator doesn't care how the audio engine works. They only exchange well-defined JSON.

```
[Module A] ---> JSON Contract ---> [Module B]
```

### Why This Matters

1. **Testability** — Each module can be tested in isolation with mock JSON
2. **Replaceability** — Swap Gemini for another LLM by changing one module
3. **Debugging** — Inspect the JSON between stages to find issues
4. **Parallelism** — Modules can be developed independently
5. **Auditability** — JSON contracts serve as audit logs

### Module Boundaries

```
reddit_scraper.py   --> daily_stories.json       (NOT YET IMPLEMENTED)
filter_score.py     --> approved_stories.json    (NOT YET IMPLEMENTED)
generate_script.py  --> episode_script.json
generate_scenes.py  --> image_manifest.json
generate_audio.py   --> audio file (narration.mp3)
assemble_video.py   --> video file (episode.mp4)
generate_thumbnail.py --> thumbnail file
```

---

## Pipeline Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     EPISODE PRODUCTION FLOW                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. INGEST (TODO: reddit_scraper.py)                           │
│     └─→ Scrape target subreddits                               │
│     └─→ Apply filters (2500+ chars, keywords, upvotes)         │
│     └─→ Tag source_type (reality/fiction)                      │
│     └─→ Output: daily_stories.json                             │
│                                                                 │
│  2. REVIEW (Airtable Dashboard - TODO)                         │
│     └─→ Stories appear as "Pending Review"                     │
│     └─→ Approve/reject/edit                                    │
│     └─→ Approved stories → "Ready for Script"                  │
│                                                                 │
│  3. SCRIPT (generate_script.py) ✅                             │
│     └─→ Load approved story + v4 master prompt                 │
│     └─→ Generate via Gemini                                    │
│     └─→ Output: episode_script.json                            │
│                                                                 │
│  4. IMAGES (generate_scenes.py) ✅                             │
│     └─→ Read image_prompts from script                         │
│     └─→ Generate scene illustrations (Gemini)                  │
│     └─→ Output: image_manifest.json + images/*.png             │
│                                                                 │
│  5. AUDIO (generate_audio.py) ✅                               │
│     └─→ Process script with pacing markers                     │
│     └─→ Generate via ElevenLabs                                │
│     └─→ Output: audio/narration.mp3                            │
│                                                                 │
│  6. VIDEO (assemble_video.py) ✅                               │
│     └─→ Combine images + audio via FFmpeg                      │
│     └─→ Apply Ken Burns zoom + crossfades                      │
│     └─→ Output: output/episode.mp4                             │
│                                                                 │
│  7. THUMBNAIL (generate_thumbnail.py) ✅                       │
│     └─→ Keeper image + title overlay                           │
│     └─→ Output: output/thumbnail.jpg                           │
│                                                                 │
│  8. PUBLISH (TODO: youtube_uploader.py)                        │
│     └─→ Upload video + thumbnail                               │
│     └─→ Apply SEO metadata                                     │
│     └─→ Schedule or publish                                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Script Generation

### Master Prompt Location

**Current:** `docs/prompts/keeper_master_prompt_v4.md`

The v4 prompt includes:
- Foreshadowing requirement (plant detail → payoff)
- Misdirection mandate (false assumption → actual truth)
- Reframing reveals (not just explaining)
- Dialogue beats (2-3 required)
- Specificity mandate (concrete details over abstract)
- "Oh No" test for reveal quality
- Concrete endings (no abstract "weight" statements)

### Story Formula (Mandatory)

Every story MUST follow: **ACTION → REVERSAL → CONSEQUENCE**

If the source lacks a reversal or consequence, the LLM MUST invent one.

### 6-Phase Narrative Structure

| Phase | Timestamp | Words | Purpose |
|-------|-----------|-------|---------|
| **Hook** | 0:00-0:30 | ~75 | Drop into action, tease reversal |
| **Before** | 0:30-2:00 | ~200 | Establish who/why, plant detail |
| **Crack** | 2:00-3:30 | ~200 | First hint something's wrong |
| **Dig** | 3:30-6:00 | ~350 | Escalating discoveries |
| **Reversal** | 6:00-8:00 | ~250 | Truth that reframes everything |
| **Weight** | 8:00-10:00 | ~200 | Consequence, concrete image, Keeper hook |

### Pacing Markers

Use these in scripts for audio production:

| Marker | Effect |
|--------|--------|
| `[PAUSE]` | 1.5 second silence |
| `[LONG PAUSE]` | 3 second silence |
| `[BEAT]` | Brief half-second hesitation |
| `[SLOWER]` | Reduce speaking pace |
| `[HUSHED]` | Lower volume, intimate |

**CRITICAL:** Sensory details must be PROSE, not markers.

```
WRONG: [SOUND of crickets chirping]
RIGHT: "The crickets sang loud enough to drown out thinking."
```

### Script Output Format

```json
{
  "title": "Evocative title, no spoilers",
  "hook_line": "First line for thumbnails/teasers",
  "story_formula": {
    "action": "What someone did",
    "reversal": "Truth that changes everything",
    "consequence": "How this changed someone"
  },
  "foreshadowing": {
    "planted_detail": "Detail planted early",
    "payoff": "How it pays off in reveal"
  },
  "misdirection": {
    "false_assumption": "What listeners will assume",
    "actual_truth": "The real answer"
  },
  "script_text": "Full monologue with [PAUSE] markers",
  "word_count": 1400-1800,
  "estimated_duration": "10:00",
  "visual_mood": "Dark | Somber | Tense | Haunting",
  "core_emotion": "Betrayal | Grief | Guilt | Revenge | Secrets",
  "reversal_timestamp": "07:00",
  "image_prompts": [
    {
      "timestamp": "0:15",
      "phase": "hook",
      "template": "exterior_house",
      "description": "Scene description for image generation"
    }
  ]
}
```

---

## Image Generation

### Dual Visual Strategy

1. **The Keeper (Photorealistic)** — Locked character with fixed seed
2. **Scene Illustrations (Painterly)** — Story-specific, Andrew Wyeth / Edward Hopper inspired

### Scene Templates

| Template | Use Case |
|----------|----------|
| `exterior_house` | Establishing shots, Southern homes |
| `interior_room` | Indoor scenes, discovery moments |
| `object_focus` | Letters, photographs, evidence |
| `figure_silhouette` | Anonymous figures, mystery |
| `landscape` | Southern vistas, atmosphere |
| `aftermath` | Consequences, empty spaces |

### Scene Style Prompt

```
Southern Gothic illustration, painterly oil painting style,
muted sepia tones, desaturated colors, atmospheric,
soft focus edges, humid air texture, melancholic mood,
like a faded memory or daguerreotype come to life,
chiaroscuro lighting, heavy shadows, sense of decay and secrets,
inspired by Andrew Wyeth and Edward Hopper
```

### Image Count Per Episode

**Target: 4-6 images** mapped to the 6-phase structure:

```
[0:00]  Keeper (opening expression)
[0:15]  Scene - The Setting
[2:30]  Scene - The Crack
[4:30]  Scene - The Dig
[6:00]  Keeper (reaction expression)
[7:00]  Scene - The Reversal/Aftermath
```

---

## Video Assembly

### FFmpeg Configuration

```python
VIDEO_CONFIG = {
    "resolution": "1920x1080",
    "codec": "libx264",
    "preset": "medium",
    "crf": 18,
    "fps": 24,
    "audio_codec": "aac",
    "audio_bitrate": "192k"
}
```

### Ken Burns Effect

Each image gets subtle zoom (1.05x) over its duration for visual interest.

### Image Timeline

Assembled from `episode_manifest.json` which combines:
- Keeper expression images (from `assets/keeper/`)
- Scene illustrations (from generated `images/`)
- Timestamps from script's `image_prompts`

---

## File Structure

```
youtube1/
├── CLAUDE.md                    # This file (Source of Truth)
├── .env                         # API keys (never commit)
├── .env.example                 # Template for .env
├── requirements.txt             # Python dependencies
│
├── assets/
│   └── keeper/                  # Locked character expressions
│       ├── default.jpg
│       ├── mysterious.jpg
│       ├── haunted.jpg
│       └── ... (8 total)
│
├── docs/
│   ├── plans/                   # Design documents
│   │   └── 2025-12-30-southern-gothic-channel-design.md
│   ├── prompts/                 # LLM prompts
│   │   ├── keeper_master_prompt_v4.md  # CURRENT
│   │   └── keeper_master_prompt_v3.md  # Previous
│   └── keeper-style-skill.md    # Style reference
│
├── test_episode/                # Sample episode workspace
│   ├── sample_story.json        # Input story
│   ├── episode_script.json      # Generated script
│   ├── episode_manifest.json    # Image timeline
│   ├── image_manifest.json      # Generated images list
│   ├── generate_script.py       # Script generation
│   ├── generate_scenes.py       # Image generation
│   ├── generate_audio.py        # Audio generation
│   ├── generate_thumbnail.py    # Thumbnail generation
│   ├── assemble_video.py        # Video assembly
│   ├── images/                  # Generated scene images
│   ├── audio/                   # Generated audio
│   │   └── narration.mp3
│   └── output/                  # Final outputs
│       ├── episode.mp4
│       └── thumbnail.jpg
│
└── src/                         # Production modules (TODO)
    ├── ingest/
    ├── pipeline/
    ├── publish/
    └── utils/
```

---

## Environment Variables

Required in `.env` (never commit):

```bash
# LLM (Script Generation)
GOOGLE_API_KEY=your_gemini_api_key

# Audio Generation
ELEVENLABS_API_KEY=your_api_key
ELEVENLABS_VOICE_ID=your_voice_id

# Image Generation (if using external API)
NANO_BANANA_API_KEY=your_api_key  # Optional, currently using Gemini

# Reddit (Story Ingestion) - TODO
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=TheKeeper/1.0

# Airtable (Review Dashboard) - TODO
AIRTABLE_API_KEY=your_api_key
AIRTABLE_BASE_ID=your_base_id

# YouTube (Publishing) - TODO
YOUTUBE_CLIENT_ID=your_client_id
YOUTUBE_CLIENT_SECRET=your_client_secret
```

---

## Running the Pipeline

### Prerequisites

1. Python 3.10+
2. FFmpeg installed and in PATH
3. `.env` file configured with API keys

### Manual Execution (Current)

```bash
# 1. Generate script from story
python test_episode/generate_script.py

# 2. Generate scene images
python test_episode/generate_scenes.py

# 3. Generate audio narration
python test_episode/generate_audio.py

# 4. Assemble final video
python test_episode/assemble_video.py

# 5. Generate thumbnail
python test_episode/generate_thumbnail.py
```

### Orchestrated Execution (TODO)

```bash
python run_pipeline.py --story test_episode/sample_story.json
```

---

## Writing Standards

### The Keeper's Laws

1. **BANISH CLICHÉS** — No "shiver down spine," "blood ran cold," etc.
2. **SENSORY MANDATE** — Every paragraph needs non-visual sense (smell, sound, touch)
3. **SENTENCE RHYTHM** — Alternate long rolling sentences with short brutal facts
4. **TIMELESSNESS FILTER** — Describe modern tech with distance ("words on a little screen")
5. **ANTI-FLUFF** — Every paragraph adds NEW information or gets cut
6. **THREE-SENTENCE RULE** — No topic gets more than 3 sentences before moving on
7. **DENSITY MANDATE** — 1 plot point per 30 seconds of audio

### "Honey" Usage

The Keeper calls everyone "Honey" — but limit to **3 times maximum** per script. More feels repetitive.

### Forbidden Patterns

- "Day after day..." (just say what happened)
- "Little did she know..." (show, don't tell)
- "Looking back now..." (you're already looking back)
- Multiple rhetorical questions in a row
- Weather descriptions unless plot-relevant
- Abstract endings about "weight" or "burden"

---

## Story Sources

### Target Subreddits

| Subreddit | Source Type | Best For |
|-----------|-------------|----------|
| r/confessions | Reality | Raw family secrets |
| r/TrueOffMyChest | Reality | Emotional drama |
| r/AmItheAsshole | Reality | Relationship conflicts |
| r/relationships | Reality | Betrayal stories |
| r/nosleep | Fiction | Horror, full creative license |
| r/LetsNotMeet | Reality | Creepy encounters |

### Content Filters (TODO)

```python
FILTER_CONFIG = {
    "min_upvotes": 500,
    "min_chars": 2500,      # ~400 words minimum
    "max_chars": 15000,     # ~2500 words cap
    "min_comments": 50,
}

PREFERRED_KEYWORDS = [
    "inheritance", "will", "deathbed", "affair",
    "buried", "attic", "found letters", "real father",
    "small town", "church", "rumor", "family secret"
]
```

---

## Quick Reference

### Key Thresholds

| Metric | Target |
|--------|--------|
| Script word count | 1,400-1,800 |
| Episode duration | 8-15 minutes |
| Images per episode | 4-6 |
| "Honey" count | Max 3 |
| Reversal timestamp | ~7:00 mark |

### Pipeline Status

| Component | Status | File |
|-----------|--------|------|
| Script Generation | ✅ Working | `generate_script.py` |
| Scene Images | ✅ Working | `generate_scenes.py` |
| Audio Generation | ✅ Working | `generate_audio.py` |
| Video Assembly | ✅ Working | `assemble_video.py` |
| Thumbnail | ✅ Working | `generate_thumbnail.py` |
| Reddit Ingestion | ❌ TODO | — |
| Airtable Review | ❌ TODO | — |
| YouTube Upload | ❌ TODO | — |
| Orchestrator | ❌ TODO | — |

### Current Prompt Version

**v4** — Located at `docs/prompts/keeper_master_prompt_v4.md`

Key features: Foreshadowing, Misdirection, Reframing Reveals, Dialogue Beats, Concrete Endings

---

## Troubleshooting

### Audio reads bracketed markers aloud

**Cause:** LLM output sensory markers like `[SOUND of crickets]` instead of prose.

**Fix:**
1. v4 prompt explicitly forbids this
2. `generate_audio.py` strips errant markers as safety net

### Character inconsistency in Keeper images

**Cause:** Generating new Keeper images without fixed seed.

**Fix:** Use locked images from `assets/keeper/`. Never regenerate.

### Manifest timestamps don't match script

**Cause:** `episode_manifest.json` needs manual update after script regeneration.

**Fix:** TODO — Auto-generate manifest from `episode_script.json`

### FFmpeg not found

**Fix:** Install FFmpeg and ensure it's in system PATH.
- Windows: `winget install ffmpeg` or download from gyan.dev
- Mac: `brew install ffmpeg`
- Linux: `apt install ffmpeg`

---

*Last updated: 2025-12-30*
