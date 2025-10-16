"""Function tool definitions for AI function calling."""

import logging
from typing import Dict, List

logger = logging.getLogger(__name__)


def get_function_tools() -> List[Dict]:
    """
    Get all function tools available to the AI.
    
    Returns:
        List of function tool definitions
    """
    return [
        {
            "type": "function",
            "name": "make_image",
            "strict": True,
            "description": "Generate an image from a detailed text prompt. Use this when the user asks to create, generate, or see an image.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "Detailed description of the image to generate, including style, colors, composition, and mood"
                    }
                },
                "required": ["prompt"],
                "additionalProperties": False
            }
        },
        {
            "type": "function",
            "name": "make_song",
            "strict": True,
            "description": "Generate a complete music track with optional lyrics. Use when user asks for music, a song, or background audio.",
            "parameters": {
                "type": "object",
                "properties": {
                    "prompt": {
                        "type": "string",
                        "description": "Description of the music including genre, mood, instruments, tempo, and style. Can include lyric suggestions."
                    },
                    "duration": {
                        "type": ["integer", "null"],
                        "description": "Duration in seconds (10-300). Leave null for auto-determined length."
                    }
                },
                "required": ["prompt", "duration"],
                "additionalProperties": False
            }
        },
        {
            "type": "function",
            "name": "speak_expressive",
            "strict": True,
            "description": "Speak with expressive emotions and vocal styles using audio tags. Use for dramatic, emotional, or stylized speech.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Text to speak with expressive delivery"
                    },
                    "emotion": {
                        "type": ["string", "null"],
                        "description": "Emotion or style: excited, whispering, laughing, sad, curious, sarcastic, etc."
                    }
                },
                "required": ["text", "emotion"],
                "additionalProperties": False
            }
        }
    ]


def format_function_call(function_name: str, arguments: Dict) -> str:
    """
    Format function call for logging.
    
    Args:
        function_name: Name of the function
        arguments: Function arguments
        
    Returns:
        Formatted string
    """
    return f"{function_name}({', '.join([f'{k}={v}' for k, v in arguments.items()])})"

