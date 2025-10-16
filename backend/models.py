"""Database models for Ambit 2.0."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Float
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class User(Base):
    """User profile model."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=True)
    interests = Column(JSON, default=list)  # List of interests
    face_embedding = Column(JSON, nullable=True)  # Face recognition embedding
    consent_given = Column(Integer, default=0)  # Boolean as int
    created_at = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    facts = relationship("Fact", back_populates="user", cascade="all, delete-orphan")
    assets = relationship("Asset", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, name='{self.name}')>"
    
    def to_dict(self):
        """Convert user to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "age": self.age,
            "interests": self.interests,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
        }


class Conversation(Base):
    """Conversation session model."""
    
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime, nullable=True)
    message_count = Column(Integer, default=0)
    
    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, user_id={self.user_id}, messages={self.message_count})>"


class Message(Base):
    """Message model for storing conversation history."""
    
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role = Column(String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = Column(Text, nullable=False)
    content_type = Column(String(20), default="text")  # 'text', 'image', 'audio', 'function_call'
    extra_data = Column(JSON, nullable=True)  # Additional data (file paths, function results, etc.)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        return f"<Message(id={self.id}, role='{self.role}', type='{self.content_type}')>"
    
    def to_dict(self):
        """Convert message to dictionary."""
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "role": self.role,
            "content": self.content,
            "content_type": self.content_type,
            "extra_data": self.extra_data,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class Fact(Base):
    """Extracted facts about users."""
    
    __tablename__ = "facts"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    category = Column(String(50), nullable=False)  # 'like', 'dislike', 'birthday', 'project', 'relationship', etc.
    fact_text = Column(Text, nullable=False)
    confidence = Column(Float, default=1.0)
    extracted_at = Column(DateTime, default=datetime.utcnow)
    last_mentioned = Column(DateTime, default=datetime.utcnow)
    is_duplicate = Column(Integer, default=0)  # Boolean as int
    
    # Relationships
    user = relationship("User", back_populates="facts")
    
    def __repr__(self):
        return f"<Fact(id={self.id}, user_id={self.user_id}, category='{self.category}')>"
    
    def to_dict(self):
        """Convert fact to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "category": self.category,
            "fact_text": self.fact_text,
            "confidence": self.confidence,
            "extracted_at": self.extracted_at.isoformat() if self.extracted_at else None,
        }


class Asset(Base):
    """Generated assets (images, songs, etc.)."""
    
    __tablename__ = "assets"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    asset_type = Column(String(20), nullable=False)  # 'image', 'audio'
    file_path = Column(String(500), nullable=False)
    prompt = Column(Text, nullable=True)
    extra_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="assets")
    
    def __repr__(self):
        return f"<Asset(id={self.id}, type='{self.asset_type}', path='{self.file_path}')>"
    
    def to_dict(self):
        """Convert asset to dictionary."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "asset_type": self.asset_type,
            "file_path": self.file_path,
            "prompt": self.prompt,
            "extra_data": self.extra_data,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

