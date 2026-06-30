"""backend/run.py — Development server entry point."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.gateway.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
