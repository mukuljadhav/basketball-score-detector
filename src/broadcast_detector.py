from config.base_prompts import get_broadcast_detection_prompt
import json
import re

class BroadcastDetector:
    def __init__(self, vlm_client):
        self.vlm = vlm_client
        self.detection_prompt = get_broadcast_detection_prompt()
    
    def detect_broadcaster(self, sample_frames):
        """
        Detect broadcaster from multiple sample frames
        sample_frames: List of 3-5 frame paths from different game moments
        """
        detections = []
        
        for frame_path in sample_frames[:5]:
            try:
                response = self.vlm.analyze_image(
                    image_path=frame_path,
                    prompt=self.detection_prompt
                )
                
                detection = self._parse_json_response(response)
                if detection:
                    detections.append(detection)
            except Exception as e:
                print(f"Warning: Failed to detect broadcaster from {frame_path}: {e}")
                continue
        
        if not detections:
            return {
                "broadcaster": "unknown",
                "profile": {"confidence": "low"}
            }
        
        broadcasters = [d.get('broadcaster', 'unknown') for d in detections]
        detected = max(set(broadcasters), key=broadcasters.count)
        
        broadcast_profile = max(detections, key=lambda x: len(x.get('visual_characteristics', '')))
        
        return {
            "broadcaster": detected,
            "profile": broadcast_profile
        }
    
    def _parse_json_response(self, response):
        """Extract JSON from VLM response"""
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return None
