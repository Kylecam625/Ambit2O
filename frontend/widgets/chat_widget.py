"""Chat widget for displaying conversation."""

import logging
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QLineEdit, QPushButton, QHBoxLayout, QScrollArea
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QTextCursor

logger = logging.getLogger(__name__)


class ChatWidget(QWidget):
    """Widget for chat interface."""
    
    message_sent = Signal(str)  # Emits user message
    voice_toggled = Signal(bool)  # Emits voice state
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.voice_active = False
        self._setup_ui()
    
    def _setup_ui(self):
        """Set up widget UI."""
        layout = QVBoxLayout()
        
        # Chat display
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                color: #000000;
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 10px;
                font-size: 14px;
            }
        """)
        
        # Input area
        input_layout = QHBoxLayout()
        
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Type a message or use voice...")
        self.message_input.returnPressed.connect(self._send_message)
        self.message_input.setStyleSheet("""
            QLineEdit {
                padding: 10px;
                border: 1px solid #ddd;
                border-radius: 5px;
                font-size: 14px;
                background-color: white;
                color: #333333;
            }
        """)
        
        # Voice button
        self.voice_button = QPushButton("🎤 Voice")
        self.voice_button.setCheckable(True)
        self.voice_button.clicked.connect(self._toggle_voice)
        self.voice_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:checked {
                background-color: #f44336;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self._send_message)
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        input_layout.addWidget(self.message_input)
        input_layout.addWidget(self.voice_button)
        input_layout.addWidget(self.send_button)
        
        layout.addWidget(self.chat_display)
        layout.addLayout(input_layout)
        
        self.setLayout(layout)
    
    def _send_message(self):
        """Send message from input."""
        message = self.message_input.text().strip()
        if message:
            # Add to chat display
            self.add_message("user", message)
            # Emit signal (handler won't add it again)
            self.message_sent.emit(message)
            # Clear input
            self.message_input.clear()
    
    def _toggle_voice(self, checked):
        """Toggle voice input."""
        self.voice_toggled.emit(checked)
        if checked:
            self.voice_button.setText("⏹️ Stop")
            self.add_system_message("Voice mode activated. Speak now...")
        else:
            self.voice_button.setText("🎤 Voice")
            self.add_system_message("Voice mode deactivated.")
    
    def add_message(self, role: str, content: str, content_type: str = "text"):
        """
        Add message to chat display.
        
        Args:
            role: Message role (user, assistant, system)
            content: Message content
            content_type: Type of content (text, image, audio)
        """
        # Format message
        if role == "user":
            prefix = "You"
            color = "#2196F3"
        elif role == "assistant":
            prefix = "Ambit"
            color = "#4CAF50"
        else:
            prefix = "System"
            color = "#888888"
        
        # Add to display
        cursor = self.chat_display.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        # Add message with HTML formatting
        html = f"""
        <div style="margin: 10px 0;">
            <b style="color: {color};">{prefix}:</b><br>
            <span style="margin-left: 20px;">{content}</span>
        </div>
        """
        
        cursor.insertHtml(html)
        
        # Scroll to bottom
        self.chat_display.setTextCursor(cursor)
        self.chat_display.ensureCursorVisible()
    
    def add_system_message(self, message: str):
        """Add system message to chat."""
        self.add_message("system", message)
    
    def set_voice_active(self, active: bool):
        """Set voice input state."""
        self.voice_active = active
        self.message_input.setEnabled(not active)
        
        if active:
            self.message_input.setPlaceholderText("Listening...")
        else:
            self.message_input.setPlaceholderText("Type a message or use voice...")
    
    def clear_chat(self):
        """Clear all messages."""
        self.chat_display.clear()
    
    def add_image_message(self, role: str, image_path: str, caption: str = None):
        """
        Add message with image.
        
        Args:
            role: Message role
            image_path: Path to image file
            caption: Optional caption
        """
        prefix = "You" if role == "user" else "Ambit"
        color = "#2196F3" if role == "user" else "#4CAF50"
        
        cursor = self.chat_display.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        html = f"""
        <div style="margin: 10px 0;">
            <b style="color: {color};">{prefix}:</b><br>
            <img src="file:///{image_path}" width="300" style="margin-left: 20px;"><br>
            {f'<span style="margin-left: 20px;">{caption}</span>' if caption else ''}
        </div>
        """
        
        cursor.insertHtml(html)
        self.chat_display.setTextCursor(cursor)
        self.chat_display.ensureCursorVisible()
    
    def add_audio_message(self, role: str, audio_path: str, caption: str = None):
        """
        Add message with audio.
        
        Args:
            role: Message role
            audio_path: Path to audio file
            caption: Optional caption
        """
        prefix = "You" if role == "user" else "Ambit"
        color = "#2196F3" if role == "user" else "#4CAF50"
        
        cursor = self.chat_display.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        html = f"""
        <div style="margin: 10px 0;">
            <b style="color: {color};">{prefix}:</b><br>
            <span style="margin-left: 20px;">🎵 Audio: {audio_path.split('/')[-1]}</span><br>
            {f'<span style="margin-left: 20px;">{caption}</span>' if caption else ''}
        </div>
        """
        
        cursor.insertHtml(html)
        self.chat_display.setTextCursor(cursor)
        self.chat_display.ensureCursorVisible()

