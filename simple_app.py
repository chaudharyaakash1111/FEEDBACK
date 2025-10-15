from fastapi import FastAPI

app = FastAPI(title="Simple Analytics API", version="1.0.0")

@app.get("/")
def root():
    return {"service": "Simple Analytics API", "version": "1.0.0", "status": "healthy"}

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)