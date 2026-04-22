from fastapi import FastAPI
from contextlib import asynccontextmanager
from api.v1.api import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):  # Add `app` argument
    print("🚀 Starting up...")
    yield
    print("🛑 Shutting down...")


app = FastAPI(
    title="Sop based Chatbot",
    description="AI chatbot with SOP assistance uploaded by the client for the users",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(api_router)


@app.get("/health", tags=["system"])
async def health_check():
    """Health check endpoint to verify the API is running"""
    return {"status": "ok"}
