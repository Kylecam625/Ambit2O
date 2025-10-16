"""Flask application factory."""

import logging
from flask import Flask
from flask_cors import CORS
from backend.config import config
from backend.database import db
from backend.blueprints.audio_routes import audio_bp
from backend.blueprints.vision_routes import vision_bp
from backend.blueprints.ai_routes import ai_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def create_app():
    """Create and configure Flask application."""
    
    # Validate configuration
    try:
        config.validate()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        raise
    
    # Create Flask app
    app = Flask(__name__)
    app.config.from_object(config)
    
    # Enable CORS for local communication
    CORS(app)
    
    # Register blueprints
    app.register_blueprint(audio_bp)
    app.register_blueprint(vision_bp)
    app.register_blueprint(ai_bp)
    
    # Health check endpoint
    @app.route('/health')
    def health():
        return {"status": "healthy"}
    
    logger.info("Flask app created successfully")
    
    return app


def run_app():
    """Run Flask application."""
    app = create_app()
    app.run(
        host=config.FLASK_HOST,
        port=config.FLASK_PORT,
        debug=config.FLASK_DEBUG,
        threaded=True
    )


if __name__ == '__main__':
    run_app()

