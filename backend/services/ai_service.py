"""AI service for OpenAI integration and function calling."""

import logging
import json
import base64
from typing import List, Dict, Optional, Generator
from datetime import datetime
from openai import OpenAI
from backend.config import config
from backend.database import db
from backend.models import User, Conversation, Message, Fact
from backend.services.storage_service import storage_service

logger = logging.getLogger(__name__)


class AIService:
    """Manages AI interactions with OpenAI."""
    
    def __init__(self):
        """Initialize AI service."""
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.current_conversation = None
        self.current_user = None
        self.message_count = 0
        self.conversation_history = []
        
        logger.info("AI service initialized")
    
    def start_conversation(self, user: User) -> Conversation:
        """
        Start new conversation for user.
        
        Args:
            user: User object
            
        Returns:
            Created Conversation object
        """
        session = db.get_session()
        try:
            conversation = Conversation(
                user_id=user.id,
                started_at=datetime.utcnow(),
                message_count=0
            )
            session.add(conversation)
            session.commit()
            
            self.current_conversation = conversation
            self.current_user = user
            self.message_count = 0
            self.conversation_history = []
            
            logger.info(f"Started conversation {conversation.id} for user {user.name}")
            return conversation
            
        finally:
            session.close()
    
    def end_conversation(self):
        """End current conversation."""
        if self.current_conversation:
            session = db.get_session()
            try:
                conv = session.query(Conversation).get(self.current_conversation.id)
                if conv:
                    conv.ended_at = datetime.utcnow()
                    conv.message_count = self.message_count
                    session.commit()
                
                logger.info(f"Ended conversation {self.current_conversation.id}")
                
                # Extract facts if needed
                if self.message_count >= config.FACT_EXTRACTION_INTERVAL:
                    self.extract_facts()
                
            finally:
                session.close()
            
            self.current_conversation = None
            self.current_user = None
            self.conversation_history = []
    
    def add_message(self, role: str, content: str, content_type: str = "text", extra_data: Dict = None):
        """
        Add message to conversation history.
        
        Args:
            role: Message role (user, assistant, system)
            content: Message content
            content_type: Type of content
            extra_data: Additional metadata
        """
        if not self.current_conversation:
            return
        
        session = db.get_session()
        try:
            message = Message(
                conversation_id=self.current_conversation.id,
                role=role,
                content=content,
                content_type=content_type,
                extra_data=extra_data,
                timestamp=datetime.utcnow()
            )
            session.add(message)
            session.commit()
            
            self.message_count += 1
            
            # Add to conversation history for API
            self.conversation_history.append({
                "role": role,
                "content": content
            })
            
            # Check if we should extract facts
            if self.message_count % config.FACT_EXTRACTION_INTERVAL == 0:
                self.extract_facts()
            
        finally:
            session.close()
    
    def get_system_instructions(self) -> str:
        """
        Generate system instructions with user context (up to 100k tokens per Infoplan.md).
        
        Returns:
            System instructions string
        """
        if not self.current_user:
            return "You are Ambit, a friendly AI assistant."
        
        # Build comprehensive user context
        from backend.utils.memory_manager import memory_manager
        
        context_parts = [
            "You are Ambit, a friendly AI assistant with facial recognition and personalized memory.",
            f"\n=== Current User Profile ===",
            f"Name: {self.current_user.name}",
        ]
        
        if self.current_user.age:
            context_parts.append(f"Age: {self.current_user.age}")
        
        if self.current_user.interests:
            context_parts.append(f"Interests: {', '.join(self.current_user.interests)}")
        
        # Add comprehensive facts using memory manager (loads up to 100 facts organized by category)
        user_context = memory_manager.load_user_context(self.current_user, max_tokens=config.MAX_CONTEXT_TOKENS)
        context_parts.append(f"\n{user_context}")
        
        # Add recent conversation history from previous sessions
        session = db.get_session()
        try:
            # Get recent messages from past conversations (last 50 messages for context)
            from backend.models import Message
            past_messages = session.query(Message).join(Conversation).filter(
                Conversation.user_id == self.current_user.id,
                Conversation.ended_at.isnot(None)  # Only completed conversations
            ).order_by(Message.timestamp.desc()).limit(50).all()
            
            if past_messages:
                context_parts.append("\n=== Recent Conversation History ===")
                # Reverse to show chronologically
                for msg in reversed(past_messages):
                    if msg.role in ["user", "assistant"]:
                        context_parts.append(f"{msg.role}: {msg.content[:200]}")  # Truncate long messages
        finally:
            session.close()
        
        return "\n".join(context_parts)
    
    def chat(self, user_input: str, stream: bool = True) -> Generator[str, None, None]:
        """
        Send message to AI and get response.
        
        Args:
            user_input: User's message
            stream: Whether to stream the response
            
        Yields:
            Response chunks if streaming, or full response
        """
        try:
            # Add user message
            self.add_message("user", user_input)
            
            # Get system instructions
            instructions = self.get_system_instructions()
            
            # Prepare input
            input_messages = [{"role": "user", "content": user_input}]
            
            # Call OpenAI Responses API
            if stream:
                response_stream = self.client.responses.create(
                    model=config.OPENAI_MODEL,
                    reasoning={"effort": "low"},
                    text={"verbosity": "medium"},
                    instructions=instructions,
                    input=input_messages,
                    tools=self.get_function_tools(),
                    stream=True,
                    store=True
                )
                
                # Stream response
                full_response = ""
                for event in response_stream:
                    if hasattr(event, 'type'):
                        if event.type == "response.output_text.delta":
                            chunk = event.delta if hasattr(event, 'delta') else ""
                            full_response += chunk
                            yield chunk
                        elif event.type == "response.function_call":
                            # Handle function call
                            result = self.handle_function_call(event)
                            if result:
                                yield result
                
                # Save assistant response
                if full_response:
                    self.add_message("assistant", full_response)
            else:
                response = self.client.responses.create(
                    model=config.OPENAI_MODEL,
                    reasoning={"effort": "low"},
                    text={"verbosity": "medium"},
                    instructions=instructions,
                    input=input_messages,
                    tools=self.get_function_tools(),
                    store=True
                )
                
                # Get response text
                response_text = response.output_text if hasattr(response, 'output_text') else ""
                
                # Save assistant response
                self.add_message("assistant", response_text)
                
                yield response_text
                
        except Exception as e:
            logger.error(f"Chat error: {e}")
            yield f"Error: {str(e)}"
    
    def get_function_tools(self) -> List[Dict]:
        """
        Get function tools for AI.
        
        Returns:
            List of function tool definitions
        """
        return [
            {
                "type": "function",
                "name": "make_image",
                "description": "Generate an image from a text prompt",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "prompt": {
                            "type": "string",
                            "description": "Detailed description of the image to generate"
                        }
                    },
                    "required": ["prompt"]
                }
            },
            {
                "type": "function",
                "name": "make_song",
                "description": "Generate a complete music track from a text prompt",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "prompt": {
                            "type": "string",
                            "description": "Description of the music to generate (style, mood, instruments, lyrics)"
                        },
                        "duration": {
                            "type": "integer",
                            "description": "Duration in seconds (10-300)"
                        }
                    },
                    "required": ["prompt"]
                }
            },
            {
                "type": "function",
                "name": "speak_expressive",
                "description": "Speak with expressive emotions and tones",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Text to speak"
                        },
                        "emotion": {
                            "type": "string",
                            "description": "Emotion tag: excited, whispering, laughing, sad, etc."
                        }
                    },
                    "required": ["text"]
                }
            }
        ]
    
    def handle_function_call(self, function_call) -> Optional[str]:
        """
        Handle function call from AI.
        
        Args:
            function_call: Function call object from OpenAI
            
        Returns:
            Result message or None
        """
        try:
            function_name = function_call.name
            arguments = json.loads(function_call.arguments)
            
            logger.info(f"Function call: {function_name} with args: {arguments}")
            
            if function_name == "make_image":
                return self.make_image(arguments.get("prompt"))
            elif function_name == "make_song":
                return self.make_song(arguments.get("prompt"), arguments.get("duration", 60))
            elif function_name == "speak_expressive":
                return self.speak_expressive(arguments.get("text"), arguments.get("emotion"))
            
        except Exception as e:
            logger.error(f"Function call error: {e}")
            return None
    
    def make_image(self, prompt: str) -> str:
        """Generate image using OpenAI Image API."""
        try:
            result = self.client.images.generate(
                model=config.OPENAI_IMAGE_MODEL,
                prompt=prompt,
                size="1024x1024",
                quality="standard",
                n=1
            )
            
            # Get base64 image data
            image_b64 = result.data[0].b64_json
            image_bytes = base64.b64decode(image_b64)
            
            # Save image to user-specific folder
            filepath = storage_service.save_image(self.current_user.id, image_bytes, prompt)
            
            # Save asset record to database
            from backend.models import Asset
            session = db.get_session()
            try:
                asset = Asset(
                    user_id=self.current_user.id,
                    asset_type="image",
                    file_path=filepath,
                    prompt=prompt,
                    created_at=datetime.utcnow()
                )
                session.add(asset)
                session.commit()
            finally:
                session.close()
            
            # Add to conversation
            self.add_message("assistant", f"Generated image: {prompt}", "image", {"path": filepath})
            
            return f"Image generated and saved to {filepath}"
            
        except Exception as e:
            logger.error(f"Image generation error: {e}")
            return f"Failed to generate image: {str(e)}"
    
    def make_song(self, prompt: str, duration: int = 60) -> str:
        """Generate music using ElevenLabs Eleven Music API."""
        try:
            from elevenlabs.client import ElevenLabs
            from backend.models import Asset
            
            elevenlabs = ElevenLabs(api_key=config.ELEVENLABS_API_KEY)
            
            # TODO: Implement ElevenLabs Music API when available
            # For now, this is a placeholder showing the expected flow
            logger.warning("Music generation API not fully implemented yet - awaiting ElevenLabs Eleven Music API")
            
            # When implemented, follow this pattern:
            # 1. Generate music with elevenlabs.music.generate(prompt=prompt, duration=duration)
            # 2. Save to user-specific folder: filepath = storage_service.save_music(self.current_user.id, audio_data, prompt)
            # 3. Track in database:
            #    asset = Asset(user_id=self.current_user.id, asset_type="audio", 
            #                  file_path=filepath, prompt=prompt, created_at=datetime.utcnow())
            # 4. Add to conversation
            
            return "Music generation feature coming soon! (ElevenLabs Eleven Music API integration pending)"
            
        except Exception as e:
            logger.error(f"Music generation error: {e}")
            return f"Failed to generate music: {str(e)}"
    
    def speak_expressive(self, text: str, emotion: str = None) -> str:
        """Speak with expressive emotion."""
        try:
            from backend.services.audio_service import audio_service
            
            audio_service.expressive_speech(text, emotion)
            
            return f"Speaking expressively: {text}"
            
        except Exception as e:
            logger.error(f"Expressive speech error: {e}")
            return f"Failed to speak expressively: {str(e)}"
    
    def extract_facts(self):
        """Extract facts from recent conversation."""
        if not self.current_user or not self.conversation_history:
            return
        
        try:
            # Get recent messages
            recent_messages = self.conversation_history[-20:]
            conversation_text = "\n".join([
                f"{msg['role']}: {msg['content']}" 
                for msg in recent_messages
            ])
            
            # Use GPT to extract facts
            prompt = f"""Extract important facts about the user from this conversation. 
Focus on: likes, dislikes, birthday, projects, relationships, personal information.
Return as JSON array with format: [{{"category": "like", "fact": "..."}}, ...]

Conversation:
{conversation_text}
"""
            
            response = self.client.responses.create(
                model=config.OPENAI_MODEL,
                reasoning={"effort": "low"},
                input=prompt
            )
            
            # Parse facts and save to database
            facts_text = response.output_text if hasattr(response, 'output_text') else ""
            
            # Try to parse as JSON
            try:
                facts_data = json.loads(facts_text)
                session = db.get_session()
                try:
                    for fact_item in facts_data:
                        fact = Fact(
                            user_id=self.current_user.id,
                            category=fact_item.get("category", "general"),
                            fact_text=fact_item.get("fact", ""),
                            extracted_at=datetime.utcnow(),
                            last_mentioned=datetime.utcnow()
                        )
                        session.add(fact)
                    session.commit()
                    logger.info(f"Extracted {len(facts_data)} facts")
                finally:
                    session.close()
            except json.JSONDecodeError:
                logger.warning("Failed to parse extracted facts as JSON")
                
        except Exception as e:
            logger.error(f"Fact extraction error: {e}")


# Global AI service instance
ai_service = AIService()

