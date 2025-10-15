# Script to start all services for the Bhiv Analytics & Feedback Engine

Write-Host "Starting Bhiv Analytics & Feedback Engine..." -ForegroundColor Green

# Set environment variables
$env:DATABASE_URL="sqlite:///./bhiv.db"
$env:REDIS_URL="redis://localhost:6379"
$env:SUPABASE_JWT_SECRET="your_secret_here"

Write-Host "Starting FastAPI backend server..." -ForegroundColor Yellow
Start-Process -NoNewWindow -FilePath "python" -ArgumentList "main.py"

Write-Host "Starting analytics worker..." -ForegroundColor Yellow
Start-Process -NoNewWindow -FilePath "python" -ArgumentList "worker.py"

Write-Host "Starting Streamlit dashboard..." -ForegroundColor Yellow
Start-Process -NoNewWindow -FilePath "streamlit" -ArgumentList "run streamlit_app.py"

Write-Host "Services started successfully!" -ForegroundColor Green
Write-Host "FastAPI backend: http://localhost:8000" -ForegroundColor Cyan
Write-Host "Streamlit dashboard: http://localhost:8501" -ForegroundColor Cyan
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")