"""Main application window."""

import logging
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, 
                               QSplitter, QStatusBar, QMenuBar, QMenu)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QAction

from frontend.widgets.camera_widget import CameraWidget
from frontend.widgets.chat_widget import ChatWidget
from frontend.widgets.face_mode_widget import FaceModeWidget

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window for Ambit 2.0."""
    
    # Signals
    message_sent = Signal(str)
    mute_toggled = Signal()
    profile_created = Signal(dict)
    
    def __init__(self):
        super().__init__()
        
        self.face_mode_active = False
        self.is_muted = False
        
        self._setup_ui()
        self._setup_menu()
        self._setup_shortcuts()
    
    def _setup_ui(self):
        """Set up main window UI."""
        self.setWindowTitle("Ambit 2.0")
        self.setGeometry(100, 100, 1400, 900)
        
        # Central widget with splitter
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QHBoxLayout()
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel: Camera
        self.camera_widget = CameraWidget()
        self.camera_widget.profile_created.connect(self.profile_created.emit)
        splitter.addWidget(self.camera_widget)
        
        # Right panel: Chat
        self.chat_widget = ChatWidget()
        self.chat_widget.message_sent.connect(self.message_sent.emit)
        splitter.addWidget(self.chat_widget)
        
        # Set initial sizes (40% camera, 60% chat)
        splitter.setSizes([560, 840])
        
        layout.addWidget(splitter)
        central_widget.setLayout(layout)
        
        # Face mode widget (hidden by default)
        self.face_mode_widget = FaceModeWidget()
        self.face_mode_widget.hide()
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
    
    def _setup_menu(self):
        """Set up menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        exit_action = QAction("Exit", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("View")
        
        self.face_mode_action = QAction("Face Mode", self)
        self.face_mode_action.setShortcut("F11")
        self.face_mode_action.triggered.connect(self.toggle_face_mode)
        view_menu.addAction(self.face_mode_action)
        
        # Audio menu
        audio_menu = menubar.addMenu("Audio")
        
        self.mute_action = QAction("Toggle Mute", self)
        self.mute_action.setShortcut("M")
        self.mute_action.triggered.connect(self._toggle_mute)
        audio_menu.addAction(self.mute_action)
    
    def _setup_shortcuts(self):
        """Set up keyboard shortcuts."""
        # Already set up in menu, but can add more here
        pass
    
    def _toggle_mute(self):
        """Toggle mute state."""
        self.is_muted = not self.is_muted
        self.mute_toggled.emit()
        
        if self.is_muted:
            self.status_bar.showMessage("🔇 Muted")
            self.mute_action.setText("Unmute")
        else:
            self.status_bar.showMessage("🔊 Unmuted")
            self.mute_action.setText("Mute")
    
    def toggle_face_mode(self):
        """Toggle full-screen face mode."""
        self.face_mode_active = not self.face_mode_active
        
        if self.face_mode_active:
            # Enter face mode
            self.centralWidget().hide()
            self.menuBar().hide()
            self.statusBar().hide()
            
            # Show face mode widget as central widget
            self.face_mode_widget.show()
            self.setCentralWidget(self.face_mode_widget)
            self.showFullScreen()
            
        else:
            # Exit face mode
            self.face_mode_widget.hide()
            
            # Restore normal layout
            central_widget = QWidget()
            layout = QHBoxLayout()
            
            splitter = QSplitter(Qt.Horizontal)
            splitter.addWidget(self.camera_widget)
            splitter.addWidget(self.chat_widget)
            splitter.setSizes([560, 840])
            
            layout.addWidget(splitter)
            central_widget.setLayout(layout)
            
            self.setCentralWidget(central_widget)
            self.menuBar().show()
            self.statusBar().show()
            self.showNormal()
    
    def add_user_message(self, message: str):
        """Add user message to chat."""
        self.chat_widget.add_message("user", message)
    
    def add_assistant_message(self, message: str):
        """Add assistant message to chat."""
        self.chat_widget.add_message("assistant", message)
    
    def add_system_message(self, message: str):
        """Add system message to chat."""
        self.chat_widget.add_system_message(message)
    
    def set_current_user(self, user_data):
        """Set current recognized user."""
        self.camera_widget.set_current_user(user_data)
        
        if user_data:
            self.status_bar.showMessage(f"User: {user_data.get('name', 'Unknown')}")
            self.add_system_message(f"Welcome back, {user_data.get('name')}!")
        else:
            self.status_bar.showMessage("No user detected")
    
    def set_voice_active(self, active: bool):
        """Set voice input active state."""
        self.chat_widget.set_voice_active(active)
        
        if active:
            self.status_bar.showMessage("🎤 Listening...")
        else:
            status = "🔇 Muted" if self.is_muted else "Ready"
            self.status_bar.showMessage(status)
    
    def set_speaking(self, speaking: bool):
        """Set speaking state."""
        if self.face_mode_active:
            self.face_mode_widget.set_speaking(speaking)
        
        if speaking:
            self.status_bar.showMessage("🔊 Speaking...")
        else:
            self.status_bar.showMessage("Ready")
    
    def keyPressEvent(self, event):
        """Handle key press events."""
        if event.key() == Qt.Key_Escape and self.face_mode_active:
            self.toggle_face_mode()
        else:
            super().keyPressEvent(event)

