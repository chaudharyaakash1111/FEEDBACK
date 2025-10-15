# Running the Bhiv Analytics & Feedback Engine

This document explains how to run the Bhiv Analytics & Feedback Engine locally.

## Prerequisites

- Python 3.7+
- pip (Python package manager)

## Installation

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

You can run the application in several ways:

### Option 1: Using the PowerShell Script (Windows)

On Windows, you can use the provided PowerShell script to start all services:

```powershell
.\start_all.ps1
```

### Option 2: Manual Start

1. Start the FastAPI backend server:
   ```bash
   # Set environment variables
   export DATABASE_URL=sqlite:///./bhiv.db
   export REDIS_URL=redis://localhost:6379
   export SUPABASE_JWT_SECRET=your_secret_here
   
   # Start the server
   python main.py
   ```

2. In a separate terminal, start the analytics worker:
   ```bash
   # Set environment variables
   export DATABASE_URL=sqlite:///./bhiv.db
   export REDIS_URL=redis://localhost:6379
   
   # Start the worker
   python worker.py
   ```

3. In another terminal, start the Streamlit dashboard:
   ```bash
   streamlit run streamlit_app.py
   ```

## Accessing the Services

Once all services are running, you can access them at:

- **FastAPI Backend**: http://localhost:8000
  - API Documentation: http://localhost:8000/docs
- **Streamlit Dashboard**: http://localhost:8501

## Notes

- The application uses SQLite as the database for local development
- Redis is optional but recommended for caching (some features will work without it)
- The sentiment analysis features require PyTorch, but the application will work without it (with limited functionality)

## Stopping the Services

To stop the services, press `Ctrl+C` in each terminal window where the services are running.