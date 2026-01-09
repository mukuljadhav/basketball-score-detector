import json
import re
from config.base_prompts import get_score_reading_prompt

class ScoreExtractor:
    def __init__(self, vlm_client, broadcast_config):
        self.vlm = vlm_client
        self.config = broadcast_config
        self.score_history = []
    
    def extract_score(self, frame_path, frame_timestamp):
        """Extract score from single frame"""
        
        previous_state = None
        if self.score_history:
            previous_state = self.score_history[-1].copy()
            previous_state['timestamp'] = frame_timestamp - previous_state['timestamp']
        
        prompt = get_score_reading_prompt(self.config, previous_state)
        
        try:
            response = self.vlm.analyze_image(
                image_path=frame_path,
                prompt=prompt,
                temperature=0.1
            )
            
            score_data = self._parse_json_response(response)
            
            if not score_data:
                score_data = {
                    "error": "Failed to parse response",
                    "raw_response": response
                }
        
        except Exception as e:
            score_data = {
                "error": str(e),
                "scoreboard_visible": False,
                "confidence": "low"
            }
        
        score_data['timestamp'] = frame_timestamp
        score_data['frame_path'] = frame_path
        
        self.score_history.append(score_data)
        
        return score_data
    
    def _parse_json_response(self, response):
        """Extract JSON from VLM response"""
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except:
                    pass
            return None
    
    def get_history(self):
        """Get complete score history"""
        return self.score_history
