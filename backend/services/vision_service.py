"""Vision service for facial recognition."""

import logging
import cv2
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple, List
from deepface import DeepFace
from backend.config import config
from backend.database import db
from backend.models import User

logger = logging.getLogger(__name__)


class VisionService:
    """Manages facial recognition and user identification."""
    
    def __init__(self):
        """Initialize vision service."""
        self.camera = None
        self.current_user = None
        self.last_seen_time = None
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
        # DeepFace recognition - disabled for performance
        # Use simple face detection + manual profile creation instead
        self.enable_deepface = False
        
        # Callbacks
        self.user_recognized_callback = None
        self.user_timeout_callback = None
        
        logger.info("Vision service initialized (face recognition enabled)")
    
    def start_camera(self, camera_index: int = 0):
        """
        Start camera capture.
        
        Args:
            camera_index: Camera device index
        """
        try:
            self.camera = cv2.VideoCapture(camera_index)
            if not self.camera.isOpened():
                logger.warning(f"Camera at index {camera_index} not available. Check permissions.")
                self.camera = None
                return
            
            logger.info(f"Camera started: index {camera_index}")
        except Exception as e:
            logger.error(f"Failed to start camera: {e}")
            self.camera = None
    
    def stop_camera(self):
        """Stop camera capture."""
        if self.camera:
            self.camera.release()
            self.camera = None
            logger.info("Camera stopped")
    
    def get_frame(self) -> Optional[np.ndarray]:
        """
        Capture a frame from camera.
        
        Returns:
            Frame as numpy array, or None if failed
        """
        if not self.camera or not self.camera.isOpened():
            return None
        
        ret, frame = self.camera.read()
        if ret:
            return frame
        return None
    
    def detect_faces(self, frame: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect faces in frame.
        
        Args:
            frame: Image frame
            
        Returns:
            List of face bounding boxes (x, y, w, h)
        """
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(30, 30)
            )
            return faces.tolist() if len(faces) > 0 else []
        except Exception as e:
            logger.error(f"Face detection error: {e}")
            return []
    
    def get_face_embedding(self, frame: np.ndarray, face_box: Tuple[int, int, int, int]) -> Optional[np.ndarray]:
        """
        Extract face embedding from frame.
        
        Args:
            frame: Image frame
            face_box: Face bounding box (x, y, w, h)
            
        Returns:
            Face embedding as numpy array, or None if failed
        """
        try:
            x, y, w, h = face_box
            face_img = frame[y:y+h, x:x+w]
            
            # Get embedding using DeepFace
            embedding = DeepFace.represent(
                img_path=face_img,
                model_name="Facenet",
                enforce_detection=False
            )
            
            if embedding and len(embedding) > 0:
                return np.array(embedding[0]["embedding"])
            return None
            
        except Exception as e:
            logger.error(f"Embedding extraction error: {e}")
            return None
    
    def compare_embeddings(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Compare two face embeddings.
        
        Args:
            embedding1: First embedding
            embedding2: Second embedding
            
        Returns:
            Similarity score (0-1, higher is more similar)
        """
        try:
            # Convert lists to numpy arrays if needed
            if isinstance(embedding1, list):
                embedding1 = np.array(embedding1)
            if isinstance(embedding2, list):
                embedding2 = np.array(embedding2)
            
            # Calculate cosine similarity
            dot_product = np.dot(embedding1, embedding2)
            norm1 = np.linalg.norm(embedding1)
            norm2 = np.linalg.norm(embedding2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Embedding comparison error: {e}")
            return 0.0
    
    def recognize_user(self, frame: np.ndarray) -> Optional[User]:
        """
        Recognize user from frame.
        
        Args:
            frame: Image frame
            
        Returns:
            User object if recognized, None otherwise
        """
        try:
            # Skip if DeepFace is disabled (performance optimization)
            if not self.enable_deepface:
                self._check_user_timeout()
                return None
            
            # Detect faces
            faces = self.detect_faces(frame)
            if not faces:
                self._check_user_timeout()
                return None
            
            # Use first detected face
            face_box = faces[0]
            
            # Get embedding
            embedding = self.get_face_embedding(frame, face_box)
            if embedding is None:
                return None
            
            # Compare with known users
            session = db.get_session()
            try:
                users = session.query(User).filter(User.face_embedding.isnot(None)).all()
                
                best_match = None
                best_score = 0.0
                
                for user in users:
                    if user.face_embedding:
                        score = self.compare_embeddings(embedding, user.face_embedding)
                        if score > best_score:
                            best_score = score
                            best_match = user
                
                # Check if match is good enough
                if best_match and best_score >= config.FACE_RECOGNITION_THRESHOLD:
                    # Update last seen
                    best_match.last_seen = datetime.utcnow()
                    session.commit()
                    
                    # Update current user (store ID instead of object to avoid session issues)
                    if self.current_user is None or self.current_user.get('id') != best_match.id:
                        # Convert to dict to detach from session
                        self.current_user = best_match.to_dict()
                        self.current_user['id'] = best_match.id  # Ensure ID is present
                        self.last_seen_time = datetime.utcnow()
                        
                        # Trigger callback with detached dict
                        if self.user_recognized_callback:
                            self.user_recognized_callback(best_match.to_dict())
                        
                        logger.info(f"User recognized: {best_match.name} (confidence: {best_score:.2f})")
                    
                    self.last_seen_time = datetime.utcnow()
                    return best_match
                
                return None
                
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"User recognition error: {e}")
            return None
    
    def _check_user_timeout(self):
        """Check if current user has timed out."""
        if self.current_user and self.last_seen_time:
            time_since_seen = datetime.utcnow() - self.last_seen_time
            timeout = timedelta(seconds=config.PROFILE_TIMEOUT)
            
            if time_since_seen > timeout:
                user_name = self.current_user.get('name', 'Unknown')
                logger.info(f"User {user_name} timed out")
                
                # Trigger callback
                if self.user_timeout_callback:
                    self.user_timeout_callback(self.current_user)
                
                self.current_user = None
                self.last_seen_time = None
    
    def create_user_profile(
        self,
        name: str,
        age: Optional[int],
        interests: List[str],
        frame: np.ndarray,
        consent: bool = True
    ) -> Optional[User]:
        """
        Create new user profile with face embedding.
        
        Args:
            name: User name
            age: User age
            interests: List of interests
            frame: Image frame containing face
            consent: Whether user gave consent
            
        Returns:
            Created User object, or None if failed
        """
        try:
            # Detect face
            faces = self.detect_faces(frame)
            if not faces:
                logger.error("No face detected in frame")
                return None
            
            # Get embedding
            embedding = self.get_face_embedding(frame, faces[0])
            if embedding is None:
                logger.error("Failed to extract face embedding")
                return None
            
            # Create user
            session = db.get_session()
            try:
                user = User(
                    name=name,
                    age=age,
                    interests=interests,
                    face_embedding=embedding.tolist(),
                    consent_given=1 if consent else 0,
                    created_at=datetime.utcnow(),
                    last_seen=datetime.utcnow()
                )
                
                session.add(user)
                session.commit()
                
                # Get the user ID before closing session
                user_id = user.id
                user_dict = user.to_dict()
                user_dict['id'] = user_id
                
                logger.info(f"Created user profile: {name}")
                
                # Set as current user (as dict to avoid session issues)
                self.current_user = user_dict
                self.last_seen_time = datetime.utcnow()
                
                return user
                
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"Failed to create user profile: {e}")
            return None
    
    def set_user_recognized_callback(self, callback):
        """Set callback for user recognition."""
        self.user_recognized_callback = callback
    
    def set_user_timeout_callback(self, callback):
        """Set callback for user timeout."""
        self.user_timeout_callback = callback
    
    def draw_face_box(
        self,
        frame: np.ndarray,
        face_box: Tuple[int, int, int, int],
        name: str = None,
        color: Tuple[int, int, int] = (0, 255, 0)
    ) -> np.ndarray:
        """
        Draw bounding box around face.
        
        Args:
            frame: Image frame
            face_box: Face bounding box (x, y, w, h)
            name: Optional name to display
            color: Box color (BGR)
            
        Returns:
            Frame with drawn box
        """
        x, y, w, h = face_box
        cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
        
        if name:
            cv2.putText(
                frame,
                name,
                (x, y-10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                color,
                2
            )
        
        return frame


# Global vision service instance
vision_service = VisionService()

