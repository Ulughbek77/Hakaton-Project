from sqlalchemy import Column, String, Integer, DateTime, Boolean, Text, Float, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="analyst")
    created_at = Column(DateTime, default=datetime.utcnow)

class Case(Base):
    __tablename__ = "cases"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_number = Column(String(50), unique=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(String(50), default="open")
    created_at = Column(DateTime, default=datetime.utcnow)

class DemoPost(Base):
    __tablename__ = "demo_posts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    author_handle = Column(String(100), nullable=False)
    caption_text = Column(Text, nullable=False)
    image_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

class Message(Base):
    __tablename__ = "messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_id = Column(UUID(as_uuid=True), ForeignKey("cases.id"))
    demo_post_id = Column(UUID(as_uuid=True), ForeignKey("demo_posts.id"), nullable=True)
    
    # Content
    content = Column(Text, nullable=False)
    source_platform = Column(String(100))
    author_identifier = Column(String(255))
    
    # Analysis results
    classification = Column(String(100))
    risk_score = Column(Integer)
    confidence_score = Column(Float)
    
    # Detection details
    detected_keywords = Column(JSON)
    code_words = Column(JSON)
    suspicious_patterns = Column(JSON)
    explanation = Column(Text)
    recommendations = Column(Text)
    
    # Metadata
    vector_id = Column(String(255))
    analyzed_at = Column(DateTime, default=datetime.utcnow)
    
class SlangTerm(Base):
    __tablename__ = "slang_terms"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    term = Column(String(255), nullable=False)
    category = Column(String(100))
    meaning = Column(Text)
    severity = Column(String(20))
    verified = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)