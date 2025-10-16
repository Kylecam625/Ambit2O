"""Audio visualization utilities for waveform display."""

import logging
import numpy as np

logger = logging.getLogger(__name__)


class AudioVisualizer:
    """Visualizer for audio waveforms."""
    
    def __init__(self, sample_rate=16000, chunk_size=512):
        """
        Initialize audio visualizer.
        
        Args:
            sample_rate: Audio sample rate
            chunk_size: Size of audio chunks
        """
        self.sample_rate = sample_rate
        self.chunk_size = chunk_size
        self.buffer_size = 50
        self.audio_buffer = []
    
    def add_audio_chunk(self, audio_data: np.ndarray):
        """
        Add audio chunk to buffer.
        
        Args:
            audio_data: Audio data as numpy array
        """
        # Normalize audio data
        if audio_data.dtype != np.float32:
            audio_data = audio_data.astype(np.float32)
        
        if audio_data.max() > 1.0:
            audio_data = audio_data / 32768.0
        
        # Add to buffer
        self.audio_buffer.append(audio_data)
        
        # Keep buffer size limited
        if len(self.audio_buffer) > self.buffer_size:
            self.audio_buffer.pop(0)
    
    def get_waveform_data(self, num_points=50) -> list:
        """
        Get waveform data for visualization.
        
        Args:
            num_points: Number of points to return
            
        Returns:
            List of amplitude values (-1 to 1)
        """
        if not self.audio_buffer:
            return [0.0] * num_points
        
        # Concatenate buffer
        audio_data = np.concatenate(self.audio_buffer)
        
        # Downsample to num_points
        if len(audio_data) < num_points:
            # Pad with zeros
            audio_data = np.pad(audio_data, (0, num_points - len(audio_data)))
        else:
            # Downsample by averaging
            chunk_size = len(audio_data) // num_points
            downsampled = []
            for i in range(num_points):
                start = i * chunk_size
                end = start + chunk_size
                if end <= len(audio_data):
                    downsampled.append(np.mean(audio_data[start:end]))
                else:
                    downsampled.append(0.0)
            audio_data = np.array(downsampled)
        
        return audio_data.tolist()
    
    def get_rms_level(self) -> float:
        """
        Get RMS (root mean square) level of audio.
        
        Returns:
            RMS level (0 to 1)
        """
        if not self.audio_buffer:
            return 0.0
        
        audio_data = np.concatenate(self.audio_buffer)
        rms = np.sqrt(np.mean(audio_data ** 2))
        
        return float(rms)
    
    def clear_buffer(self):
        """Clear audio buffer."""
        self.audio_buffer = []


# Global visualizer instance
audio_visualizer = AudioVisualizer()

