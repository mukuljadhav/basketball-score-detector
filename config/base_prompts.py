def get_score_reading_prompt(broadcast_config, previous_state=None):
    """
    Generate broadcaster-specific score reading prompt
    """
    prompt = f"""
You are analyzing a basketball game broadcast from {broadcast_config['name']}.

[BROADCAST LAYOUT]
{broadcast_config['layout_description']}

[CRITICAL - GAME CLOCK IDENTIFICATION]
{chr(10).join('- ' + rule for rule in broadcast_config['game_clock_rules'])}

[WARNING - SHOT CLOCK]
{broadcast_config['shot_clock_warning']}

[PERIOD FORMAT]
Expected format: {broadcast_config['period_format']}

[VISUAL CUES]
{broadcast_config['visual_cues']}
"""

    if broadcast_config.get('possession_indicator'):
        prompt += f"\n[POSSESSION INDICATOR]\n{broadcast_config['possession_indicator']}\n"
    
    if broadcast_config.get('common_issues'):
        prompt += "\n[COMMON MISTAKES TO AVOID]\n"
        prompt += "\n".join(f"- {issue}" for issue in broadcast_config['common_issues'])
    
    if previous_state:
        prompt += f"""

[PREVIOUS FRAME CONTEXT - {previous_state['timestamp']}s ago]
Team A Score: {previous_state.get('team_a_score', 'unknown')}
Team B Score: {previous_state.get('team_b_score', 'unknown')}
Game Clock: {previous_state.get('game_clock', 'unknown')}
Period: {previous_state.get('period', 'unknown')}

Use this context to validate current reading:
- Scores can only INCREASE (unless period changed)
- Game clock should DECREASE
- Period should remain same or advance
"""
    
    prompt += """

[YOUR TASK]
Extract the current game state from this frame.

[STEP-BY-STEP ANALYSIS]
1. Locate the scoreboard in the image
2. Identify Team A (usually left/top) and Team B (usually right/bottom) scores
3. Find the GAME CLOCK (largest timer, MM:SS format, NOT the shot clock)
4. Identify the period/quarter
5. Assess visibility and confidence

[OUTPUT FORMAT - JSON ONLY]
{
  "team_a_score": <integer or null>,
  "team_b_score": <integer or null>,
  "game_clock": "<MM:SS format or null>",
  "period": "<string or null>",
  "scoreboard_visible": <true/false>,
  "confidence": "<high/medium/low>",
  "notes": "<explain any ambiguities, what timers you saw, why you chose specific timer as game clock>"
}

[VALIDATION RULES]
- Scores must be non-negative integers
- Game clock format: "MM:SS" (e.g., "08:42", "15:30")
- If scoreboard obscured/not visible: scoreboard_visible=false
- If you see multiple timers, EXPLAIN in notes why you chose one as game clock
- If uncertain: confidence=low and explain why

Respond with ONLY the JSON object, no additional text.
"""
    
    return prompt


def get_broadcast_detection_prompt():
    """
    Prompt for detecting broadcaster from sample frames
    """
    return """
Analyze this basketball broadcast frame and identify the broadcaster.

[KNOWN BROADCASTERS]
- Fox Sports: Scoreboard top-left, white text on dark background, "1ST HALF/2ND HALF" format
- ESPN: Compact scoreboard top-left, possession triangle indicator, "1ST/2ND/3RD/4TH" format
- Peacock: Centered scoreboard at top, colorful design, "Q1/Q2/Q3/Q4" format
- CBS Sports: Bottom scoreboard, blue accent colors
- Big Ten Network: Red/white theme, scoreboard top-right

[ANALYSIS REQUIRED]
1. Scoreboard position (top-left/top-right/top-center/bottom)
2. Color scheme and visual style
3. Timer format and location
4. Period/quarter display format
5. Any visible broadcaster logos or branding

[OUTPUT - JSON ONLY]
{
  "broadcaster": "<detected_broadcaster or 'unknown'>",
  "confidence": "<high/medium/low>",
  "scoreboard_position": "<position>",
  "visual_characteristics": "<description>",
  "game_clock_location": "<description>",
  "period_format": "<format>",
  "distinguishing_features": "<unique features>"
}

If broadcaster is unknown, provide detailed visual description to create custom config.
"""
