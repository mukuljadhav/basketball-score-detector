import hashlib
import json
from pathlib import Path

class FrameCache:
    """Cache VLM responses to avoid redundant API calls"""
    
    def __init__(self, cache_dir="data/.cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.cache_file = self.cache_dir / "vlm_cache.json"
        self.cache = self._load_cache()
    
    def _load_cache(self):
        """Load cache from disk"""
        if self.cache_file.exists():
            with open(self.cache_file, 'r') as f:
                return json.load(f)
        return {}
    
    def _save_cache(self):
        """Save cache to disk"""
        with open(self.cache_file, 'w') as f:
            json.dump(self.cache, f, indent=2)
    
    def _hash_key(self, image_path, prompt):
        """Generate cache key from image and prompt"""
        with open(image_path, 'rb') as f:
            image_hash = hashlib.md5(f.read()).hexdigest()
        prompt_hash = hashlib.md5(prompt.encode()).hexdigest()
        return f"{image_hash}_{prompt_hash}"
    
    def get(self, image_path, prompt):
        """Get cached response if available"""
        key = self._hash_key(image_path, prompt)
        return self.cache.get(key)
    
    def set(self, image_path, prompt, response):
        """Cache a response"""
        key = self._hash_key(image_path, prompt)
        self.cache[key] = response
        self._save_cache()
    
    def clear(self):
        """Clear all cache"""
        self.cache = {}
        self._save_cache()
