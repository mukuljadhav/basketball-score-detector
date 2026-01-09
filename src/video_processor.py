import subprocess
import os
from pathlib import Path

class VideoProcessor:
    def __init__(self, output_dir="data/frames"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def download_video(self, video_url, output_path="data/video.mp4"):
        """Download video from URL using yt-dlp or direct download"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if "youtube.com" in video_url or "youtu.be" in video_url:
            cmd = [
                "yt-dlp",
                "-f", "best",
                "-o", str(output_path),
                video_url
            ]
            subprocess.run(cmd, check=True)
        else:
            cmd = ["wget", "-O", str(output_path), video_url]
            subprocess.run(cmd, check=True)
        
        return str(output_path)
    
    def extract_frames(self, video_path, fps=1):
        """Extract frames at specified FPS using FFmpeg"""
        output_pattern = str(self.output_dir / "frame_%06d.jpg")
        
        cmd = [
            "ffmpeg",
            "-i", video_path,
            "-vf", f"fps={fps}",
            "-q:v", "2",
            "-y",
            output_pattern
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        
        frames = sorted(self.output_dir.glob("frame_*.jpg"))
        frame_data = []
        
        for idx, frame_path in enumerate(frames):
            timestamp = idx / fps
            frame_data.append({
                "frame_id": idx,
                "timestamp": timestamp,
                "path": str(frame_path)
            })
        
        return frame_data
    
    def cleanup_frames(self):
        """Remove extracted frames to save space"""
        for frame in self.output_dir.glob("frame_*.jpg"):
            frame.unlink()
