import os
import yaml
from pathlib import Path
from typing import Dict, Any

class Config:
    """Global configuration singleton"""
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
            cls._instance._load_config()
        return cls._instance
    
    def _load_config(self):
        """Load configuration from config.yaml"""
        config_path = Path(__file__).parent.parent / 'config.yaml'
        
        if config_path.exists():
            with open(config_path, 'r') as f:
                self._config = yaml.safe_load(f)
        else:
            # Default configuration if file doesn't exist
            self._config = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            'vlm': {
                'provider': 'claude',
                'models': {
                    'claude': 'claude-3-5-sonnet-20241022',
                    'gpt4v': 'gpt-4o'
                },
                'temperature': 0.1
            },
            'video': {
                'default_fps': 1,
                'quality': 2,
                'frames_dir': 'data/frames'
            },
            'pipeline': {
                'output_dir': 'data/outputs',
                'skip_segments': False,
                'segment_duration': {
                    'before': 5,
                    'after': 10
                }
            },
            'broadcaster': {
                'sample_frames': 5,
                'sample_interval': 2
            },
            'temporal': {
                'validation_window': 5,
                'enable_smoothing': True
            },
            'events': {
                'min_event_spacing': 5,
                'classify_play_type': True
            },
            'cache': {
                'enabled': True,
                'cache_dir': 'data/cache',
                'expiration': 24
            }
        }
    
    def get(self, key_path: str, default=None):
        """
        Get configuration value using dot notation
        Example: config.get('vlm.provider') returns 'claude'
        """
        keys = key_path.split('.')
        value = self._config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        
        return value
    
    def get_vlm_provider(self):
        """Get VLM provider name"""
        return self.get('vlm.provider', 'claude')
    
    def get_vlm_model(self, provider=None):
        """Get VLM model for specified provider"""
        if provider is None:
            provider = self.get_vlm_provider()
        return self.get(f'vlm.models.{provider}')
    
    def get_vlm_temperature(self):
        """Get VLM temperature setting"""
        return self.get('vlm.temperature', 0.1)
    
    def get_api_key(self, provider: str):
        """Get API key from config or environment"""
        # First try config file
        config_key = self.get(f'vlm.{provider}_api_key')
        if config_key:
            return config_key
        
        # Fall back to environment variables
        if provider == 'claude':
            return os.getenv('ANTHROPIC_API_KEY')
        elif provider == 'gpt4v':
            return os.getenv('OPENAI_API_KEY')
        
        return None
    
    def get_all(self) -> Dict[str, Any]:
        """Get entire configuration"""
        if self._config:
            return self._config.copy()
        return {}

# Global config instance
config = Config()
