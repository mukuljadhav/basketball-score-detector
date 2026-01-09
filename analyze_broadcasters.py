"""
Analyze broadcaster scoreboards using Claude Vision API
"""
import os
import base64
import json
from pathlib import Path

# Check for anthropic library
try:
    import anthropic
except ImportError:
    print("Installing anthropic library...")
    os.system("pip3 install anthropic")
    import anthropic

def analyze_broadcaster_frame(image_path, broadcaster_name):
    """Analyze a single frame and extract scoreboard details"""
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("ERROR: ANTHROPIC_API_KEY not set. Please set it first:")
        print("export ANTHROPIC_API_KEY='your-key'")
        return None
    
    client = anthropic.Anthropic(api_key=api_key)
    
    # Read and encode image
    with open(image_path, 'rb') as f:
        image_data = base64.standard_b64encode(f.read()).decode('utf-8')
    
    prompt = f"""Analyze this {broadcaster_name} basketball broadcast frame and provide detailed scoreboard information.

Focus on these aspects:

1. SCOREBOARD LOCATION: Where exactly is the scoreboard positioned? (top-left, top-right, top-center, bottom, etc.)

2. LAYOUT STRUCTURE:
   - How are the team names/abbreviations displayed?
   - Where are the scores positioned relative to team names?
   - What is the arrangement? (horizontal, vertical, side-by-side, stacked)

3. GAME CLOCK:
   - Where is the game clock located?
   - What format? (MM:SS, MM:SS.T, etc.)
   - How prominent is it? (size, color, positioning)
   - What distinguishes it from other timers?

4. SHOT CLOCK:
   - Is a shot clock visible?
   - Where is it located?
   - How could it be confused with the game clock?
   - Visual differences from game clock?

5. PERIOD/QUARTER DISPLAY:
   - How is the period/quarter shown?
   - Format? (Q1, 1st, 1H, etc.)
   - Location?

6. COLOR SCHEME & VISUAL IDENTITY:
   - Primary colors used
   - Background style (transparent, solid, gradient)
   - Font style and colors
   - Any logos or branding visible

7. POSSESSION INDICATORS:
   - Are there possession indicators? (arrows, triangles, dots)
   - Where are they located?
   - Could they be confused with scores?

8. POTENTIAL CONFUSION POINTS:
   - What elements could be misread by an AI?
   - Which timers might be confused?
   - Any overlays or graphics that obscure the scoreboard?

Provide your analysis in detailed bullet points for each category above."""

    try:
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=2000,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": image_data
                        }
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }]
        )
        
        return response.content[0].text
    
    except Exception as e:
        print(f"Error analyzing {image_path}: {e}")
        return None

def main():
    analysis_dir = Path("/Users/mukulsingh.jadhav/Documents/Repos/ML/basketball-score-detector/data/broadcaster_analysis")
    
    broadcasters = {
        "Big Ten Network": "btn_frame_010.jpg",
        "Fox Sports": "fox_frame_030.jpg", 
        "ESPN": "espn_frame_030.jpg",
        "CBS Sports": "cbs_frame_015.jpg"
    }
    
    results = {}
    
    for broadcaster, frame_file in broadcasters.items():
        frame_path = analysis_dir / frame_file
        if not frame_path.exists():
            print(f"Frame not found: {frame_path}")
            continue
        
        print(f"\n{'='*60}")
        print(f"Analyzing: {broadcaster}")
        print(f"Frame: {frame_file}")
        print(f"{'='*60}\n")
        
        analysis = analyze_broadcaster_frame(str(frame_path), broadcaster)
        
        if analysis:
            print(analysis)
            results[broadcaster] = analysis
            print("\n")
    
    # Save results
    output_file = analysis_dir / "broadcaster_analysis.json"
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n{'='*60}")
    print(f"Analysis saved to: {output_file}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
