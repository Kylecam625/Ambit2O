"""Audio-related API routes."""

import logging
from flask import Blueprint, request, jsonify
from backend.services.audio_service import audio_service

logger = logging.getLogger(__name__)

audio_bp = Blueprint('audio', __name__, url_prefix='/api/audio')


@audio_bp.route('/transcribe', methods=['POST'])
def transcribe():
    """Transcribe audio to text."""
    try:
        if 'audio' not in request.files:
            return jsonify({"error": "No audio file provided"}), 400
        
        audio_file = request.files['audio']
        audio_data = audio_file.read()
        
        text = audio_service.transcribe_audio(audio_data)
        
        return jsonify({"text": text})
        
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        return jsonify({"error": str(e)}), 500


@audio_bp.route('/tts', methods=['POST'])
def text_to_speech():
    """Convert text to speech."""
    try:
        data = request.json
        text = data.get('text')
        stream = data.get('stream', True)
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        audio_service.text_to_speech(text, stream_output=stream)
        
        return jsonify({"success": True})
        
    except Exception as e:
        logger.error(f"TTS error: {e}")
        return jsonify({"error": str(e)}), 500


@audio_bp.route('/expressive', methods=['POST'])
def expressive_speech():
    """Generate expressive speech."""
    try:
        data = request.json
        text = data.get('text')
        emotion = data.get('emotion')
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        audio_data = audio_service.expressive_speech(text, emotion)
        
        if audio_data:
            return jsonify({"success": True})
        else:
            return jsonify({"error": "Failed to generate speech"}), 500
        
    except Exception as e:
        logger.error(f"Expressive speech error: {e}")
        return jsonify({"error": str(e)}), 500


@audio_bp.route('/mute', methods=['POST'])
def toggle_mute():
    """Toggle mute state."""
    try:
        is_muted = audio_service.toggle_mute()
        return jsonify({"muted": is_muted})
        
    except Exception as e:
        logger.error(f"Mute toggle error: {e}")
        return jsonify({"error": str(e)}), 500


@audio_bp.route('/status', methods=['GET'])
def get_status():
    """Get audio service status."""
    try:
        return jsonify({
            "is_listening": audio_service.is_listening,
            "is_muted": audio_service.is_muted
        })
        
    except Exception as e:
        logger.error(f"Status error: {e}")
        return jsonify({"error": str(e)}), 500

