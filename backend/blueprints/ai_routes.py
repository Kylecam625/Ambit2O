"""AI-related API routes."""

import logging
from flask import Blueprint, request, jsonify, Response
from backend.services.ai_service import ai_service
from backend.services.vision_service import vision_service

logger = logging.getLogger(__name__)

ai_bp = Blueprint('ai', __name__, url_prefix='/api/ai')


@ai_bp.route('/chat', methods=['POST'])
def chat():
    """Send message to AI and get response."""
    try:
        data = request.json
        message = data.get('message')
        stream = data.get('stream', True)
        
        if not message:
            return jsonify({"error": "No message provided"}), 400
        
        if stream:
            # Return streaming response
            def generate():
                for chunk in ai_service.chat(message, stream=True):
                    yield f"data: {chunk}\n\n"
            
            return Response(generate(), mimetype='text/event-stream')
        else:
            # Return full response
            response_text = ""
            for chunk in ai_service.chat(message, stream=False):
                response_text = chunk
            
            return jsonify({"response": response_text})
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return jsonify({"error": str(e)}), 500


@ai_bp.route('/start_conversation', methods=['POST'])
def start_conversation():
    """Start new conversation for current user."""
    try:
        user = vision_service.current_user
        
        if not user:
            return jsonify({"error": "No user recognized"}), 400
        
        conversation = ai_service.start_conversation(user)
        
        return jsonify({
            "conversation_id": conversation.id,
            "user_id": user.id
        })
        
    except Exception as e:
        logger.error(f"Start conversation error: {e}")
        return jsonify({"error": str(e)}), 500


@ai_bp.route('/end_conversation', methods=['POST'])
def end_conversation():
    """End current conversation."""
    try:
        ai_service.end_conversation()
        return jsonify({"success": True})
        
    except Exception as e:
        logger.error(f"End conversation error: {e}")
        return jsonify({"error": str(e)}), 500


@ai_bp.route('/conversation_history', methods=['GET'])
def get_conversation_history():
    """Get current conversation history."""
    try:
        return jsonify({
            "history": ai_service.conversation_history,
            "message_count": ai_service.message_count
        })
        
    except Exception as e:
        logger.error(f"Get conversation history error: {e}")
        return jsonify({"error": str(e)}), 500


@ai_bp.route('/extract_facts', methods=['POST'])
def extract_facts():
    """Manually trigger fact extraction."""
    try:
        ai_service.extract_facts()
        return jsonify({"success": True})
        
    except Exception as e:
        logger.error(f"Extract facts error: {e}")
        return jsonify({"error": str(e)}), 500

