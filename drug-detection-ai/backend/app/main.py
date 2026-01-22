from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from datetime import timedelta
from typing import List
from app.config import settings
from app.database import get_db, init_db
from app.models import User, DemoPost, Message, Case
from app.schemas import (
    Token, UserLogin, DemoPostResponse, AnalysisRequest,
    BatchAnalysisRequest, AnalysisResult, BatchAnalysisProgress,
    MessageHistory
)
from app.auth import verify_password, create_access_token, get_current_user
from app.rag_engine import rag_engine

app = FastAPI(
    title=settings.APP_NAME,
    description="Law Enforcement Drug Advertisement Detection System",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    await init_db()
    print("✓ Database initialized")

# ============================================================================
# AUTH ENDPOINTS
# ============================================================================

@app.post("/api/auth/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """Login endpoint"""
    result = await db.execute(
        select(User).where(User.username == credentials.username)
    )
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

# ============================================================================
# DEMO POSTS ENDPOINTS
# ============================================================================

@app.get("/api/demo/posts", response_model=List[DemoPostResponse])
async def get_demo_posts(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all 20 demo posts"""
    result = await db.execute(
        select(DemoPost).order_by(DemoPost.created_at.desc())
    )
    posts = result.scalars().all()
    return posts

@app.get("/api/demo/posts/{post_id}", response_model=DemoPostResponse)
async def get_demo_post(
    post_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get single demo post"""
    result = await db.execute(
        select(DemoPost).where(DemoPost.id == post_id)
    )
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post

# ============================================================================
# ANALYSIS ENDPOINTS
# ============================================================================

@app.post("/api/analyze", response_model=AnalysisResult)
async def analyze_message(
    request: AnalysisRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Analyze a single message or post"""
    
    # Get content
    if request.post_id:
        result = await db.execute(
            select(DemoPost).where(DemoPost.id == request.post_id)
        )
        post = result.scalar_one_or_none()
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")
        content = post.caption_text
        author = post.author_handle
    elif request.content:
        content = request.content
        author = "manual_input"
        request.post_id = None
    else:
        raise HTTPException(status_code=400, detail="Provide post_id or content")
    
    # Analyze
    analysis = await rag_engine.analyze_message(content, request.post_id)
    
    # Get demo case
    case_result = await db.execute(
        select(Case).where(Case.case_number == "DEMO-001")
    )
    demo_case = case_result.scalar_one_or_none()
    
    # Save to database
    message = Message(
        case_id=demo_case.id if demo_case else None,
        demo_post_id=request.post_id,
        content=content,
        source_platform="instagram",
        author_identifier=author,
        classification=analysis.classification,
        risk_score=analysis.risk_score,
        confidence_score=analysis.confidence_score,
        detected_keywords=[kw.dict() for kw in analysis.detected_keywords],
        code_words=[cw.dict() for cw in analysis.code_words],
        suspicious_patterns=analysis.suspicious_patterns,
        explanation=analysis.explanation,
        recommendations=analysis.recommendations,
        vector_id=str(analysis.id)
    )
    db.add(message)
    await db.commit()
    
    return analysis

@app.post("/api/analyze/batch", response_model=BatchAnalysisProgress)
async def batch_analyze(
    request: BatchAnalysisRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Batch analyze posts"""
    
    # Get posts to analyze
    if request.post_ids:
        query = select(DemoPost).where(DemoPost.id.in_(request.post_ids))
    else:
        query = select(DemoPost).order_by(DemoPost.created_at.desc())
    
    result = await db.execute(query)
    posts = result.scalars().all()
    
    if not posts:
        raise HTTPException(status_code=404, detail="No posts found")
    
    # Get demo case
    case_result = await db.execute(
        select(Case).where(Case.case_number == "DEMO-001")
    )
    demo_case = case_result.scalar_one_or_none()
    
    # Analyze each post
    results = []
    for idx, post in enumerate(posts):
        analysis = await rag_engine.analyze_message(
            post.caption_text, 
            str(post.id)
        )
        
        # Save to database
        message = Message(
            case_id=demo_case.id if demo_case else None,
            demo_post_id=post.id,
            content=post.caption_text,
            source_platform="instagram",
            author_identifier=post.author_handle,
            classification=analysis.classification,
            risk_score=analysis.risk_score,
            confidence_score=analysis.confidence_score,
            detected_keywords=[kw.dict() for kw in analysis.detected_keywords],
            code_words=[cw.dict() for cw in analysis.code_words],
            suspicious_patterns=analysis.suspicious_patterns,
            explanation=analysis.explanation,
            recommendations=analysis.recommendations,
            vector_id=str(analysis.id)
        )
        db.add(message)
        results.append(analysis)
        
        print(f"Analyzed {idx + 1}/{len(posts)}: {post.author_handle} - Risk: {analysis.risk_score}")
    
    await db.commit()
    
    return BatchAnalysisProgress(
        current=len(posts),
        total=len(posts),
        status="completed",
        results=results
    )

# ============================================================================
# HISTORY ENDPOINTS
# ============================================================================

@app.get("/api/messages", response_model=List[MessageHistory])
async def get_messages(
    limit: int = 50,
    min_risk: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get analysis history"""
    query = select(Message).where(Message.risk_score >= min_risk)
    query = query.order_by(desc(Message.analyzed_at)).limit(limit)
    
    result = await db.execute(query)
    messages = result.scalars().all()
    return messages

@app.get("/api/messages/{message_id}")
async def get_message(
    message_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get single message analysis"""
    result = await db.execute(
        select(Message).where(Message.id == message_id)
    )
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    return message

# ============================================================================
# STATS ENDPOINTS
# ============================================================================

@app.get("/api/stats")
async def get_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get system statistics"""
    
    # Count messages by classification
    result = await db.execute(select(Message))
    messages = result.scalars().all()
    
    total = len(messages)
    high_risk = len([m for m in messages if m.risk_score >= 80])
    medium_risk = len([m for m in messages if 60 <= m.risk_score < 80])
    
    return {
        "total_analyzed": total,
        "high_risk_count": high_risk,
        "medium_risk_count": medium_risk,
        "slang_patterns": rag_engine.slang_collection.count(),
        "flagged_messages": rag_engine.messages_collection.count()
    }

# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/")
async def root():
    return {
        "service": settings.APP_NAME,
        "version": "1.0.0",
        "status": "operational",
        "anthropic_available": rag_engine.embedder is not None
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)