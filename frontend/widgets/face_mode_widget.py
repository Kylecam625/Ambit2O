"""Face mode widget for full-screen robotic face display."""

import logging
import numpy as np
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor, QPen

logger = logging.getLogger(__name__)


class FaceModeWidget(QWidget):
    """Full-screen robotic face with animated waveform mouth."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.is_speaking = False
        self.waveform_data = []
        self.animation_phase = 0
        
        self._setup_ui()
        
        # Animation timer
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self._animate)
        self.animation_timer.start(50)  # 20 FPS
    
    def _setup_ui(self):
        """Set up widget UI."""
        self.setStyleSheet("background-color: #000000;")
        
        layout = QVBoxLayout()
        
        # Status label
        self.status_label = QLabel("Listening...")
        self.status_label.setStyleSheet("""
            color: #00ff00;
            font-size: 24px;
            font-weight: bold;
        """)
        self.status_label.setAlignment(Qt.AlignCenter)
        
        layout.addStretch()
        layout.addWidget(self.status_label)
        layout.addStretch()
        
        self.setLayout(layout)
    
    def paintEvent(self, event):
        """Draw robotic face."""
        super().paintEvent(event)
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Get widget dimensions
        width = self.width()
        height = self.height()
        center_x = width // 2
        center_y = height // 2
        
        # Draw eyes
        eye_radius = 40
        eye_spacing = 150
        eye_color = QColor("#00ff00") if not self.is_speaking else QColor("#00ffff")
        
        # Left eye
        painter.setPen(QPen(eye_color, 3))
        painter.setBrush(eye_color)
        painter.drawEllipse(center_x - eye_spacing, center_y - 100, eye_radius, eye_radius)
        
        # Right eye
        painter.drawEllipse(center_x + eye_spacing - eye_radius, center_y - 100, eye_radius, eye_radius)
        
        # Draw mouth (waveform)
        self._draw_mouth(painter, center_x, center_y + 50, 300, 80)
    
    def _draw_mouth(self, painter, x, y, width, height):
        """Draw animated waveform mouth."""
        mouth_color = QColor("#00ff00") if self.is_speaking else QColor("#00ff00").darker(300)
        painter.setPen(QPen(mouth_color, 4))
        
        if self.is_speaking and self.waveform_data:
            # Draw actual waveform
            points = []
            for i, amplitude in enumerate(self.waveform_data[:50]):
                px = x - width // 2 + (i * width / 50)
                py = y + amplitude * height / 2
                points.append((int(px), int(py)))
            
            for i in range(len(points) - 1):
                painter.drawLine(points[i][0], points[i][1], points[i+1][0], points[i+1][1])
        else:
            # Draw simple line or idle animation
            painter.drawLine(x - width // 2, y, x + width // 2, y)
            
            # Add slight wave for idle animation
            num_points = 20
            points = []
            for i in range(num_points):
                px = x - width // 2 + (i * width / num_points)
                wave = np.sin(i * 0.5 + self.animation_phase * 0.1) * 10
                py = y + wave
                points.append((int(px), int(py)))
            
            for i in range(len(points) - 1):
                painter.drawLine(points[i][0], points[i][1], points[i+1][0], points[i+1][1])
    
    def _animate(self):
        """Update animation."""
        self.animation_phase += 1
        if self.animation_phase > 360:
            self.animation_phase = 0
        
        self.update()  # Trigger repaint
    
    def set_speaking(self, speaking: bool):
        """Set speaking state."""
        self.is_speaking = speaking
        
        if speaking:
            self.status_label.setText("Speaking...")
            self.status_label.setStyleSheet("""
                color: #00ffff;
                font-size: 24px;
                font-weight: bold;
            """)
        else:
            self.status_label.setText("Listening...")
            self.status_label.setStyleSheet("""
                color: #00ff00;
                font-size: 24px;
                font-weight: bold;
            """)
    
    def set_waveform_data(self, data: list):
        """
        Set waveform data for mouth animation.
        
        Args:
            data: List of amplitude values (-1 to 1)
        """
        self.waveform_data = data
    
    def set_status(self, status: str):
        """Set status message."""
        self.status_label.setText(status)

