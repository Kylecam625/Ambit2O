"""Camera widget for facial recognition display."""

import logging
import cv2
import numpy as np
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QDialog, QFormLayout, QLineEdit, QSpinBox, QCheckBox, QDialogButtonBox
from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QImage, QPixmap

logger = logging.getLogger(__name__)


class ProfileDialog(QDialog):
    """Dialog for creating new user profile."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Create User Profile")
        self.setModal(True)
        
        # Create form
        layout = QFormLayout()
        
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter your name (or alias)")
        
        self.age_input = QSpinBox()
        self.age_input.setRange(0, 120)  # 0 = not specified
        self.age_input.setValue(0)
        self.age_input.setSpecialValueText("Not specified")
        
        self.interests_input = QLineEdit()
        self.interests_input.setPlaceholderText("e.g., coding, music, gaming (optional)")
        
        self.consent_checkbox = QCheckBox("I consent to facial recognition and data storage (required)")
        self.consent_checkbox.setChecked(False)  # Must explicitly consent
        
        layout.addRow("Name:", self.name_input)
        layout.addRow("Age:", self.age_input)
        layout.addRow("Interests:", self.interests_input)
        layout.addRow("", self.consent_checkbox)
        
        # Buttons
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        layout.addRow(buttons)
        self.setLayout(layout)
    
    def get_profile_data(self):
        """Get profile data from form."""
        interests = [i.strip() for i in self.interests_input.text().split(',') if i.strip()]
        age = self.age_input.value() if self.age_input.value() > 0 else None
        
        return {
            'name': self.name_input.text().strip(),
            'age': age,
            'interests': interests,
            'consent': self.consent_checkbox.isChecked()
        }
    
    def accept(self):
        """Override accept to validate consent."""
        if not self.consent_checkbox.isChecked():
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Consent Required", 
                              "You must consent to facial recognition and data storage to create a profile.")
            return
        
        if not self.name_input.text().strip():
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Name Required", 
                              "Please enter your name or an alias.")
            return
        
        super().accept()


class CameraWidget(QWidget):
    """Widget for displaying camera feed with face detection."""
    
    user_recognized = Signal(dict)  # Emits user data
    profile_created = Signal(dict)  # Emits new profile data
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.camera = None
        self.current_frame = None
        self.current_user = None
        self.faces = []
        
        self._setup_ui()
        self._start_camera()
    
    def _setup_ui(self):
        """Set up widget UI."""
        layout = QVBoxLayout()
        
        # Camera display (smaller for better performance)
        self.camera_label = QLabel()
        self.camera_label.setMinimumSize(480, 360)  # Reduced resolution
        self.camera_label.setStyleSheet("background-color: black;")
        self.camera_label.setAlignment(Qt.AlignCenter)
        
        # Status label
        self.status_label = QLabel("No user detected")
        self.status_label.setStyleSheet("""
            font-size: 14px; 
            padding: 5px;
            background-color: white;
            color: black;
            border-radius: 3px;
        """)
        
        # Create profile button (hidden by default)
        self.create_profile_btn = QPushButton("Create Profile")
        self.create_profile_btn.clicked.connect(self._show_profile_dialog)
        self.create_profile_btn.hide()
        
        layout.addWidget(self.camera_label)
        layout.addWidget(self.status_label)
        layout.addWidget(self.create_profile_btn)
        
        self.setLayout(layout)
        
        # Timer for updating frame
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_frame)
        self.timer.start(100)  # 100ms = 10 FPS (reduced for better performance)
    
    def _start_camera(self):
        """Start camera capture."""
        try:
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                logger.error("Failed to open camera")
                self.status_label.setText("Camera error")
        except Exception as e:
            logger.error(f"Camera start error: {e}")
    
    def _update_frame(self):
        """Update camera frame."""
        if not self.camera or not self.camera.isOpened():
            return
        
        ret, frame = self.camera.read()
        if not ret:
            return
        
        # Resize for better performance
        frame = cv2.resize(frame, (480, 360))
        self.current_frame = frame.copy()
        
        # Detect faces (simple OpenCV detection for display)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.faces = face_cascade.detectMultiScale(gray, 1.1, 5)
        
        # Draw face boxes
        for (x, y, w, h) in self.faces:
            color = (0, 255, 0) if self.current_user else (255, 0, 0)
            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            
            if self.current_user:
                cv2.putText(frame, self.current_user.get('name', 'Unknown'), 
                           (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
        
        # Convert frame to QPixmap
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        bytes_per_line = ch * w
        q_image = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_image)
        
        # Scale to fit label
        pixmap = pixmap.scaled(self.camera_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.camera_label.setPixmap(pixmap)
        
        # Update status
        if len(self.faces) > 0 and not self.current_user:
            self.status_label.setText("Unknown face detected")
            self.create_profile_btn.show()
        elif len(self.faces) == 0:
            self.status_label.setText("No face detected")
            self.create_profile_btn.hide()
    
    def _show_profile_dialog(self):
        """Show dialog to create user profile."""
        dialog = ProfileDialog(self)
        
        if dialog.exec():
            profile_data = dialog.get_profile_data()
            
            if profile_data['name']:
                # Add current frame to profile data
                profile_data['frame'] = self.current_frame
                self.profile_created.emit(profile_data)
                self.create_profile_btn.hide()
    
    def set_current_user(self, user_data):
        """Set current recognized user."""
        self.current_user = user_data
        if user_data:
            self.status_label.setText(f"Welcome, {user_data.get('name', 'Unknown')}!")
            self.create_profile_btn.hide()
        else:
            self.status_label.setText("No user detected")
    
    def get_current_frame(self):
        """Get current camera frame."""
        return self.current_frame
    
    def closeEvent(self, event):
        """Clean up on close."""
        if self.camera:
            self.camera.release()
        event.accept()

