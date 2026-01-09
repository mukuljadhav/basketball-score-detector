import subprocess
from pathlib import Path

class SegmentGenerator:
    def __init__(self, output_dir="data/outputs/segments"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_segments(self, video_path, events, buffer_seconds=5):
        """
        Generate video segments around scoring events
        buffer_seconds: seconds before/after event to include
        """
        segments = []
        
        for idx, event in enumerate(events):
            start_time = max(0, event['timestamp'] - buffer_seconds)
            end_time = event['timestamp'] + buffer_seconds
            duration = end_time - start_time
            
            output_file = self.output_dir / f"segment_{idx:03d}_{event['scoring_team']}_{event['points_scored']}pts.mp4"
            
            cmd = [
                "ffmpeg",
                "-i", video_path,
                "-ss", str(start_time),
                "-t", str(duration),
                "-c", "copy",
                "-y",
                str(output_file)
            ]
            
            try:
                subprocess.run(cmd, check=True, capture_output=True)
                
                segments.append({
                    'segment_file': str(output_file),
                    'event': event,
                    'start_time': start_time,
                    'end_time': end_time
                })
            except subprocess.CalledProcessError as e:
                print(f"Warning: Failed to create segment {idx}: {e}")
                continue
        
        return segments
    
    def cleanup_segments(self):
        """Remove all generated segments"""
        for segment in self.output_dir.glob("segment_*.mp4"):
            segment.unlink()
