from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID

class Token(BaseModel):
    access_token: str
    token_type: str

class UserLogin(BaseModel):
    username: str
    password: str

class DemoPostResponse(BaseModel):
    id: UUID
    author_handle: str
    caption_text: str
    image_url: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

class AnalysisRequest(BaseModel):
    post_id: Optional[UUID] = None
    content: Optional[str] = None

class BatchAnalysisRequest(BaseModel):
    post_ids: Optional[List[UUID]] = None  # If None, analyze all

class DetectedKeyword(BaseModel):
    word: str
    category: str
    evidence: str

class CodeWord(BaseModel):
    term: str
    likely_meaning: str
    confidence: str

class AnalysisResult(BaseModel):
    id: UUID
    post_id: Optional[UUID]
    classification: str
    risk_score: int
    confidence_score: float
    detected_keywords: List[DetectedKeyword]
    code_words: List[CodeWord]
    suspicious_patterns: List[str]
    explanation: str
    recommendations: str
    analyzed_at: datetime

class BatchAnalysisProgress(BaseModel):
    current: int
    total: int
    status: str
    results: List[AnalysisResult]

class MessageHistory(BaseModel):
    id: UUID
    content: str
    classification: str
    risk_score: int
    analyzed_at: datetime
    author_identifier: Optional[str]
    
    class Config:
        from_attributes = True