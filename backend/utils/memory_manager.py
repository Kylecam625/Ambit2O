"""Memory management for context and fact extraction."""

import logging
import json
from typing import List, Dict
from datetime import datetime
from openai import OpenAI
from backend.config import config
from backend.database import db
from backend.models import User, Fact

logger = logging.getLogger(__name__)


class MemoryManager:
    """Manages user memory, facts, and context."""
    
    def __init__(self):
        """Initialize memory manager."""
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
    
    def extract_facts_from_conversation(
        self,
        user_id: int,
        messages: List[Dict[str, str]]
    ) -> List[Fact]:
        """
        Extract facts from conversation messages.
        
        Args:
            user_id: User ID
            messages: List of conversation messages
            
        Returns:
            List of extracted Fact objects
        """
        try:
            # Format conversation
            conversation_text = "\n".join([
                f"{msg['role']}: {msg['content']}"
                for msg in messages
            ])
            
            # Create extraction prompt
            prompt = f"""Analyze this conversation and extract important personal facts about the user.
            
Focus on:
- Likes and preferences
- Dislikes
- Personal information (birthday, location, occupation, etc.)
- Current projects or goals
- Relationships (family, friends, pets)
- Habits and routines
- Opinions and beliefs

Return ONLY a JSON array in this exact format:
[
  {{"category": "like", "fact": "enjoys hiking"}},
  {{"category": "project", "fact": "building a mobile app"}},
  {{"category": "birthday", "fact": "birthday is June 15th"}}
]

Conversation:
{conversation_text}

JSON array:"""
            
            # Call GPT for extraction
            response = self.client.responses.create(
                model=config.OPENAI_MODEL,
                reasoning={"effort": "low"},
                text={"verbosity": "low"},
                input=prompt
            )
            
            # Parse response
            response_text = response.output_text if hasattr(response, 'output_text') else ""
            
            # Extract JSON from response
            facts_data = self._parse_facts_json(response_text)
            
            # Create Fact objects
            facts = []
            session = db.get_session()
            try:
                for fact_item in facts_data:
                    fact = Fact(
                        user_id=user_id,
                        category=fact_item.get("category", "general"),
                        fact_text=fact_item.get("fact", ""),
                        confidence=1.0,
                        extracted_at=datetime.utcnow(),
                        last_mentioned=datetime.utcnow(),
                        is_duplicate=0
                    )
                    session.add(fact)
                    facts.append(fact)
                
                session.commit()
                logger.info(f"Extracted {len(facts)} facts for user {user_id}")
                
                return facts
                
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"Fact extraction error: {e}")
            return []
    
    def _parse_facts_json(self, text: str) -> List[Dict]:
        """Parse facts from JSON text."""
        try:
            # Try to find JSON array in text
            start = text.find('[')
            end = text.rfind(']') + 1
            
            if start >= 0 and end > start:
                json_text = text[start:end]
                return json.loads(json_text)
            
            # Try parsing whole text
            return json.loads(text)
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}")
            return []
    
    def load_user_context(self, user: User, max_tokens: int = None) -> str:
        """
        Load user context for AI instructions.
        
        Args:
            user: User object
            max_tokens: Maximum tokens to use (default from config)
            
        Returns:
            Formatted context string
        """
        if max_tokens is None:
            max_tokens = config.MAX_CONTEXT_TOKENS
        
        context_parts = [
            f"User: {user.name}",
        ]
        
        if user.age:
            context_parts.append(f"Age: {user.age}")
        
        if user.interests:
            context_parts.append(f"Interests: {', '.join(user.interests)}")
        
        # Get facts
        session = db.get_session()
        try:
            facts = session.query(Fact).filter(
                Fact.user_id == user.id,
                Fact.is_duplicate == 0
            ).order_by(
                Fact.last_mentioned.desc()
            ).limit(100).all()
            
            if facts:
                context_parts.append("\nKnown facts:")
                
                # Group facts by category
                facts_by_category = {}
                for fact in facts:
                    if fact.category not in facts_by_category:
                        facts_by_category[fact.category] = []
                    facts_by_category[fact.category].append(fact.fact_text)
                
                # Format facts
                for category, fact_list in facts_by_category.items():
                    context_parts.append(f"\n{category.title()}:")
                    for fact_text in fact_list[:20]:  # Limit per category
                        context_parts.append(f"  - {fact_text}")
            
            return "\n".join(context_parts)
            
        finally:
            session.close()
    
    def deduplicate_facts(self, user_id: int):
        """
        Remove duplicate facts for a user.
        
        Args:
            user_id: User ID
        """
        try:
            session = db.get_session()
            try:
                # Get all facts for user
                facts = session.query(Fact).filter(
                    Fact.user_id == user_id,
                    Fact.is_duplicate == 0
                ).all()
                
                if len(facts) < 2:
                    return
                
                # Compare each pair
                marked_as_duplicate = set()
                
                for i, fact1 in enumerate(facts):
                    if fact1.id in marked_as_duplicate:
                        continue
                    
                    for fact2 in facts[i+1:]:
                        if fact2.id in marked_as_duplicate:
                            continue
                        
                        # Check similarity
                        if self._are_facts_similar(fact1.fact_text, fact2.fact_text):
                            # Mark newer one as duplicate
                            if fact1.extracted_at < fact2.extracted_at:
                                fact2.is_duplicate = 1
                                marked_as_duplicate.add(fact2.id)
                            else:
                                fact1.is_duplicate = 1
                                marked_as_duplicate.add(fact1.id)
                                break
                
                session.commit()
                logger.info(f"Marked {len(marked_as_duplicate)} duplicate facts for user {user_id}")
                
            finally:
                session.close()
                
        except Exception as e:
            logger.error(f"Deduplication error: {e}")
    
    def _are_facts_similar(self, fact1: str, fact2: str) -> bool:
        """
        Check if two facts are similar (simple string comparison).
        
        Args:
            fact1: First fact text
            fact2: Second fact text
            
        Returns:
            True if facts are similar
        """
        # Simple similarity check
        fact1_lower = fact1.lower().strip()
        fact2_lower = fact2.lower().strip()
        
        # Exact match
        if fact1_lower == fact2_lower:
            return True
        
        # Substring match (one contains the other)
        if fact1_lower in fact2_lower or fact2_lower in fact1_lower:
            return True
        
        # Word overlap
        words1 = set(fact1_lower.split())
        words2 = set(fact2_lower.split())
        overlap = len(words1 & words2) / max(len(words1), len(words2))
        
        return overlap > 0.7


# Global memory manager instance
memory_manager = MemoryManager()

