from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, Any
import uuid

from agent import agent_service

router = APIRouter()

class ChatRequest(BaseModel):
    user_id: str
    session_id: Optional[str] = None
    message: str
    stream: bool = False

class ChatResponse(BaseModel):
    response: str
    session_id: str

class MemoryRequest(BaseModel):
    user_id: str
    key: str
    value: Optional[Any] = None

class FeedbackRequest(BaseModel):
    user_id: str
    session_id: str
    question: str
    answer: str
    score: int = Field(ge=1, le=5, description="评分 1-5，5为最有帮助")

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid.uuid4())
    if request.stream:
        return StreamingResponse(
            agent_service.process_message(request.user_id, session_id, request.message, stream=True),
            media_type="text/event-stream"
        )
    result = await agent_service.process_message(request.user_id, session_id, request.message, stream=False)
    return ChatResponse(**result)

@router.post("/feedback")
async def submit_feedback(fb: FeedbackRequest):
    await agent_service.add_feedback_knowledge(fb.question, fb.answer, fb.score)
    return {"status": "success", "message": "Thank you for your feedback!"}

@router.get("/tools")
async def list_tools():
    from tools import TOOLS
    return {"tools": [{"name": t.name, "description": t.description} for t in TOOLS]}

@router.post("/memory/semantic")
async def store_semantic_memory(req: MemoryRequest):
    agent_service.long_term_memory.store_semantic_memory(req.user_id, req.key, req.value)
    return {"status": "success"}

@router.get("/memory/preferences/{user_id}")
async def get_user_preferences(user_id: str):
    prefs = agent_service.long_term_memory.get_all_user_preferences(user_id)
    return {"user_id": user_id, "preferences": prefs}

@router.get("/history/{session_id}")
async def get_session_history(session_id: str):
    history = await agent_service.short_term_memory.get_session_history(session_id)
    return {"session_id": session_id, "history": history}

@router.get("/health")
async def health():
    return {"status": "healthy"}