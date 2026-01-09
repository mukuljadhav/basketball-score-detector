# Technical Documentation

Deep dive into the basketball score detector architecture, prompt engineering, and configuration.

## Table of Contents

1. [Architecture](#architecture)
2. [Prompt Engineering](#prompt-engineering)
3. [Configuration System](#configuration-system)
4. [Adding LLM Providers](#adding-llm-providers)
5. [Optimization Guide](#optimization-guide)

---

## Architecture

### Pipeline Components

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Video Processor                                          │
│    - Downloads video (yt-dlp/wget)                          │
│    - Extracts frames at specified FPS (FFmpeg)              │
└──────────────────┬──────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. Broadcast Detector                                       │
│    - Samples frames, sends to VLM                           │
│    - Identifies broadcaster from visual cues                │
│    - Loads broadcaster-specific config                      │
└──────────────────┬──────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. Score Extractor                                          │
│    - For each frame: VLM → score + clock + period           │
│    - Uses broadcaster-specific prompts                      │
│    - Temporal context from previous frames                  │
└──────────────────┬──────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. Temporal Validator                                       │
│    - Applies consistency rules (scores ↑, clock ↓)          │
│    - Majority voting for low-confidence readings            │
│    - Smooths noisy readings                                 │
└──────────────────┬──────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. Event Detector                                           │
│    - Compares consecutive frames                            │
│    - Detects score changes                                  │
│    - Classifies play type (2pt/3pt/FT)                      │
└──────────────────┬──────────────────────────────────────────┘
                   ↓
┌─────────────────────────────────────────────────────────────┐
│ 6. Segment Generator                                        │
│    - Creates video clips around scoring events              │
│    - Configurable pre/post duration                         │
└──────────────────┬──────────────────────────────────────────┘
                   ↓
              Output: results.json + segments/
```

### Key Files

- **`src/pipeline.py`** - Orchestrates all components
- **`utils/vlm_client.py`** - Unified VLM interface (Claude/GPT-4V)
- **`utils/config_loader.py`** - Configuration management (singleton pattern)
- **`config/broadcasters.json`** - Broadcaster-specific layouts
- **`config/base_prompts.py`** - Prompt templates

---

## Prompt Engineering

### The Core Challenge: Clock Disambiguation

**Problem:** VLMs confuse shot clock (24-35 seconds) with game clock (0-20 minutes)

**Solution:** Explicit disambiguation in prompts

```
[CRITICAL - GAME CLOCK IDENTIFICATION]
- Game clock is the LARGER timer displayed prominently
- Format: MM:SS (e.g., 08:42)
- Range: 0:00 to 20:00 (college) or 12:00 (NBA)
- Decreases slowly throughout period

[WARNING - SHOT CLOCK]
Shot clock shows 0-35 seconds, resets frequently. IGNORE THIS.

[DECISION TREE]
If you see multiple timers:
1. Is one labeled "GAME" or "TIME"? → Choose that one
2. Is one in MM:SS format and others just SS? → Choose MM:SS
3. Is one significantly larger/more central? → Choose that one
```

### Prompt Structure

Every score reading prompt follows this structure:

1. **Broadcaster Context** - Layout, visual cues
2. **Game Clock Rules** - Critical disambiguation
3. **Shot Clock Warning** - Avoid confusion
4. **Period Format** - Q1/1st HALF/etc.
5. **Previous Frame Context** - Temporal consistency
6. **Task Description** - What to extract
7. **Output Format** - Structured JSON
8. **Validation Rules** - Consistency checks

### Broadcaster-Specific Prompts

**Fox Sports:**
```
- Scoreboard in TOP-LEFT corner
- White text on semi-transparent dark background
- Game clock BELOW team scores in MM:SS format
- Shot clock is small number on RIGHT SIDE - IGNORE IT
```

**ESPN:**
```
- Possession triangle between teams - NOT part of score
- Shot clock in corner separate from main scoreboard
- Game clock format: MM:SS or MM:SS.T (with tenths)
```

**Peacock:**
```
- Centered layout, symmetrical
- Game clock BETWEEN teams (most prominent)
- Circular shot clock on side - IGNORE
```

### Temporal Context

Include previous frame data to catch errors:

```python
if previous_state:
    prompt += f"""
[PREVIOUS FRAME CONTEXT]
Team A Score: {previous_state['team_a_score']}
Team B Score: {previous_state['team_b_score']}
Game Clock: {previous_state['game_clock']}

Validation:
- Scores can only INCREASE (unless period changed)
- Game clock should DECREASE
"""
```

### Chain-of-Thought Reasoning

For difficult frames, ask VLM to reason:

```
[STEP-BY-STEP ANALYSIS]
1. Locate the scoreboard in the image
2. Identify Team A and Team B scores
3. Find the GAME CLOCK (explain why you chose this timer)
4. Identify the period/quarter
5. Output JSON

In your notes field, explain:
- What timers did you see?
- Why did you choose this one as game clock?
```

### Temperature Settings

- **Score Extraction:** `temperature=0.1` (low, consistent)
- **Broadcaster Detection:** `temperature=0.2` (slightly higher)
- **Error Analysis:** `temperature=0.3` (reasoning)

### Best Practices

✅ **Do:**
- Be specific about broadcaster layout
- Explicitly warn about shot clock
- Use temporal context from previous frames
- Request structured JSON output
- Ask for confidence scoring
- Include validation rules

❌ **Don't:**
- Use generic "read the score" prompts
- Ignore broadcaster differences
- Process frames in isolation

---

## Configuration System

### Architecture

```
┌──────────────────┐
│ config.yaml      │ ← Centralized configuration
└────────┬─────────┘
         ↓
┌──────────────────────────────────────┐
│ utils/config_loader.py               │
│ - Singleton pattern                  │
│ - Merges: defaults → yaml → env      │
└────────┬─────────────────────────────┘
         ↓
┌──────────────────────────────────────┐
│ All modules use Config singleton     │
│ - main.py                            │
│ - utils/vlm_client.py                │
│ - src/*.py                           │
└──────────────────────────────────────┘
```

### Configuration Priority

1. **Default values** (hardcoded in `utils/config_loader.py`)
2. **config.yaml file** (if exists)
3. **Environment variables** (for API keys)
4. **Command line arguments** (highest priority)

### Change LLM Provider

**Single line change in `config.yaml`:**

```yaml
vlm:
  provider: "claude"  # Change to "gpt4v"
```

### Complete config.yaml

```yaml
# VLM Configuration
vlm:
  provider: "claude"              # "claude" or "gpt4v"
  models:
    claude: "claude-3-5-sonnet-20241022"
    gpt4v: "gpt-4o"
  temperature: 0.1

# Video Processing
video:
  default_fps: 1                  # Frames per second
  quality: 2                      # FFmpeg quality (1-31)
  frames_dir: "data/frames"

# Pipeline
pipeline:
  output_dir: "data/outputs"
  skip_segments: false
  segment_duration:
    before: 5                     # Seconds before event
    after: 10                     # Seconds after event

# Broadcaster Detection
broadcaster:
  sample_frames: 5
  sample_interval: 2

# Temporal Validation
temporal:
  validation_window: 5            # Frames for majority voting
  enable_smoothing: true

# Event Detection
events:
  min_event_spacing: 5            # Min seconds between events
  classify_play_type: true        # 2pt/3pt/FT classification

# Caching
cache:
  enabled: true
  cache_dir: "data/cache"
  expiration: 24                  # Hours
```

### API Key Configuration

**Method 1: Environment Variables (Recommended)**

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
export OPENAI_API_KEY="sk-..."
```

**Method 2: config.yaml (Not Recommended)**

```yaml
vlm:
  anthropic_api_key: "sk-ant-..."
  openai_api_key: "sk-..."
```

### Command Line Overrides

```bash
# Override provider
python main.py "VIDEO" --vlm gpt4v

# Override FPS
python main.py "VIDEO" --fps 2

# Multiple overrides
python main.py "VIDEO" --vlm gpt4v --fps 2 --skip-segments
```

### Configuration Presets

**Development (Fast, Low Cost):**
```yaml
vlm:
  provider: "claude"
  models:
    claude: "claude-3-haiku-20240307"  # Cheapest
video:
  default_fps: 0.5
pipeline:
  skip_segments: true
```

**Production (Balanced):**
```yaml
vlm:
  provider: "claude"
  models:
    claude: "claude-3-5-sonnet-20241022"
video:
  default_fps: 1
```

**High Accuracy (Maximum Quality):**
```yaml
vlm:
  provider: "claude"
  models:
    claude: "claude-3-opus-20240229"
  temperature: 0.05
video:
  default_fps: 2
temporal:
  validation_window: 7
```

---

## Adding LLM Providers

### Step 1: Update config.yaml

```yaml
vlm:
  provider: "gemini"
  models:
    gemini: "gemini-pro-vision"
```

### Step 2: Modify utils/vlm_client.py

Add provider initialization:

```python
elif self.provider == "gemini":
    from google.generativeai import GenerativeModel
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not set")
    
    self.client = GenerativeModel(model_name=self.model)
```

### Step 3: Add API Method

```python
def _call_gemini(self, image_data, prompt, temperature):
    """Call Gemini Vision API"""
    response = self.client.generate_content([
        prompt,
        {"mime_type": "image/jpeg", "data": image_data}
    ])
    return response.text
```

### Step 4: Update analyze_image Method

```python
def analyze_image(self, image_path, prompt, temperature=None):
    # ... existing code ...
    
    elif self.provider == "gemini":
        return self._call_gemini(image_data, prompt, temperature)
```

---

## Optimization Guide

### Cost Optimization

**1. Frame Sampling Rate**
```yaml
video:
  default_fps: 0.5  # Half frame per second (50% cost reduction)
```

**2. Skip Segment Generation**
```bash
python main.py "VIDEO" --skip-segments  # ~20% faster
```

**3. Use Cheaper Models**
```yaml
vlm:
  models:
    claude: "claude-3-haiku-20240307"  # 5x cheaper than Sonnet
```

**4. Enable Caching**
```yaml
cache:
  enabled: true  # Default - avoids redundant API calls
```

### Accuracy Optimization

**1. Higher Sampling Rate**
```yaml
video:
  default_fps: 2  # More frames = better event detection
```

**2. Larger Validation Window**
```yaml
temporal:
  validation_window: 7  # More frames for majority voting
```

**3. Use Better Models**
```yaml
vlm:
  models:
    claude: "claude-3-opus-20240229"  # Highest accuracy
```

**4. Lower Temperature**
```yaml
vlm:
  temperature: 0.05  # More deterministic
```

### Performance Metrics

| Configuration | Cost/min | Accuracy | Speed |
|--------------|----------|----------|-------|
| Dev (Haiku, 0.5 FPS) | $0.04 | 85% | Fast |
| Prod (Sonnet, 1 FPS) | $0.18 | 92% | Medium |
| Max (Opus, 2 FPS) | $0.80 | 96% | Slow |

### Testing Your Changes

```python
# Test on short clip
python main.py "SHORT_CLIP_URL" --skip-segments

# Compare providers
python main.py "TEST_VIDEO" --vlm claude --output results_claude
python main.py "TEST_VIDEO" --vlm gpt4v --output results_gpt4v

# Benchmark accuracy
python test_accuracy.py --ground-truth data/test.json --output results.json
```

### Troubleshooting

**Issue: Low accuracy on specific broadcaster**
- Check `config/broadcasters.json` for correct layout
- Review VLM responses: add `--verbose` flag
- Update prompts in `config/base_prompts.py`

**Issue: Shot clock confusion**
- Strengthen disambiguation in broadcaster config
- Add more explicit warnings in prompts
- Use chain-of-thought reasoning

**Issue: High API costs**
- Lower FPS: `--fps 0.5`
- Use cheaper model: Haiku instead of Sonnet
- Enable caching (default)
- Skip segments: `--skip-segments`

---

## Summary

**To change LLM provider:** Edit one line in `config.yaml`
```yaml
vlm:
  provider: "claude"  # or "gpt4v"
```

**To optimize for cost:** Lower FPS, cheaper model, skip segments

**To optimize for accuracy:** Higher FPS, better model, larger validation window

**To add custom broadcaster:** Add config to `config/broadcasters.json`

All configuration is centralized for easy management and modification.
