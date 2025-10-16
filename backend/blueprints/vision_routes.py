"""Vision-related API routes."""

import logging
import base64
import numpy as np
import cv2
from flask import Blueprint, request, jsonify
from backend.services.vision_service import vision_service

logger = logging.getLogger(__name__)

vision_bp = Blueprint('vision', __name__, url_prefix='/api/vision')


@vision_bp.route('/recognize', methods=['POST'])
def recognize_user():
    """Recognize user from frame."""
    try:
        data = request.json
        frame_b64 = data.get('frame')
        
        if not frame_b64:
            return jsonify({"error": "No frame provided"}), 400
        
        # Decode frame
        frame_data = base64.b64decode(frame_b64)
        nparr = np.frombuffer(frame_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Recognize user
        user = vision_service.recognize_user(frame)
        
        if user:
            return jsonify({"user": user.to_dict()})
        else:
            return jsonify({"user": None})
        
    except Exception as e:
        logger.error(f"Recognition error: {e}")
        return jsonify({"error": str(e)}), 500


@vision_bp.route('/detect_faces', methods=['POST'])
def detect_faces():
    """Detect faces in frame."""
    try:
        data = request.json
        frame_b64 = data.get('frame')
        
        if not frame_b64:
            return jsonify({"error": "No frame provided"}), 400
        
        # Decode frame
        frame_data = base64.b64decode(frame_b64)
        nparr = np.frombuffer(frame_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Detect faces
        faces = vision_service.detect_faces(frame)
        
        return jsonify({"faces": faces})
        
    except Exception as e:
        logger.error(f"Face detection error: {e}")
        return jsonify({"error": str(e)}), 500


@vision_bp.route('/create_profile', methods=['POST'])
def create_profile():
    """Create new user profile."""
    try:
        data = request.json
        name = data.get('name')
        age = data.get('age')
        interests = data.get('interests', [])
        frame_b64 = data.get('frame')
        consent = data.get('consent', True)
        
        if not name:
            return jsonify({"error": "Name is required"}), 400
        
        if not frame_b64:
            return jsonify({"error": "Frame is required"}), 400
        
        # Decode frame
        frame_data = base64.b64decode(frame_b64)
        nparr = np.frombuffer(frame_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Create profile
        user = vision_service.create_user_profile(name, age, interests, frame, consent)
        
        if user:
            return jsonify({"user": user.to_dict()})
        else:
            return jsonify({"error": "Failed to create profile"}), 500
        
    except Exception as e:
        logger.error(f"Profile creation error: {e}")
        return jsonify({"error": str(e)}), 500


@vision_bp.route('/current_user', methods=['GET'])
def get_current_user():
    """Get current recognized user."""
    try:
        if vision_service.current_user:
            return jsonify({"user": vision_service.current_user.to_dict()})
        else:
            return jsonify({"user": None})
        
    except Exception as e:
        logger.error(f"Get current user error: {e}")
        return jsonify({"error": str(e)}), 500

