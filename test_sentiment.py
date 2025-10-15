import unittest
import sys
import os

# Add the parent directory to the path so we can import from main.py
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Mock the database imports to avoid connection errors
import unittest.mock as mock

# Mock the SQLAlchemy and other database-related imports
sys.modules['sqlalchemy'] = mock.MagicMock()
sys.modules['sqlalchemy.orm'] = mock.MagicMock()
sys.modules['sqlalchemy.ext.declarative'] = mock.MagicMock()
sys.modules['psycopg2'] = mock.MagicMock()

from main import analyze_sentiment

class TestSentimentAnalysis(unittest.TestCase):
    def test_positive_sentiment(self):
        """Test positive sentiment analysis"""
        text = "This is amazing! I love this content."
        result = analyze_sentiment(text)
        self.assertEqual(result["label"], "positive")
        self.assertGreater(result["score"], 0.5)

    def test_negative_sentiment(self):
        """Test negative sentiment analysis"""
        text = "This is terrible! I hate this content."
        result = analyze_sentiment(text)
        self.assertEqual(result["label"], "negative")
        self.assertGreater(result["score"], 0.5)

    def test_neutral_sentiment(self):
        """Test neutral sentiment analysis"""
        text = "This is okay. It's neither good nor bad."
        result = analyze_sentiment(text)
        # The model might classify this as positive or negative, but we check it doesn't crash
        self.assertIn(result["label"], ["positive", "negative", "neutral"])

    def test_empty_text(self):
        """Test sentiment analysis with empty text"""
        text = ""
        result = analyze_sentiment(text)
        self.assertEqual(result["label"], "neutral")
        self.assertEqual(result["score"], 0.5)

    def test_whitespace_only_text(self):
        """Test sentiment analysis with whitespace only"""
        text = "   \n\t  "
        result = analyze_sentiment(text)
        self.assertEqual(result["label"], "neutral")
        self.assertEqual(result["score"], 0.5)

    def test_long_text_truncation(self):
        """Test that long text is properly truncated"""
        # Create a very long text (much longer than 512 characters)
        text = "This is a great product. " * 100  # This will be much longer than 512 chars
        result = analyze_sentiment(text)
        # Should not crash even with very long text
        self.assertIn(result["label"], ["positive", "negative", "neutral"])
        self.assertTrue(0 <= result["score"] <= 1)

    def test_error_handling(self):
        """Test error handling in sentiment analysis"""
        # This test is more conceptual since we can't easily trigger errors
        # in the current implementation, but we verify the function doesn't crash
        text = "Normal text that should work"
        result = analyze_sentiment(text)
        self.assertIn(result["label"], ["positive", "negative", "neutral"])
        self.assertTrue(0 <= result["score"] <= 1)

if __name__ == '__main__':
    unittest.main()