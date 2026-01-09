import os
import base64
import json
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from utils.config_loader import config
except ImportError:
    config = None

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

class VLMClient:
    def __init__(self, provider=None, model=None):
        """
        Initialize VLM client using configuration
        provider: "claude", "gpt4v" (optional - reads from config if not provided)
        model: specific model name (optional - uses default from config)
        """
        # Use config if available and provider not specified
        if config:
            self.provider = provider or config.get_vlm_provider()
        else:
            self.provider = provider or "claude"
        
        if self.provider == "claude":
            if Anthropic is None:
                raise ImportError("anthropic package not installed. Run: pip install anthropic")
            
            api_key = self._get_api_key("claude")
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not set in config or environment")
            self.client = Anthropic(api_key=api_key)
            self.model = model or self._get_model("claude") or "claude-3-5-sonnet-20241022"
            
        elif self.provider == "gpt4v":
            if OpenAI is None:
                raise ImportError("openai package not installed. Run: pip install openai")
            
            api_key = self._get_api_key("gpt4v")
            if not api_key:
                raise ValueError("OPENAI_API_KEY not set in config or environment")
            self.client = OpenAI(api_key=api_key)
            self.model = model or self._get_model("gpt4v") or "gpt-4o"
            
        else:
            raise ValueError(f"Unsupported provider: {self.provider}. Use 'claude' or 'gpt4v'")
        
        # Get temperature from config or use default
        if config:
            self.default_temperature = config.get_vlm_temperature()
        else:
            self.default_temperature = 0.1
    
    def _get_api_key(self, provider):
        """Get API key from config or environment"""
        if config:
            key = config.get_api_key(provider)
            if key:
                return key
        
        # Fallback to environment
        if provider == "claude":
            return os.getenv("ANTHROPIC_API_KEY")
        elif provider == "gpt4v":
            return os.getenv("OPENAI_API_KEY")
        return None
    
    def _get_model(self, provider):
        """Get model from config"""
        if config:
            return config.get_vlm_model(provider)
        return None
    
    def analyze_image(self, image_path, prompt, temperature=None):
        """Send image + prompt to VLM and get response"""
        
        if temperature is None:
            temperature = self.default_temperature
        
        with open(image_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode()
        
        if self.provider == "claude":
            return self._call_claude(image_data, prompt, temperature)
        elif self.provider == "gpt4v":
            return self._call_gpt4v(image_data, prompt, temperature)
    
    def _call_claude(self, image_data, prompt, temperature):
        """Call Claude Vision API"""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            temperature=temperature,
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
    
    def _call_gpt4v(self, image_data, prompt, temperature):
        """Call GPT-4 Vision API"""
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=temperature,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_data}"
                        }
                    }
                ]
            }]
        )
        
        return response.choices[0].message.content
