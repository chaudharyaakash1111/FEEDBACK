from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, JSON, func, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timedelta
from typing import Optional, List
import os
import json
import redis
from jose import jwt, JWTError
from transformers import pipeline
import logging
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import sentry_sdk
try:
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    SENTRY_AVAILABLE = True
except ImportError:
    SENTRY_AVAILABLE = False
    FastApiIntegration = None

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Sentry setup
if os.getenv("SENTRY_DSN") and SENTRY_AVAILABLE:
    sentry_sdk.init(
        dsn=os.getenv("SENTRY_DSN"),
        integrations=[FastApiIntegration()] if FastApiIntegration else [],
        traces_sample_rate=0.1,
    )

# Environment variables
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./bhiv.db")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")
SUPABASE_URL = os.getenv("SUPABASE_URL")

# Database setup
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Check if we're using SQLite and modify engine options accordingly
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
    # Remove the sslmode parameter for SQLite

# Redis setup
try:
    redis_client = redis.from_url(REDIS_URL, decode_responses=True)
except Exception as e:
    logger.warning(f"Could not connect to Redis: {str(e)}")
    redis_client = None

# Prometheus metrics
request_count = Counter('analytics_requests_total', 'Total analytics requests', ['endpoint', 'status'])
request_duration = Histogram('analytics_request_duration_seconds', 'Request duration', ['endpoint'])
feedback_processed = Counter('feedback_processed_total', 'Total feedback processed')

# Models
class Feedback(Base):
    __tablename__ = "feedback"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False, index=True)
    content_id = Column(String, nullable=False, index=True)
    rating = Column(Float, nullable=True)
    comment = Column(Text, nullable=True)
    sentiment_score = Column(Float, nullable=True)
    sentiment_label = Column(String, nullable=True)
    view_time = Column(Float, nullable=True)  # in seconds
    clicked = Column(Integer, default=0)  # 0 or 1 for CTR
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

class AnalyticsMetric(Base):
    __tablename__ = "analytics_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    metric_type = Column(String, nullable=False, index=True)  # 'avg_rating', 'ctr', 'sentiment_dist'
    value = Column(JSON, nullable=False)
    filters = Column(JSON, nullable=True)
    computed_at = Column(DateTime, default=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    action = Column(String, nullable=False)
    resource_id = Column(String, nullable=True)
    details = Column(JSON, nullable=True)

# Create tables
Base.metadata.create_all(bind=engine)

# Create trigger function and trigger for feedback notifications
try:
    with engine.connect() as conn:
        # Only create triggers if we're using PostgreSQL
        if DATABASE_URL.startswith("postgresql"):
            # Create trigger function
            conn.execute(text("""
                CREATE OR REPLACE FUNCTION notify_feedback_inserted()
                RETURNS TRIGGER AS $$
                BEGIN
                    PERFORM pg_notify('feedback_inserted', NEW.id::text);
                    RETURN NEW;
                END;
                $$ LANGUAGE plpgsql;
            """))
            
            # Create trigger
            conn.execute(text("""
                DROP TRIGGER IF EXISTS feedback_inserted_trigger ON feedback;
                CREATE TRIGGER feedback_inserted_trigger
                AFTER INSERT ON feedback
                FOR EACH ROW
                EXECUTE FUNCTION notify_feedback_inserted();
            """))
            
            conn.commit()
except Exception as e:
    logger.warning(f"Could not create feedback notification trigger: {str(e)}")

# FastAPI app
app = FastAPI(title="Bhiv Analytics API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware
from collections import defaultdict
import time

# Simple in-memory rate limiting (in production, use Redis)
rate_limit_storage = defaultdict(list)
RATE_LIMIT = 100  # requests
RATE_LIMIT_WINDOW = 60  # seconds

def rate_limit_middleware(request: Request):
    client_ip = request.client.host
    now = time.time()
    
    # Remove old requests outside the window
    rate_limit_storage[client_ip] = [
        req_time for req_time in rate_limit_storage[client_ip]
        if now - req_time < RATE_LIMIT_WINDOW
    ]
    
    # Check if limit exceeded
    if len(rate_limit_storage[client_ip]) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    # Add current request
    rate_limit_storage[client_ip].append(now)

# Sentiment analysis pipeline (lazy load)
sentiment_analyzer = None

def get_sentiment_analyzer():
    global sentiment_analyzer
    if sentiment_analyzer is None:
        sentiment_analyzer = pipeline(
            "sentiment-analysis",
            model="distilbert-base-uncased-finetuned-sst-2-english",
            device=-1  # CPU
        )
    return sentiment_analyzer

# Database dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Auth dependency
def verify_token(request: Request):
    """Verify Supabase JWT token"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = auth_header.split(" ")[1]
    
    try:
        payload = jwt.decode(
            token,
            SUPABASE_JWT_SECRET,
            algorithms=["HS256"],
            options={"verify_aud": False}
        )
        return payload
    except JWTError as e:
        logger.error(f"JWT verification failed: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")

# Audit logging helper
def log_audit(db: Session, user_id: str, action: str, resource_id: str = None, details: dict = None):
    """Create audit log entry"""
    audit_entry = {
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat(),
        "action": action,
        "resource_id": resource_id,
        "details": details
    }
    
    # Log to stdout for ingestion
    logger.info(json.dumps(audit_entry))
    
    # Store in database
    audit = AuditLog(
        user_id=user_id,
        timestamp=datetime.utcnow(),
        action=action,
        resource_id=resource_id,
        details=details
    )
    db.add(audit)
    db.commit()

# Sentiment analysis function
def analyze_sentiment(text: str) -> dict:
    """Analyze sentiment of text"""
    try:
        if not text or len(text.strip()) == 0:
            return {"label": "neutral", "score": 0.5}
        
        analyzer = get_sentiment_analyzer()
        result = analyzer(text[:512])[0]  # Truncate to model max length
        
        # Convert to our format
        sentiment_map = {
            "POSITIVE": "positive",
            "NEGATIVE": "negative"
        }
        
        return {
            "label": sentiment_map.get(result["label"], "neutral"),
            "score": result["score"]
        }
    except Exception as e:
        logger.error(f"Error analyzing sentiment: {str(e)}")
        # Return neutral sentiment in case of error
        return {"label": "neutral", "score": 0.5}

# Analytics computation functions
def compute_avg_rating(db: Session, start_date: datetime, end_date: datetime, 
                       content_type: str = None, user_cohort: str = None) -> float:
    """Compute average rating"""
    query = db.query(Feedback).filter(
        Feedback.created_at >= start_date,
        Feedback.created_at <= end_date,
        Feedback.rating.isnot(None)
    )
    
    if content_type:
        query = query.filter(Feedback.content_id.like(f"{content_type}%"))
    
    feedbacks = query.all()
    if not feedbacks:
        return 0.0
    
    return sum(f.rating for f in feedbacks) / len(feedbacks)

def compute_ctr(db: Session, start_date: datetime, end_date: datetime,
                content_type: str = None) -> float:
    """Compute click-through rate"""
    query = db.query(Feedback).filter(
        Feedback.created_at >= start_date,
        Feedback.created_at <= end_date
    )
    
    if content_type:
        query = query.filter(Feedback.content_id.like(f"{content_type}%"))
    
    feedbacks = query.all()
    if not feedbacks:
        return 0.0
    
    clicks = sum(1 for f in feedbacks if f.clicked == 1)
    return clicks / len(feedbacks) if feedbacks else 0.0

def compute_avg_view_time(db: Session, start_date: datetime, end_date: datetime,
                          content_type: str = None) -> float:
    """Compute average view time"""
    query = db.query(Feedback).filter(
        Feedback.created_at >= start_date,
        Feedback.created_at <= end_date,
        Feedback.view_time.isnot(None)
    )
    
    if content_type:
        query = query.filter(Feedback.content_id.like(f"{content_type}%"))
    
    feedbacks = query.all()
    if not feedbacks:
        return 0.0
    
    return sum(f.view_time for f in feedbacks) / len(feedbacks)

def compute_sentiment_distribution(db: Session, start_date: datetime, end_date: datetime,
                                   content_type: str = None) -> dict:
    """Compute sentiment distribution"""
    query = db.query(Feedback).filter(
        Feedback.created_at >= start_date,
        Feedback.created_at <= end_date,
        Feedback.sentiment_label.isnot(None)
    )
    
    if content_type:
        query = query.filter(Feedback.content_id.like(f"{content_type}%"))
    
    feedbacks = query.all()
    if not feedbacks:
        return {"positive": 0, "negative": 0, "neutral": 0}
    
    distribution = {"positive": 0, "negative": 0, "neutral": 0}
    for f in feedbacks:
        label = f.sentiment_label.lower()
        if label in distribution:
            distribution[label] += 1
    
    total = len(feedbacks)
    return {k: round(v / total * 100, 2) for k, v in distribution.items()}

def get_top_content(db: Session, start_date: datetime, end_date: datetime, limit: int = 10) -> List[dict]:
    """Get top-performing content by rating"""
    results = db.query(
        Feedback.content_id,
        func.avg(Feedback.rating).label('avg_rating'),
        func.count(Feedback.id).label('feedback_count')
    ).filter(
        Feedback.created_at >= start_date,
        Feedback.created_at <= end_date,
        Feedback.rating.isnot(None)
    ).group_by(
        Feedback.content_id
    ).order_by(
        func.avg(Feedback.rating).desc()
    ).limit(limit).all()
    
    return [
        {
            "content_id": r.content_id,
            "avg_rating": round(r.avg_rating, 2),
            "feedback_count": r.feedback_count
        }
        for r in results
    ]

# API Endpoints
@app.get("/")
def root():
    return {"service": "Bhiv Analytics API", "version": "1.0.0", "status": "healthy"}

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Check database
        db.execute("SELECT 1")
        
        # Check Redis
        redis_client.ping()
        
        return {"status": "healthy", "database": "ok", "redis": "ok"}
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "error": str(e)}
        )

@app.get("/metrics")
def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest()

@app.post("/bhiv/feedback")
def submit_feedback(
    content_id: str,
    rating: Optional[float] = None,
    comment: Optional[str] = None,
    view_time: Optional[float] = None,
    clicked: Optional[int] = 0,
    user_token: dict = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Submit feedback with sentiment analysis"""
    # Apply rate limiting
    # rate_limit_middleware(request)  # Uncomment in production with proper request object
    
    user_id = user_token.get("sub")
    
    # Analyze sentiment if comment provided
    sentiment_label = None
    sentiment_score = None
    if comment:
        sentiment = analyze_sentiment(comment)
        sentiment_label = sentiment["label"]
        sentiment_score = sentiment["score"]
    
    # Create feedback entry
    feedback = Feedback(
        user_id=user_id,
        content_id=content_id,
        rating=rating,
        comment=comment,
        sentiment_score=sentiment_score,
        sentiment_label=sentiment_label,
        view_time=view_time,
        clicked=clicked,
        created_at=datetime.utcnow()
    )
    
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    
    # Increment counter
    feedback_processed.inc()
    
    # Audit log
    log_audit(db, user_id, "submit_feedback", content_id, {
        "rating": rating,
        "has_comment": bool(comment),
        "sentiment": sentiment_label
    })
    
    # Invalidate cache
    cache_keys = redis_client.keys("analytics:*")
    if cache_keys:
        redis_client.delete(*cache_keys)
    
    return {
        "id": feedback.id,
        "content_id": content_id,
        "sentiment": sentiment_label,
        "created_at": feedback.created_at.isoformat()
    }

@app.get("/bhiv/analytics")
def get_analytics(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    content_type: Optional[str] = Query(None, description="Filter by content type"),
    user_cohort: Optional[str] = Query(None, description="Filter by user cohort"),
    user_token: dict = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Get analytics dashboard data"""
    with request_duration.labels(endpoint='analytics').time():
        user_id = user_token.get("sub")
        
        # Parse dates
        if start_date:
            start = datetime.fromisoformat(start_date)
        else:
            start = datetime.utcnow() - timedelta(days=30)
        
        if end_date:
            end = datetime.fromisoformat(end_date)
        else:
            end = datetime.utcnow()
        
        # Create cache key
        cache_key = f"analytics:{start.date()}:{end.date()}:{content_type or 'all'}:{user_cohort or 'all'}"
        
        # Check cache
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    request_count.labels(endpoint='analytics', status='cache_hit').inc()
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Failed to get data from Redis cache: {str(e)}")
        
        # Compute metrics
        try:
            avg_rating = compute_avg_rating(db, start, end, content_type, user_cohort)
            ctr = compute_ctr(db, start, end, content_type)
            avg_view_time = compute_avg_view_time(db, start, end, content_type)
            sentiment_dist = compute_sentiment_distribution(db, start, end, content_type)
            top_content = get_top_content(db, start, end)
            
            # Total feedback count
            feedback_count = db.query(Feedback).filter(
                Feedback.created_at >= start,
                Feedback.created_at <= end
            ).count()
            
            response = {
                "period": {
                    "start": start.isoformat(),
                    "end": end.isoformat()
                },
                "metrics": {
                    "avg_rating": round(avg_rating, 2),
                    "ctr": round(ctr * 100, 2),  # as percentage
                    "avg_view_time_seconds": round(avg_view_time, 2),
                    "total_feedback_count": feedback_count
                },
                "sentiment_distribution": sentiment_dist,
                "top_performing_content": top_content,
                "filters": {
                    "content_type": content_type,
                    "user_cohort": user_cohort
                }
            }
            
            # Cache for 2-4 minutes (randomized to distribute load)
            if redis_client:
                try:
                    import random
                    cache_ttl = random.randint(120, 240)  # 2-4 minutes
                    redis_client.setex(cache_key, cache_ttl, json.dumps(response))
                except Exception as e:
                    logger.warning(f"Failed to cache data in Redis: {str(e)}")
            
            # Audit log
            log_audit(db, user_id, "view_analytics", None, {
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "content_type": content_type
            })
            
            request_count.labels(endpoint='analytics', status='success').inc()
            return response
            
        except Exception as e:
            request_count.labels(endpoint='analytics', status='error').inc()
            logger.error(f"Analytics computation error: {str(e)}")
            raise HTTPException(status_code=500, detail="Error computing analytics")

@app.get("/bhiv/analytics/timeseries")
def get_timeseries_analytics(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    granularity: str = Query("daily", regex="^(hourly|daily|weekly)$"),
    metric: str = Query("avg_rating", regex="^(avg_rating|ctr|avg_view_time|feedback_count)$"),
    user_token: dict = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """Get time-series analytics data"""
    user_id = user_token.get("sub")
    
    # Parse dates
    if start_date:
        start = datetime.fromisoformat(start_date)
    else:
        start = datetime.utcnow() - timedelta(days=30)
    
    if end_date:
        end = datetime.fromisoformat(end_date)
    else:
        end = datetime.utcnow()
    
    # Determine time bucket
    if granularity == "hourly":
        time_bucket = func.date_trunc('hour', Feedback.created_at)
    elif granularity == "daily":
        time_bucket = func.date_trunc('day', Feedback.created_at)
    else:  # weekly
        time_bucket = func.date_trunc('week', Feedback.created_at)
    
    # Build query based on metric
    if metric == "avg_rating":
        results = db.query(
            time_bucket.label('bucket'),
            func.avg(Feedback.rating).label('value')
        ).filter(
            Feedback.created_at >= start,
            Feedback.created_at <= end,
            Feedback.rating.isnot(None)
        ).group_by('bucket').order_by('bucket').all()
    
    elif metric == "feedback_count":
        results = db.query(
            time_bucket.label('bucket'),
            func.count(Feedback.id).label('value')
        ).filter(
            Feedback.created_at >= start,
            Feedback.created_at <= end
        ).group_by('bucket').order_by('bucket').all()
    
    elif metric == "ctr":
        results = db.query(
            time_bucket.label('bucket'),
            (func.sum(Feedback.clicked).cast(Float) / func.count(Feedback.id) * 100).label('value')
        ).filter(
            Feedback.created_at >= start,
            Feedback.created_at <= end
        ).group_by('bucket').order_by('bucket').all()
    
    else:  # avg_view_time
        results = db.query(
            time_bucket.label('bucket'),
            func.avg(Feedback.view_time).label('value')
        ).filter(
            Feedback.created_at >= start,
            Feedback.created_at <= end,
            Feedback.view_time.isnot(None)
        ).group_by('bucket').order_by('bucket').all()
    
    timeseries = [
        {
            "timestamp": r.bucket.isoformat(),
            "value": round(float(r.value), 2) if r.value else 0.0
        }
        for r in results
    ]
    
    # Audit log
    log_audit(db, user_id, "view_timeseries", None, {
        "metric": metric,
        "granularity": granularity
    })
    
    return {
        "metric": metric,
        "granularity": granularity,
        "period": {
            "start": start.isoformat(),
            "end": end.isoformat()
        },
        "data": timeseries
    }

@app.delete("/bhiv/feedback/{feedback_id}")
def delete_feedback(
    feedback_id: int,
    user_token: dict = Depends(verify_token),
    db: Session = Depends(get_db)
):
    """GDPR-compliant deletion of feedback data"""
    user_id = user_token.get("sub")
    
    # Find the feedback entry
    feedback = db.query(Feedback).filter(
        Feedback.id == feedback_id,
        Feedback.user_id == user_id  # Ensure user can only delete their own feedback
    ).first()
    
    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found or not authorized")
    
    # Store information for audit log before deletion
    feedback_content_id = feedback.content_id
    
    # Delete the feedback entry
    db.delete(feedback)
    db.commit()
    
    # Audit log
    log_audit(db, user_id, "delete_feedback", str(feedback_id), {
        "content_id": feedback_content_id
    })
    
    # Invalidate cache
    cache_keys = redis_client.keys("analytics:*")
    if cache_keys:
        redis_client.delete(*cache_keys)
    
    return {"message": "Feedback deleted successfully"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)