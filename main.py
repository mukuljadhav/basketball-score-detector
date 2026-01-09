import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.pipeline import BasketballScorePipeline
from utils.config_loader import config

def main():
    parser = argparse.ArgumentParser(description='Basketball Score Detection from Video')
    parser.add_argument('video_url', type=str, help='URL of the basketball game video')
    parser.add_argument('--fps', type=int, default=None, 
                        help=f'Frames per second to extract (default: {config.get("video.default_fps", 1)})')
    parser.add_argument('--vlm', type=str, default=None, choices=['claude', 'gpt4v'], 
                        help=f'VLM provider to use (default: {config.get_vlm_provider()})')
    parser.add_argument('--output', type=str, default=None, 
                        help=f'Output directory (default: {config.get("pipeline.output_dir", "data/outputs")})')
    parser.add_argument('--skip-segments', action='store_true', 
                        help='Skip video segment generation')
    
    args = parser.parse_args()
    
    # Use config defaults if arguments not provided
    vlm_provider = args.vlm or config.get_vlm_provider()
    output_dir = args.output or config.get('pipeline.output_dir', 'data/outputs')
    fps = args.fps or config.get('video.default_fps', 1)
    
    print("\n" + "=" * 60)
    print("CONFIGURATION")
    print("=" * 60)
    print(f"VLM Provider: {vlm_provider}")
    print(f"VLM Model: {config.get_vlm_model(vlm_provider)}")
    print(f"FPS: {fps}")
    print(f"Output Directory: {output_dir}")
    print(f"Skip Segments: {args.skip_segments}")
    print("=" * 60 + "\n")
    
    pipeline = BasketballScorePipeline(
        vlm_provider=vlm_provider,
        output_dir=output_dir
    )
    
    results = pipeline.process_video(
        args.video_url, 
        fps=fps,
        skip_segments=args.skip_segments
    )
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Broadcaster: {results['broadcaster']}")
    print(f"Total Events: {results['total_events']}")
    
    if results['events']:
        print(f"\nScoring Events:")
        for i, event in enumerate(results['events'][:10], 1):
            print(f"  {i}. {event['game_clock']} - {event['scoring_team']} scored {event['points_scored']} points")
            print(f"     Score: {event['score_before']} → {event['score_after']}")
        
        if len(results['events']) > 10:
            print(f"  ... and {len(results['events']) - 10} more events")
    else:
        print("\nNo scoring events detected")
    
    print("=" * 60)

if __name__ == "__main__":
    main()
