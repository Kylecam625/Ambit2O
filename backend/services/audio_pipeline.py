"""Complete audio pipeline for wake word, VAD, and transcription."""

import logging
import threading
import queue
import time
import wave
import io
import numpy as np
import sounddevice as sd
from typing import Callable, Optional
from backend.services.audio_service import audio_service
from backend.config import config

logger = logging.getLogger(__name__)


class AudioPipeline:
    """Manages complete audio pipeline from microphone to transcription."""
    
    def __init__(self):
        """Initialize audio pipeline."""
        self.is_running = False
        self.is_recording = False
        self.audio_queue = queue.Queue()
        self.recording_buffer = []
        
        # Callbacks
        self.wake_word_callback = None
        self.transcription_callback = None
        self.vad_callback = None
        
        # Audio settings
        self.sample_rate = config.SAMPLE_RATE
        self.chunk_size = 512  # Samples per chunk (required by SileroVAD at 16kHz)
        self.channels = 1
        
        # State
        self.speech_detected = False
        self.silence_duration = 0
        self.max_silence_duration = 0.8  # seconds of silence before stopping (reduced for faster response)
        
        # Threads
        self.stream_thread = None
        self.processing_thread = None
        
        logger.info("Audio pipeline initialized")
    
    def start(self):
        """Start the audio pipeline."""
        if self.is_running:
            logger.warning("Audio pipeline already running")
            return
        
        self.is_running = True
        
        # Start audio stream thread
        self.stream_thread = threading.Thread(target=self._audio_stream_loop, daemon=True)
        self.stream_thread.start()
        
        # Start processing thread
        self.processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.processing_thread.start()
        
        logger.info("Audio pipeline started")
    
    def stop(self):
        """Stop the audio pipeline."""
        self.is_running = False
        self.is_recording = False
        
        if self.stream_thread:
            self.stream_thread.join(timeout=2)
        if self.processing_thread:
            self.processing_thread.join(timeout=2)
        
        logger.info("Audio pipeline stopped")
    
    def start_recording(self):
        """Start recording audio for transcription."""
        if self.is_recording:
            logger.warning("Already recording")
            return
        
        self.is_recording = True
        self.recording_buffer = []
        self.speech_detected = False
        self.silence_duration = 0
        logger.info("Started recording")
    
    def stop_recording(self):
        """Stop recording and transcribe."""
        if not self.is_recording:
            return
        
        self.is_recording = False
        
        # Transcribe the recording in background thread
        if self.recording_buffer:
            threading.Thread(target=self._transcribe_recording, daemon=True).start()
        else:
            logger.warning("Stop recording called but buffer is empty")
        
        logger.info("Stopped recording")
    
    def _audio_stream_loop(self):
        """Continuously stream audio from microphone."""
        try:
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=np.int16,
                blocksize=self.chunk_size,
                callback=self._audio_callback
            ):
                logger.info(f"Audio stream started: {self.sample_rate}Hz, {self.channels}ch")
                while self.is_running:
                    time.sleep(0.1)
        except Exception as e:
            logger.error(f"Audio stream error: {e}")
            self.is_running = False
    
    def _audio_callback(self, indata, frames, time_info, status):
        """Callback for audio stream."""
        if status:
            logger.warning(f"Audio status: {status}")
        
        # Copy audio data
        audio_chunk = indata.copy()
        
        # Add to queue for processing
        try:
            self.audio_queue.put_nowait(audio_chunk)
        except queue.Full:
            pass  # Drop frame if queue is full
    
    def _processing_loop(self):
        """Process audio chunks for wake word, VAD, and recording."""
        chunk_duration = self.chunk_size / self.sample_rate
        
        while self.is_running:
            try:
                # Get audio chunk with timeout
                audio_chunk = self.audio_queue.get(timeout=0.5)
                
                # Convert to correct format
                audio_int16 = audio_chunk.flatten().astype(np.int16)
                audio_float32 = audio_int16.astype(np.float32) / 32768.0
                
                # Check for wake word if not recording
                if not self.is_recording and audio_service.wakeword_model:
                    if audio_service.detect_wake_word(audio_int16):
                        logger.info("Wake word detected!")
                        if self.wake_word_callback:
                            self.wake_word_callback()
                        # Auto-start recording
                        self.start_recording()
                
                # If recording, check VAD and capture audio
                if self.is_recording:
                    # Add to recording buffer
                    self.recording_buffer.append(audio_int16)
                    
                    # Check VAD
                    if audio_service.vad_model:
                        speech_active = audio_service.detect_voice_activity(audio_float32)
                        
                        if speech_active:
                            self.speech_detected = True
                            self.silence_duration = 0
                            if self.vad_callback:
                                self.vad_callback(True)
                        else:
                            # Count silence after speech has been detected
                            if self.speech_detected:
                                self.silence_duration += chunk_duration
                                if self.vad_callback:
                                    self.vad_callback(False)
                                
                                # Stop recording after extended silence
                                if self.silence_duration >= self.max_silence_duration:
                                    logger.info("Silence detected, stopping recording")
                                    self.stop_recording()
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Processing loop error: {e}")
    
    def _transcribe_recording(self):
        """Transcribe recorded audio."""
        try:
            if not self.recording_buffer:
                logger.warning("No audio to transcribe - buffer empty")
                # Still call callback with empty string to reset UI
                if self.transcription_callback:
                    self.transcription_callback("")
                return
            
            # Concatenate all audio chunks
            audio_data = np.concatenate(self.recording_buffer)
            
            # Check if we have enough audio (at least 0.5 seconds)
            duration = len(audio_data) / self.sample_rate
            if duration < 0.5:
                logger.warning(f"Audio too short: {duration:.2f}s")
                # Reset UI
                if self.transcription_callback:
                    self.transcription_callback("")
                return
            
            # Convert to WAV bytes
            wav_bytes = self._to_wav_bytes(audio_data)
            
            # Transcribe using audio service
            logger.info(f"Transcribing {duration:.1f}s of audio...")
            transcript = audio_service.transcribe_audio(wav_bytes)
            
            if transcript and transcript.strip():
                logger.info(f"Transcript: '{transcript}'")
                if self.transcription_callback:
                    self.transcription_callback(transcript.strip())
                else:
                    logger.error("No transcription callback set!")
            else:
                logger.warning("Transcription returned empty or whitespace")
                # Still notify callback to reset UI
                if self.transcription_callback:
                    self.transcription_callback("")
                
        except Exception as e:
            logger.error(f"Transcription error: {e}", exc_info=True)
            # Notify callback to reset UI even on error
            if self.transcription_callback:
                self.transcription_callback("")
    
    def _to_wav_bytes(self, audio_data: np.ndarray) -> bytes:
        """Convert numpy audio to WAV bytes."""
        wav_buffer = io.BytesIO()
        
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(self.channels)
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(self.sample_rate)
            wav_file.writeframes(audio_data.tobytes())
        
        return wav_buffer.getvalue()
    
    def set_wake_word_callback(self, callback: Callable):
        """Set callback for wake word detection."""
        self.wake_word_callback = callback
    
    def set_transcription_callback(self, callback: Callable[[str], None]):
        """Set callback for transcription results."""
        self.transcription_callback = callback
    
    def set_vad_callback(self, callback: Callable[[bool], None]):
        """Set callback for VAD updates."""
        self.vad_callback = callback


# Global audio pipeline instance
audio_pipeline = AudioPipeline()

