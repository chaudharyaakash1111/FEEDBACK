#!/usr/bin/env python3
"""
Analytics Ingestion Worker
Subscribes to feedback events and computes analytics metrics
"""

import os
import time
import logging
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import SQLAlchemyError
import redis
import json
import select
import psycopg2

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Environment variables
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./bhiv.db")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

# Database setup
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Check if we're using SQLite and modify engine options accordingly
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
    # Remove the sslmode parameter for SQLite

# Redis setup
try:
    redis_client = redis.from_url(REDIS_URL, decode_responses=True) if REDIS_URL else None
except Exception as e:
    logger.warning(f"Could not connect to Redis: {str(e)}")
    redis_client = None

def get_db():
    """Database session dependency"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def compute_analytics_metrics(db: Session):
    """
    Compute analytics metrics from feedback data
    """
    try:
        # Get the time range for computation (last 24 hours)
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=24)
        
        logger.info(f"Computing analytics metrics for period: {start_time} to {end_time}")
        
        # Compute average rating
        result = db.execute(text("""
            SELECT AVG(rating) as avg_rating
            FROM feedback
            WHERE created_at >= :start_time AND created_at <= :end_time
            AND rating IS NOT NULL
        """), {"start_time": start_time, "end_time": end_time})
        
        avg_rating_row = result.fetchone()
        avg_rating = float(avg_rating_row[0]) if avg_rating_row[0] else 0.0
        
        # Compute CTR (Click-Through Rate)
        result = db.execute(text("""
            SELECT 
                SUM(CASE WHEN clicked = 1 THEN 1 ELSE 0 END) as clicks,
                COUNT(*) as total
            FROM feedback
            WHERE created_at >= :start_time AND created_at <= :end_time
        """), {"start_time": start_time, "end_time": end_time})
        
        ctr_row = result.fetchone()
        ctr = (ctr_row[0] / ctr_row[1]) if ctr_row[1] > 0 else 0.0
        
        # Compute average view time
        result = db.execute(text("""
            SELECT AVG(view_time) as avg_view_time
            FROM feedback
            WHERE created_at >= :start_time AND created_at <= :end_time
            AND view_time IS NOT NULL
        """), {"start_time": start_time, "end_time": end_time})
        
        avg_view_time_row = result.fetchone()
        avg_view_time = float(avg_view_time_row[0]) if avg_view_time_row[0] else 0.0
        
        # Compute sentiment distribution
        result = db.execute(text("""
            SELECT sentiment_label, COUNT(*) as count
            FROM feedback
            WHERE created_at >= :start_time AND created_at <= :end_time
            AND sentiment_label IS NOT NULL
            GROUP BY sentiment_label
        """), {"start_time": start_time, "end_time": end_time})
        
        sentiment_counts = result.fetchall()
        total_sentiment = sum(row[1] for row in sentiment_counts)
        
        sentiment_distribution = {}
        for row in sentiment_counts:
            label = row[0].lower() if row[0] else 'unknown'
            sentiment_distribution[label] = round((row[1] / total_sentiment * 100), 2) if total_sentiment > 0 else 0.0
        
        # Fill in missing sentiment labels
        for label in ['positive', 'negative', 'neutral']:
            if label not in sentiment_distribution:
                sentiment_distribution[label] = 0.0
        
        # Insert computed metrics into analytics_metrics table
        timestamp = datetime.utcnow()
        
        # Insert average rating
        db.execute(text("""
            INSERT INTO analytics_metrics (timestamp, metric_type, value, computed_at)
            VALUES (:timestamp, 'avg_rating', :value, :computed_at)
        """), {
            "timestamp": timestamp,
            "metric_type": "avg_rating",
            "value": json.dumps({"value": avg_rating}),
            "computed_at": timestamp
        })
        
        # Insert CTR
        db.execute(text("""
            INSERT INTO analytics_metrics (timestamp, metric_type, value, computed_at)
            VALUES (:timestamp, 'ctr', :value, :computed_at)
        """), {
            "timestamp": timestamp,
            "metric_type": "ctr",
            "value": json.dumps({"value": ctr}),
            "computed_at": timestamp
        })
        
        # Insert average view time
        db.execute(text("""
            INSERT INTO analytics_metrics (timestamp, metric_type, value, computed_at)
            VALUES (:timestamp, 'avg_view_time', :value, :computed_at)
        """), {
            "timestamp": timestamp,
            "metric_type": "avg_view_time",
            "value": json.dumps({"value": avg_view_time}),
            "computed_at": timestamp
        })
        
        # Insert sentiment distribution
        db.execute(text("""
            INSERT INTO analytics_metrics (timestamp, metric_type, value, computed_at)
            VALUES (:timestamp, 'sentiment_distribution', :value, :computed_at)
        """), {
            "timestamp": timestamp,
            "metric_type": "sentiment_distribution",
            "value": json.dumps(sentiment_distribution),
            "computed_at": timestamp
        })
        
        db.commit()
        
        # Cache the results in Redis
        if redis_client:
            cache_key = f"analytics:latest"
            cached_data = {
                "timestamp": timestamp.isoformat(),
                "metrics": {
                    "avg_rating": avg_rating,
                    "ctr": ctr,
                    "avg_view_time": avg_view_time,
                    "sentiment_distribution": sentiment_distribution
                }
            }
            # Cache for 2-4 minutes (randomized to distribute load)
            import random
            cache_ttl = random.randint(120, 240)  # 2-4 minutes
            try:
                redis_client.setex(cache_key, cache_ttl, json.dumps(cached_data))  # Cache for 2-4 minutes
            except Exception as e:
                logger.warning(f"Failed to cache data in Redis: {str(e)}")
        else:
            logger.info("Redis not available, skipping caching")
            
        logger.info("Analytics metrics computed and stored successfully")
        return True
        
    except SQLAlchemyError as e:
        logger.error(f"Database error while computing analytics: {str(e)}")
        db.rollback()
        return False
    except Exception as e:
        logger.error(f"Error while computing analytics: {str(e)}")
        db.rollback()
        return False

def listen_for_feedback_events():
    """
    Listen for feedback events using PostgreSQL LISTEN/NOTIFY
    """
    # Only listen for events if we're using PostgreSQL
    if not DATABASE_URL.startswith("postgresql"):
        logger.info("Not using PostgreSQL, skipping LISTEN/NOTIFY mechanism")
        return
        
    logger.info("Starting PostgreSQL LISTEN/NOTIFY listener")
    
    # Create a separate connection for listening
    conn = psycopg2.connect(DATABASE_URL.replace("postgresql://", "postgres://"))
    conn.set_isolation_level(psycopg2.extensions.ISOLATION_LEVEL_AUTOCOMMIT)
    
    curs = conn.cursor()
    curs.execute("LISTEN feedback_inserted;")
    
    logger.info("Listening for feedback events...")
    
    while True:
        # Wait for notifications
        if select.select([conn], [], [], 5) == ([], [], []):
            # Timeout, continue loop
            continue
        else:
            conn.poll()
            while conn.notifies:
                notify = conn.notifies.pop(0)
                logger.info(f"Received notification: {notify.payload}")
                
                # Process the feedback event
                try:
                    db = next(get_db())
                    success = compute_analytics_metrics(db)
                    db.close()
                    
                    if success:
                        logger.info("Analytics computation triggered by feedback event completed successfully")
                    else:
                        logger.warning("Analytics computation triggered by feedback event failed")
                except Exception as e:
                    logger.error(f"Error processing feedback event: {str(e)}")

def main():
    """
    Main worker loop
    """
    logger.info("Starting analytics ingestion worker")
    
    # Try to use LISTEN/NOTIFY first (only if using PostgreSQL)
    if DATABASE_URL.startswith("postgresql"):
        try:
            listen_for_feedback_events()
        except Exception as e:
            logger.warning(f"Failed to start LISTEN/NOTIFY listener: {str(e)}")
            logger.info("Falling back to polling mechanism")
            
            # Fallback to polling
            while True:
                try:
                    # Get database session
                    db = next(get_db())
                    
                    # Compute analytics metrics
                    success = compute_analytics_metrics(db)
                    
                    # Close database session
                    db.close()
                    
                    if success:
                        logger.info("Analytics computation cycle completed successfully")
                    else:
                        logger.warning("Analytics computation cycle failed")
                        
                    # Wait for 2 minutes before next computation
                    time.sleep(120)
                    
                except KeyboardInterrupt:
                    logger.info("Worker interrupted by user")
                    break
                except Exception as e:
                    logger.error(f"Unexpected error in worker: {str(e)}")
                    time.sleep(60)  # Wait 1 minute before retrying
    else:
        # Use polling mechanism for SQLite
        while True:
            try:
                # Get database session
                db = next(get_db())
                
                # Compute analytics metrics
                success = compute_analytics_metrics(db)
                
                # Close database session
                db.close()
                
                if success:
                    logger.info("Analytics computation cycle completed successfully")
                else:
                    logger.warning("Analytics computation cycle failed")
                    
                # Wait for 2 minutes before next computation
                time.sleep(120)
                
            except KeyboardInterrupt:
                logger.info("Worker interrupted by user")
                break
            except Exception as e:
                logger.error(f"Unexpected error in worker: {str(e)}")
                time.sleep(60)  # Wait 1 minute before retrying

if __name__ == "__main__":
    main()