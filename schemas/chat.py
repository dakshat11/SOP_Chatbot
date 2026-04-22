from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    thread_id: str = Field(..., description="The unique ID- links messages into conversation")
    message: str = Field(..., description="The message user sends to interact with the system")


class ChatResponse(BaseModel):
    thread_id: str
    reply: str
