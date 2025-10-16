"""Audio service for STT, TTS, VAD, and wake word detection."""

import logging
import queue
import threading
import numpy as np
import sounddevice as sd
import torch
from io import BytesIO
from openai import OpenAI
from elevenlabs.client import ElevenLabs
from elevenlabs import stream as elevenlabs_stream
from backend.config import config

logger = logging.getLogger(__name__)


class AudioService:
    """Manages all audio-related functionality."""
    
    def __init__(self):
        """Initialize audio service."""
        self.openai_client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.elevenlabs_client = ElevenLabs(api_key=config.ELEVENLABS_API_KEY)
        
        # Audio settings
        self.sample_rate = config.SAMPLE_RATE
        self.chunk_size = config.CHUNK_SIZE
        
        # State management
        self.is_listening = False
        self.is_muted = False
        self.audio_queue = queue.Queue()
        self.vad_model = None
        self.wakeword_model = None
        
        # Callbacks
        self.wake_word_callback = None
        self.speech_detected_callback = None
        
        # Initialize VAD
        self._initialize_vad()
        
        logger.info("Audio service initialized")
    
    def _initialize_vad(self):
        """Initialize Silero VAD model."""
        try:
            model, utils = torch.hub.load(
                repo_or_dir='snakers4/silero-vad',
                model='silero_vad',
                force_reload=False,
                onnx=False
            )
            self.vad_model = model
            logger.info("VAD model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load VAD model: {e}")
            self.vad_model = None
    
    def initialize_wake_word(self, model_path: str = None):
        """
        Initialize wake word detection with custom "Hey Ambit" model.
        
        Args:
            model_path: Path to custom wake word model (defaults to config path)
        """
        try:
            from openwakeword.model import Model as WakeWordModel
            import os
            
            # Use provided path or default to config
            if not model_path:
                model_path = config.WAKEWORD_MODEL_PATH
            
            # Verify model file exists
            if not os.path.exists(model_path):
                logger.error(f"Wake word model not found at: {model_path}")
                logger.info("Falling back to default OpenWakeWord models")
                self.wakeword_model = WakeWordModel()
            else:
                # Load custom "Hey Ambit" model
                self.wakeword_model = WakeWordModel(wakeword_models=[model_path])
                logger.info(f"Loaded custom wake word model from: {model_path}")
            
            logger.info("Wake word detection ready for 'Hey Ambit'")
            
        except ImportError:
            logger.error("OpenWakeWord not installed. Install with: pip install openwakeword")
            self.wakeword_model = None
        except Exception as e:
            logger.error(f"Failed to initialize wake word model: {e}")
            self.wakeword_model = None
    
    def detect_voice_activity(self, audio_chunk: np.ndarray) -> bool:
        """
        Detect voice activity in audio chunk.
        
        Args:
            audio_chunk: Audio data as numpy array
            
        Returns:
            True if speech detected
        """
        if self.vad_model is None:
            return False
        
        try:
            # Ensure audio is in correct format
            if audio_chunk.dtype != np.float32:
                audio_chunk = audio_chunk.astype(np.float32)
            
            # Normalize if needed
            if audio_chunk.max() > 1.0:
                audio_chunk = audio_chunk / 32768.0
            
            # Convert to tensor
            audio_tensor = torch.from_numpy(audio_chunk)
            
            # Get VAD probability
            speech_prob = self.vad_model(audio_tensor, self.sample_rate).item()
            
            # Return True if probability > 0.5
            return speech_prob > 0.5
            
        except Exception as e:
            logger.error(f"Error in VAD: {e}")
            return False
    
    def detect_wake_word(self, audio_chunk: np.ndarray) -> bool:
        """
        Detect "Hey Ambit" wake word in audio chunk.
        
        Args:
            audio_chunk: Audio data as numpy array
            
        Returns:
            True if wake word detected
        """
        if self.wakeword_model is None:
            return False
        
        try:
            # Ensure audio is in correct format for OpenWakeWord
            if audio_chunk.dtype != np.int16:
                audio_chunk = (audio_chunk * 32767).astype(np.int16)
            
            # Get predictions from custom model
            predictions = self.wakeword_model.predict(audio_chunk)
            
            # Check for "Hey Ambit" detection (threshold from config)
            for key, value in predictions.items():
                if value > config.WAKEWORD_THRESHOLD:
                    logger.info(f"Wake word 'Hey Ambit' detected: {key} (confidence: {value:.2f})")
                    
                    # Trigger callback if set
                    if self.wake_word_callback:
                        self.wake_word_callback()
                    
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error in wake word detection: {e}")
            return False
    
    def transcribe_audio(self, audio_data: bytes) -> str:
        """
        Transcribe audio using OpenAI STT.
        
        Args:
            audio_data: Audio data as bytes (WAV or MP3)
            
        Returns:
            Transcribed text
        """
        try:
            if not audio_data:
                logger.error("No audio data provided for transcription")
                return ""
            
            logger.info(f"Sending {len(audio_data)} bytes to OpenAI for transcription...")
            
            # Create a file-like object from bytes
            audio_file = BytesIO(audio_data)
            audio_file.name = "audio.wav"
            
            # Call OpenAI transcription API
            transcript = self.openai_client.audio.transcriptions.create(
                model=config.OPENAI_STT_MODEL,
                file=audio_file,
                response_format="text"
            )
            
            # Handle response (could be string or object)
            if isinstance(transcript, str):
                result = transcript.strip()
            else:
                result = str(transcript).strip()
            
            logger.info(f"Transcription result: '{result}'")
            return result
            
        except Exception as e:
            logger.error(f"Transcription error: {e}", exc_info=True)
            return ""
    
    def text_to_speech(self, text: str, stream_output: bool = True) -> bytes:
        """
        Convert text to speech using ElevenLabs Flash v2.5 with immediate streaming.
        
        Args:
            text: Text to convert
            stream_output: Whether to stream audio or return all at once
            
        Returns:
            Audio data as bytes (if not streaming)
        """
        try:
            logger.info(f"TTS: Speaking with {config.ELEVENLABS_TTS_MODEL} (voice: {config.ELEVENLABS_VOICE_ID[:8]}...): {text[:50]}...")
            
            if stream_output:
                # Stream audio directly to speakers with minimal latency
                # ElevenLabs Flash v2.5 starts generating immediately
                audio_generator = self.elevenlabs_client.text_to_speech.convert(
                    text=text,
                    voice_id=config.ELEVENLABS_VOICE_ID,
                    model_id=config.ELEVENLABS_TTS_MODEL,
                    output_format="mp3_22050_32"  # Lower quality for faster streaming
                )
                
                # Stream immediately - mpv starts playing as soon as first chunk arrives
                logger.info("Starting audio stream playback (low latency mode)...")
                elevenlabs_stream(audio_generator)
                logger.info("TTS playback complete")
                return None
            else:
                # Get all audio at once (non-streaming mode)
                audio_generator = self.elevenlabs_client.text_to_speech.convert(
                    text=text,
                    voice_id=config.ELEVENLABS_VOICE_ID,
                    model_id=config.ELEVENLABS_TTS_MODEL
                )
                
                # Collect all chunks
                audio_data = b"".join(audio_generator)
                return audio_data
                
        except Exception as e:
            logger.error(f"TTS error: {e}", exc_info=True)
            return None
    
    def expressive_speech(self, text: str, emotion: str = None) -> bytes:
        """
        Generate expressive speech using ElevenLabs v3 with audio tags.
        
        Args:
            text: Text to convert (can include [emotion] tags)
            emotion: Optional emotion to prepend
            
        Returns:
            Audio data as bytes
        """
        try:
            # Prepend emotion tag if provided
            if emotion and not text.strip().startswith("["):
                text = f"[{emotion}] {text}"
            
            # Use eleven_v3 model for expressive speech
            audio_generator = self.elevenlabs_client.text_to_speech.convert(
                text=text,
                voice_id="eleven_v3",
                model_id="eleven_multilingual_v2"
            )
            
            audio_data = b"".join(audio_generator)
            return audio_data
            
        except Exception as e:
            logger.error(f"Expressive TTS error: {e}")
            return None
    
    def start_listening(self):
        """Start continuous audio listening."""
        self.is_listening = True
        logger.info("Started listening")
    
    def stop_listening(self):
        """Stop continuous audio listening."""
        self.is_listening = False
        logger.info("Stopped listening")
    
    def toggle_mute(self):
        """Toggle mute state."""
        self.is_muted = not self.is_muted
        logger.info(f"Mute: {self.is_muted}")
        return self.is_muted
    
    def set_wake_word_callback(self, callback):
        """Set callback for wake word detection."""
        self.wake_word_callback = callback
    
    def set_speech_detected_callback(self, callback):
        """Set callback for speech detection."""
        self.speech_detected_callback = callback


# Global audio service instance
audio_service = AudioService()

