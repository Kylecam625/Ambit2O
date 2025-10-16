"""File and asset management service."""

import os
import logging
from pathlib import Path
from datetime import datetime
from backend.config import config

logger = logging.getLogger(__name__)


class StorageService:
    """Manages file storage for user assets."""
    
    def __init__(self):
        """Initialize storage service."""
        self.base_path = config.USER_DATA_DIR
    
    def get_user_directory(self, user_id: int) -> Path:
        """Get or create user's directory."""
        user_dir = self.base_path / f"user_{user_id}"
        user_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        (user_dir / "images").mkdir(exist_ok=True)
        (user_dir / "audio").mkdir(exist_ok=True)
        (user_dir / "music").mkdir(exist_ok=True)
        
        return user_dir
    
    def save_image(self, user_id: int, image_data: bytes, prompt: str = None) -> str:
        """
        Save generated image to user's directory.
        
        Args:
            user_id: User ID
            image_data: Image bytes
            prompt: Optional prompt used to generate the image
            
        Returns:
            Path to saved image
        """
        user_dir = self.get_user_directory(user_id)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"image_{timestamp}.png"
        filepath = user_dir / "images" / filename
        
        try:
            with open(filepath, "wb") as f:
                f.write(image_data)
            
            logger.info(f"Saved image for user {user_id}: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Failed to save image for user {user_id}: {e}")
            raise
    
    def save_audio(self, user_id: int, audio_data: bytes, filename: str = None) -> str:
        """
        Save audio file to user's directory.
        
        Args:
            user_id: User ID
            audio_data: Audio bytes
            filename: Optional custom filename
            
        Returns:
            Path to saved audio
        """
        user_dir = self.get_user_directory(user_id)
        
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"audio_{timestamp}.mp3"
        
        filepath = user_dir / "audio" / filename
        
        try:
            with open(filepath, "wb") as f:
                f.write(audio_data)
            
            logger.info(f"Saved audio for user {user_id}: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Failed to save audio for user {user_id}: {e}")
            raise
    
    def save_music(self, user_id: int, audio_data: bytes, prompt: str = None) -> str:
        """
        Save generated music to user's directory.
        
        Args:
            user_id: User ID
            audio_data: Audio bytes (MP3)
            prompt: Optional prompt used to generate the music
            
        Returns:
            Path to saved music file
        """
        user_dir = self.get_user_directory(user_id)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"music_{timestamp}.mp3"
        filepath = user_dir / "music" / filename
        
        try:
            with open(filepath, "wb") as f:
                f.write(audio_data)
            
            logger.info(f"Saved music for user {user_id}: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Failed to save music for user {user_id}: {e}")
            raise
    
    def get_file(self, filepath: str) -> bytes:
        """
        Read file contents.
        
        Args:
            filepath: Path to file
            
        Returns:
            File contents as bytes
        """
        try:
            with open(filepath, "rb") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to read file {filepath}: {e}")
            raise
    
    def file_exists(self, filepath: str) -> bool:
        """Check if file exists."""
        return os.path.exists(filepath)
    
    def delete_file(self, filepath: str) -> bool:
        """
        Delete a file.
        
        Args:
            filepath: Path to file
            
        Returns:
            True if deleted successfully
        """
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                logger.info(f"Deleted file: {filepath}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete file {filepath}: {e}")
            return False


# Global storage service instance
storage_service = StorageService()

