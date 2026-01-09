import json
from pathlib import Path
from src.video_processor import VideoProcessor
from src.broadcast_detector import BroadcastDetector
from src.score_extractor import ScoreExtractor
from src.temporal_validator import TemporalValidator
from src.event_detector import EventDetector
from src.segment_generator import SegmentGenerator
from utils.vlm_client import VLMClient

class BasketballScorePipeline:
    def __init__(self, vlm_provider="claude", output_dir="data/outputs"):
        self.vlm = VLMClient(provider=vlm_provider)
        self.video_processor = VideoProcessor()
        self.broadcast_detector = BroadcastDetector(self.vlm)
        self.temporal_validator = TemporalValidator()
        self.event_detector = EventDetector()
        self.segment_generator = SegmentGenerator()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def process_video(self, video_url, fps=1, skip_segments=False):
        """
        Main pipeline: Process video from URL to segments
        """
        print("=" * 60)
        print("BASKETBALL SCORE DETECTION PIPELINE")
        print("=" * 60)
        
        print("\n[1/7] Downloading video...")
        video_path = self.video_processor.download_video(video_url)
        print(f"✓ Video downloaded: {video_path}")
        
        print(f"\n[2/7] Extracting frames at {fps} FPS...")
        frames = self.video_processor.extract_frames(video_path, fps=fps)
        print(f"✓ Extracted {len(frames)} frames")
        
        print("\n[3/7] Detecting broadcaster...")
        sample_frames = [f['path'] for f in frames[10:20:2]]
        broadcast_info = self.broadcast_detector.detect_broadcaster(sample_frames)
        broadcaster = broadcast_info['broadcaster']
        print(f"✓ Detected broadcaster: {broadcaster}")
        
        broadcast_config = self._load_broadcast_config(broadcaster)
        
        print(f"\n[4/7] Extracting scores from {len(frames)} frames...")
        score_extractor = ScoreExtractor(self.vlm, broadcast_config)
        
        scores = []
        for i, frame in enumerate(frames):
            if i % 10 == 0:
                print(f"  Processing frame {i+1}/{len(frames)}...")
            
            score_data = score_extractor.extract_score(
                frame['path'],
                frame['timestamp']
            )
            scores.append(score_data)
        
        print(f"✓ Extracted scores from all frames")
        
        print("\n[5/7] Validating and smoothing score timeline...")
        validated_scores = self.temporal_validator.validate_and_smooth(scores)
        print(f"✓ Score timeline validated")
        
        print("\n[6/7] Detecting scoring events...")
        events = self.event_detector.detect_events(validated_scores)
        print(f"✓ Detected {len(events)} scoring events")
        
        segments = []
        if not skip_segments and events:
            print("\n[7/7] Generating video segments...")
            segments = self.segment_generator.generate_segments(video_path, events)
            print(f"✓ Generated {len(segments)} video segments")
        else:
            print("\n[7/7] Skipping segment generation")
        
        results = {
            'video_url': video_url,
            'broadcaster': broadcaster,
            'total_frames': len(frames),
            'total_events': len(events),
            'events': events,
            'segments': segments,
            'score_timeline': validated_scores
        }
        
        output_file = self.output_dir / "results.json"
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✓ Results saved to: {output_file}")
        print("=" * 60)
        print("PIPELINE COMPLETE")
        print("=" * 60)
        
        return results
    
    def _load_broadcast_config(self, broadcaster):
        """Load broadcaster-specific configuration"""
        config_path = Path(__file__).parent.parent / 'config' / 'broadcasters.json'
        with open(config_path, 'r') as f:
            configs = json.load(f)
        
        return configs.get(broadcaster, configs['unknown'])
