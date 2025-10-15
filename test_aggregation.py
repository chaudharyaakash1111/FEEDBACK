import unittest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from main import Base, Feedback, compute_avg_rating, compute_ctr, compute_avg_view_time, compute_sentiment_distribution

class TestAggregationLogic(unittest.TestCase):
    def setUp(self):
        # Create an in-memory SQLite database for testing
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        Session = sessionmaker(bind=self.engine)
        self.session = Session()
        
        # Add test data
        self.add_test_data()

    def tearDown(self):
        self.session.close()

    def add_test_data(self):
        """Add test feedback data to the database"""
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
            ),
            Feedback(
                user_id="user3",
                content_id="content2",
                rating=5.0,
                comment="Amazing!",
                sentiment_score=0.95,
                sentiment_label="positive",
                view_time=180.0,
                clicked=1,
                created_at=now - timedelta(hours=3)
            ),
            Feedback(
                user_id="user4",
                content_id="content2",
                rating=None,  # No rating
                comment="No rating provided",
                sentiment_score=0.5,
                sentiment_label="neutral",
                view_time=90.0,
                clicked=0,
                created_at=now - timedelta(hours=4)
            )
        ]
        
        for feedback in test_feedback:
            self.session.add(feedback)
        self.session.commit()

    def test_compute_avg_rating(self):
        """Test average rating computation"""
        start_date = datetime.utcnow() - timedelta(days=1)
        end_date = datetime.utcnow()
        
        avg_rating = compute_avg_rating(self.session, start_date, end_date)
        
        # Expected: (4.5 + 3.0 + 5.0) / 3 = 4.17
        self.assertAlmostEqual(avg_rating, 4.17, places=2)

    def test_compute_ctr(self):
        """Test click-through rate computation"""
        start_date = datetime.utcnow() - timedelta(days=1)
        end_date = datetime.utcnow()
        
        ctr = compute_ctr(self.session, start_date, end_date)
        
        # Expected: 2 clicks out of 4 feedbacks = 0.5
        self.assertEqual(ctr, 0.5)

    def test_compute_avg_view_time(self):
        """Test average view time computation"""
        start_date = datetime.utcnow() - timedelta(days=1)
        end_date = datetime.utcnow()
        
        avg_view_time = compute_avg_view_time(self.session, start_date, end_date)
        
        # Expected: (120.5 + 60.0 + 180.0 + 90.0) / 4 = 112.625
        self.assertAlmostEqual(avg_view_time, 112.625, places=2)

    def test_compute_sentiment_distribution(self):
        """Test sentiment distribution computation"""
        start_date = datetime.utcnow() - timedelta(days=1)
        end_date = datetime.utcnow()
        
        sentiment_dist = compute_sentiment_distribution(self.session, start_date, end_date)
        
        # Expected: 2 positive, 1 negative, 1 neutral out of 4
        expected = {
            "positive": 50.0,  # 2 out of 4
            "negative": 25.0,  # 1 out of 4
            "neutral": 25.0    # 1 out of 4
        }
        
        self.assertEqual(sentiment_dist, expected)

    def test_compute_with_content_type_filter(self):
        """Test computation with content type filter"""
        start_date = datetime.utcnow() - timedelta(days=1)
        end_date = datetime.utcnow()
        
        # Test for content1 only
        avg_rating = compute_avg_rating(self.session, start_date, end_date, content_type="content1")
        
        # Expected: (4.5 + 3.0) / 2 = 3.75
        self.assertAlmostEqual(avg_rating, 3.75, places=2)

if __name__ == '__main__':
    unittest.main()