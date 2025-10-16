"""Configuration management for Ambit 2.0."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration."""
    
    # Base paths
    BASE_DIR = Path(__file__).parent.parent
    DATA_DIR = BASE_DIR / "data"
    USER_DATA_DIR = DATA_DIR / "users"
    MODELS_DIR = DATA_DIR / "models"
    WAKEWORD_MODELS_DIR = BASE_DIR / "wakewordmodels"
    
    # Ensure directories exist
    DATA_DIR.mkdir(exist_ok=True)
    USER_DATA_DIR.mkdir(exist_ok=True)
    MODELS_DIR.mkdir(exist_ok=True)
    WAKEWORD_MODELS_DIR.mkdir(exist_ok=True)
    
    # API Keys
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
    
    # Model Configuration
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5-mini")
    OPENAI_STT_MODEL = os.getenv("OPENAI_STT_MODEL", "gpt-4o-transcribe")
    OPENAI_IMAGE_MODEL = os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1-mini")
    # ElevenLabs voice ID - custom voice
    ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "2lhmjrlu283qZgy0uwtA")
    ELEVENLABS_TTS_MODEL = os.getenv("ELEVENLABS_TTS_MODEL", "eleven_flash_v2_5")
    
    # Application Settings
    PROFILE_TIMEOUT = int(os.getenv("PROFILE_TIMEOUT", 60))
    MAX_CONTEXT_TOKENS = int(os.getenv("MAX_CONTEXT_TOKENS", 100000))
    FACT_EXTRACTION_INTERVAL = int(os.getenv("FACT_EXTRACTION_INTERVAL", 10))
    
    # Database
    DATABASE_PATH = str(DATA_DIR / "ambit.db")
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{DATABASE_PATH}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Audio Settings
    SAMPLE_RATE = int(os.getenv("SAMPLE_RATE", 16000))
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 512))
    
    # Flask Configuration
    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    FLASK_PORT = int(os.getenv("FLASK_PORT", 5000))
    FLASK_DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    
    # Face Recognition Settings
    FACE_RECOGNITION_THRESHOLD = 0.6
    FACE_DETECTION_BACKEND = "opencv"
    
    # Wake Word Settings
    # Use ONNX model on macOS (tflite-runtime not available)
    WAKEWORD_MODEL_PATH = str(WAKEWORD_MODELS_DIR / "hey_ambit.onnx")
    WAKEWORD_THRESHOLD = 0.5  # Confidence threshold for detection
    
    @classmethod
    def validate(cls):
        """Validate required configuration."""
        errors = []
        
        if not cls.OPENAI_API_KEY:
            errors.append("OPENAI_API_KEY is not set")
        if not cls.ELEVENLABS_API_KEY:
            errors.append("ELEVENLABS_API_KEY is not set")
        
        if errors:
            raise ValueError(f"Configuration errors: {', '.join(errors)}")
        
        return True


# Create config instance
config = Config()

