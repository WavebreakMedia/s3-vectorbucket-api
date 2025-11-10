from fastapi import FastAPI
from src.api import router as api_router

app = FastAPI(
    title="S3 Vector Bucket Service",
    version="1.0.0",
    description="HTTP gateway for Amazon S3 Vectors (create bucket/index + put/query/delete vectors)",
)

app.include_router(api_router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000)
