from fastapi import APIRouter, HTTPException
from schemas.chat import ChatResponse, ChatRequest
from services.agent_service import agent_service

chat_router = APIRouter(prefix="/chat", tags=["chat"])

# In-memory chat history store — { thread_id: [{"role": ..., "content": ...}] }
_chat_histories: dict = {}


@chat_router.post("/query", response_model=ChatResponse)
async def chat(body: ChatRequest):
    """Send a message to the SOP AI agent"""
    try:
        history = _chat_histories.get(body.thread_id, [])

        reply = agent_service.invoke(
            thread_id=body.thread_id,
            user_message=body.message,
            history=history
        )

        # Save both turns to in-memory history
        history.append({"role": "user",      "content": body.message})
        history.append({"role": "assistant", "content": reply})
        _chat_histories[body.thread_id] = history

        return ChatResponse(thread_id=body.thread_id, reply=reply)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@chat_router.delete("/history/{thread_id}")
async def clear_history(thread_id: str):
    """Clear chat history for a given thread"""
    _chat_histories.pop(thread_id, None)
    return {"message": f"History cleared for thread {thread_id}"}
