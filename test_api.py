import unittest
import json
from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import app, Base, Feedback, SessionLocal

class TestAPIEndpoints(unittest.TestCase):
    def setUp(self):
        # Create a test client
        self.client = TestClient(app)
        
        # Create an in-memory SQLite database for testing
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        SessionLocal.configure(bind=self.engine)
        
        # Add test data
        self.add_test_data()

    def add_test_data(self):
        """Add test feedback data to the database"""
        Session = sessionmaker(bind=self.engine)
        session = Session()
        
        now = datetime.utcnow()
        test_feedback = [
            Feedback(
                user_id="user1",
                content_id="content1",
                rating=4.5,
                comment="Great content!",
                sentiment_score=0.9,
                sentiment_label="positive",
                view_time=120.5,
                clicked=1,
                created_at=now - timedelta(hours=1)
            ),
            Feedback(
                user_id="user2",
                content_id="content1",
                rating=3.0,
                comment="It was okay",
                sentiment_score=0.1,
                sentiment_label="negative",
                view_time=60.0,
                clicked=0,
                created_at=now - timedelta(hours=2)
            )
        ]
        
        for feedback in test_feedback:
            session.add(feedback)
        session.commit()
        session.close()

    def test_root_endpoint(self):
        """Test the root endpoint"""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["service"], "Bhiv Analytics API")

    def test_health_endpoint(self):
        """Test the health check endpoint"""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")

    def test_metrics_endpoint(self):
        """Test the metrics endpoint"""
        response = self.client.get("/metrics")
        self.assertEqual(response.status_code, 200)

    def test_submit_feedback_endpoint(self):
        """Test the feedback submission endpoint"""
        # Note: This test would require a valid JWT token in a real scenario
        # For now, we'll just test that the endpoint exists and handles missing auth properly
        response = self.client.post("/bhiv/feedback", json={
            "content_id": "test_content",
            "rating": 5.0,
            "comment": "Test comment"
        })
        # Should fail due to missing auth header
        self.assertEqual(response.status_code, 401)

    def test_analytics_endpoint_unauthorized(self):
        """Test the analytics endpoint without authorization"""
        response = self.client.get("/bhiv/analytics")
        # Should fail due to missing auth header
        self.assertEqual(response.status_code, 401)

    def test_timeseries_endpoint_unauthorized(self):
        """Test the timeseries endpoint without authorization"""
        response = self.client.get("/bhiv/analytics/timeseries")
        # Should fail due to missing auth header
        self.assertEqual(response.status_code, 401)

    def test_analytics_endpoint_validation(self):
        """Test the analytics endpoint with invalid parameters"""
        # Test with invalid granularity
        response = self.client.get("/bhiv/analytics/timeseries?granularity=invalid")
        # Should fail due to validation
        self.assertEqual(response.status_code, 422)

if __name__ == '__main__':
    unittest.main()