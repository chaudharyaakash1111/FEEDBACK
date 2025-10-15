# Bhiv Analytics & Feedback Engine

A production-ready analytics and feedback engine for content platforms, built with Python/FastAPI.

## Features

- Real-time feedback collection with sentiment analysis
- Analytics ingestion worker for computing metrics
- Time-series analytics dashboard API
- Redis caching for low-latency responses
- Audit logging for compliance
- Prometheus metrics endpoint
- Docker containerization
- Comprehensive test suite

## Tech Stack

- **Backend**: Python/FastAPI
- **Database**: PostgreSQL
- **Caching**: Redis
- **Authentication**: Supabase JWT
- **Sentiment Analysis**: HuggingFace Transformers
- **Monitoring**: Prometheus, Sentry
- **Containerization**: Docker, Docker Compose

## Requirements

- Docker and Docker Compose
- Python 3.9+ (for local development)

## Quick Start with Docker

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd feedback-analytics-engine
   ```

2. Start all services:
   ```bash
   docker-compose up -d
   ```

3. The API will be available at `http://localhost:8000`

4. Access the API documentation at `http://localhost:8000/docs`

## Local Development Setup

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   ```bash
   export DATABASE_URL=postgresql://user:pass@localhost:5432/bhiv
   export REDIS_URL=redis://localhost:6379
   export SUPABASE_JWT_SECRET=your_secret_here
   export SENTRY_DSN=your_sentry_dsn_here  # Optional
   ```

4. Start the API server:
   ```bash
   uvicorn main:app --reload
   ```

5. In a separate terminal, start the analytics worker:
   ```bash
   python worker.py
   ```

## API Endpoints

### Health & Monitoring
- `GET /` - Service information
- `GET /health` - Health check
- `GET /metrics` - Prometheus metrics

### Feedback Submission
- `POST /bhiv/feedback` - Submit feedback with sentiment analysis

### Analytics Dashboard
- `GET /bhiv/analytics` - Get analytics dashboard data
- `GET /bhiv/analytics/timeseries` - Get time-series analytics data

## Database Schema

The service uses three main tables:

1. **feedback** - Stores individual feedback entries
2. **analytics_metrics** - Stores computed analytics metrics
3. **audit_logs** - Stores audit trail for compliance

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@localhost:5432/bhiv` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379` |
| `SUPABASE_JWT_SECRET` | Supabase JWT secret for authentication | None |
| `SENTRY_DSN` | Sentry DSN for error tracking | None |

## Testing

Run unit tests:
```bash
python -m unittest test_aggregation.py
```

Run API integration tests:
```bash
python -m unittest test_api.py
```

## Deployment

### Docker Compose

The included `docker-compose.yml` provides a complete environment with:
- PostgreSQL database
- Redis cache
- FastAPI application
- Analytics worker

### Production Considerations

1. Use a production-grade PostgreSQL instance
2. Configure proper SSL/TLS for database connections
3. Set up proper secret management (e.g., HashiCorp Vault)
4. Configure rate limiting for API endpoints
5. Set up proper logging and monitoring
6. Implement backup strategies for database and Redis

## Architecture

```mermaid
graph TD
    A[Content Platform] --> B[Feedback API]
    B --> C[PostgreSQL]
    B --> D[Redis Cache]
    E[Analytics Worker] --> C
    E --> D
    F[Dashboard UI] --> G[Analytics API]
    G --> D
    G --> C
    H[Prometheus] --> I[Metrics Endpoint]
```

## Security

- All database connections use SSL/TLS
- Authentication via Supabase JWT tokens
- Rate limiting on API endpoints
- Audit logging for all analytics computations
- Secrets stored in environment variables

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Write tests for your changes
5. Submit a pull request

## License

This project is licensed under the MIT License.