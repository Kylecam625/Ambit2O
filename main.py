"""Main application entry point for Ambit 2.0."""

import sys
import logging
import threading
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

from backend.app import create_app
from backend.config import config
from backend.services.audio_service import audio_service
from backend.services.audio_pipeline import audio_pipeline
from backend.services.vision_service import vision_service
from backend.services.ai_service import ai_service
from backend.utils.memory_manager import memory_manager
from backend.models import User
from frontend.main_window import MainWindow

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ambit.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class AmbitApplication:
    """Main Ambit 2.0 application."""
    
    def __init__(self):
        """Initialize application."""
        self.flask_app = None
        self.flask_thread = None
        self.qt_app = None
        self.main_window = None
        
        logger.info("Initializing Ambit 2.0...")
    
    def start_flask_backend(self):
        """Start Flask backend in separate thread."""
        def run_flask():
            self.flask_app = create_app()
            self.flask_app.run(
                host=config.FLASK_HOST,
                port=config.FLASK_PORT,
                debug=False,
                use_reloader=False,
                threaded=True
            )
        
        self.flask_thread = threading.Thread(target=run_flask, daemon=True)
        self.flask_thread.start()
        logger.info(f"Flask backend started on {config.FLASK_HOST}:{config.FLASK_PORT}")
    
    def start_qt_frontend(self):
        """Start Qt frontend."""
        self.qt_app = QApplication(sys.argv)
        self.main_window = MainWindow()
        
        # Connect signals
        self.main_window.message_sent.connect(self._handle_message_sent)
        self.main_window.mute_toggled.connect(self._handle_mute_toggle)
        self.main_window.profile_created.connect(self._handle_profile_created)
        
        # Connect voice button from chat widget
        if hasattr(self.main_window.chat_widget, 'voice_toggled'):
            self.main_window.chat_widget.voice_toggled.connect(self._handle_voice_toggle)
        
        # Set up periodic tasks
        self._setup_periodic_tasks()
        
        # Set up audio pipeline callbacks
        self._setup_audio_pipeline()
        
        # Show window
        self.main_window.show()
        
        logger.info("Qt frontend started")
        
        # Run Qt event loop
        sys.exit(self.qt_app.exec())
    
    def _setup_periodic_tasks(self):
        """Set up periodic background tasks."""
        # Face recognition check (every 5 seconds to reduce CPU load)
        self.face_recognition_timer = QTimer()
        self.face_recognition_timer.timeout.connect(self._check_face_recognition)
        self.face_recognition_timer.start(5000)  # 5000ms = 5 seconds (reduced for performance)
        
        logger.info("Periodic tasks set up")
    
    def _setup_audio_pipeline(self):
        """Set up audio pipeline with callbacks."""
        try:
            # Set up wake word callback
            audio_pipeline.set_wake_word_callback(self._handle_wake_word)
            
            # Set up transcription callback
            audio_pipeline.set_transcription_callback(self._handle_transcription)
            
            # Set up VAD callback
            audio_pipeline.set_vad_callback(self._handle_vad)
            
            # Start the audio pipeline
            audio_pipeline.start()
            
            logger.info("Audio pipeline configured and started")
        except Exception as e:
            logger.error(f"Failed to start audio pipeline: {e}")
            self.main_window.add_system_message(f"Audio error: {str(e)}")
    
    def _check_face_recognition(self):
        """Check for face recognition."""
        try:
            frame = self.main_window.camera_widget.get_current_frame()
            if frame is not None:
                user = vision_service.recognize_user(frame)
                
                # Update UI if user changed (compare with dict now)
                if user and vision_service.current_user:
                    current_id = vision_service.current_user.get('id')
                    if current_id != user.id:
                        # User changed
                        self.main_window.set_current_user(user.to_dict())
                        ai_service.start_conversation(user)
                elif user and not vision_service.current_user:
                    # New user detected
                    self.main_window.set_current_user(user.to_dict())
                    ai_service.start_conversation(user)
                elif not user and vision_service.current_user is None:
                    self.main_window.set_current_user(None)
                    
        except Exception as e:
            logger.error(f"Face recognition error: {e}")
    
    def _handle_message_sent(self, message: str):
        """
        Handle message sent from UI.
        Note: Message is already added to chat by sender (text input or voice transcription).
        This function just gets AI response and speaks it IMMEDIATELY.
        """
        try:
            # Show thinking status
            self.main_window.set_speaking(False)
            self.main_window.statusBar().showMessage("🤔 Thinking...")
            
            logger.info(f"Sending to AI: '{message}'")
            
            # Get AI response (non-streaming for now - TODO: implement streaming later)
            response_text = ""
            for chunk in ai_service.chat(message, stream=False):
                response_text = chunk
            
            if not response_text:
                logger.warning("AI returned empty response")
                self.main_window.add_system_message("No response from AI")
                self.main_window.statusBar().showMessage("Ready")
                return
            
            logger.info(f"AI response received ({len(response_text)} chars)")
            
            # Add assistant response to chat
            self.main_window.add_assistant_message(response_text)
            
            # IMMEDIATELY start speaking - ElevenLabs Flash v2.5 with streaming
            # Audio starts playing as soon as first chunk arrives from API
            self.main_window.set_speaking(True)
            self.main_window.statusBar().showMessage("🔊 Speaking...")
            logger.info("Starting immediate TTS playback...")
            
            # This returns immediately and streams audio as it arrives
            audio_service.text_to_speech(response_text, stream_output=True)
            
            self.main_window.set_speaking(False)
            self.main_window.statusBar().showMessage("Ready")
            
        except Exception as e:
            logger.error(f"Message handling error: {e}", exc_info=True)
            self.main_window.add_system_message(f"Error: {str(e)}")
            self.main_window.statusBar().showMessage("Error")
            self.main_window.set_speaking(False)
    
    def _handle_mute_toggle(self):
        """Handle mute toggle."""
        try:
            audio_service.toggle_mute()
        except Exception as e:
            logger.error(f"Mute toggle error: {e}")
    
    def _handle_voice_toggle(self, active: bool):
        """Handle voice input toggle."""
        try:
            if active:
                # Start recording
                audio_pipeline.start_recording()
                self.main_window.set_voice_active(True)
                self.main_window.add_system_message("🎤 Listening... Speak now!")
                logger.info("Voice recording started")
            else:
                # Stop recording and transcribe
                audio_pipeline.stop_recording()
                self.main_window.set_voice_active(False)
                self.main_window.add_system_message("Processing speech...")
                logger.info("Voice recording stopped")
        except Exception as e:
            logger.error(f"Voice toggle error: {e}")
            self.main_window.add_system_message(f"Voice error: {str(e)}")
    
    def _handle_wake_word(self):
        """Handle wake word detection."""
        try:
            logger.info("Wake word 'Hey Ambit' detected")
            # Update UI on main thread
            self.main_window.add_system_message("👋 Hey! I'm listening...")
            self.main_window.set_voice_active(True)
            # Voice button will auto-toggle
            if hasattr(self.main_window.chat_widget, 'voice_button'):
                self.main_window.chat_widget.voice_button.setChecked(True)
        except Exception as e:
            logger.error(f"Wake word handler error: {e}")
    
    def _handle_transcription(self, transcript: str):
        """Handle transcription result and ensure voice input stays ready."""
        try:
            # Always reset UI state first
            if hasattr(self.main_window.chat_widget, 'voice_button'):
                self.main_window.chat_widget.voice_button.setChecked(False)
            self.main_window.set_voice_active(False)
            
            if not transcript or not transcript.strip():
                logger.warning("Empty transcript received")
                self.main_window.add_system_message("No speech detected. Say 'Hey Ambit' to try again!")
                self.main_window.statusBar().showMessage("Ready - Say 'Hey Ambit' to start")
                return
            
            logger.info(f"Processing transcription: '{transcript}'")
            
            self.main_window.statusBar().showMessage("Processing...")
            
            # Add transcription as user message
            self.main_window.add_user_message(transcript)
            
            # Get AI response and speak it
            self._handle_message_sent(transcript)
            
            # After response is done, we're ready for next "Hey Ambit"
            logger.info("Voice input ready for next wake word")
            
        except Exception as e:
            logger.error(f"Transcription handler error: {e}", exc_info=True)
            self.main_window.add_system_message(f"Error: {str(e)}")
            # Reset UI
            if hasattr(self.main_window.chat_widget, 'voice_button'):
                self.main_window.chat_widget.voice_button.setChecked(False)
            self.main_window.set_voice_active(False)
            self.main_window.statusBar().showMessage("Ready")
    
    def _handle_vad(self, speech_active: bool):
        """Handle VAD updates."""
        # Update status bar or visual indicator
        if speech_active:
            self.main_window.statusBar().showMessage("🗣️ Speech detected...")
        else:
            self.main_window.statusBar().showMessage("🎤 Listening...")
    
    def _handle_profile_created(self, profile_data: dict):
        """Handle new profile creation."""
        try:
            frame = profile_data.get('frame')
            if frame is None:
                logger.error("No frame in profile data")
                return
            
            user = vision_service.create_user_profile(
                name=profile_data.get('name'),
                age=profile_data.get('age'),
                interests=profile_data.get('interests', []),
                frame=frame,
                consent=profile_data.get('consent', True)
            )
            
            if user:
                # User is returned from vision_service, which already stores as dict in current_user
                # Just need to reload from DB for AI service
                from backend.database import db
                session = db.get_session()
                try:
                    fresh_user = session.query(User).get(user.id)
                    if fresh_user:
                        user_dict = fresh_user.to_dict()
                        user_dict['id'] = fresh_user.id
                        
                        self.main_window.set_current_user(user_dict)
                        self.main_window.add_system_message(f"Profile created for {fresh_user.name}!")
                        
                        # Start conversation with fresh user object
                        ai_service.start_conversation(fresh_user)
                        
                        logger.info(f"Profile setup complete for {fresh_user.name}")
                finally:
                    session.close()
            else:
                self.main_window.add_system_message("Failed to create profile")
                
        except Exception as e:
            logger.error(f"Profile creation error: {e}")
            self.main_window.add_system_message(f"Error: {str(e)}")
    
    def shutdown(self):
        """Clean up on shutdown."""
        logger.info("Shutting down Ambit 2.0...")
        
        try:
            # Stop audio pipeline
            audio_pipeline.stop()
            
            # End current conversation
            if ai_service.current_conversation:
                ai_service.end_conversation()
            
            # Deduplicate facts for current user
            if vision_service.current_user:
                user_id = vision_service.current_user.get('id')
                if user_id:
                    memory_manager.deduplicate_facts(user_id)
            
            # Stop camera
            vision_service.stop_camera()
            
            logger.info("Shutdown complete")
            
        except Exception as e:
            logger.error(f"Shutdown error: {e}")
    
    def run(self):
        """Run the application."""
        try:
            # Validate configuration
            config.validate()
            
            # Start backend
            self.start_flask_backend()
            
            # Try to start camera (non-critical)
            try:
                vision_service.start_camera()
            except Exception as e:
                logger.warning(f"Camera not available: {e}")
                logger.info("App will continue without camera. Grant camera permissions and restart.")
            
            # Initialize wake word detection for "Hey Ambit"
            try:
                audio_service.initialize_wake_word()
                logger.info("Wake word 'Hey Ambit' detection initialized")
            except Exception as e:
                logger.warning(f"Wake word detection not available: {e}")
                logger.warning("Install OpenWakeWord support files or use manual voice button")
            
            # Start frontend (blocks until app exits)
            self.start_qt_frontend()
            
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
            self.shutdown()
        except Exception as e:
            logger.error(f"Application error: {e}", exc_info=True)
            self.shutdown()
            raise


def main():
    """Main entry point."""
    app = AmbitApplication()
    app.run()


if __name__ == '__main__':
    main()

