from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from api.routes import router
from config import Config

@asynccontextmanager
async def lifespan(app: FastAPI):
    Config.validate()
    print("✅ Agent started with learning capability (Chroma vector store)")
    print(f"   - Model: {Config.MODEL_NAME}")
    print(f"   - Redis: {Config.REDIS_URL}")
    yield

app = FastAPI(
    title="缘分居命理风水智能体（学习增强版）",
    description="基于 LangChain 1.0 + LangGraph + Redis + Chroma 的智能体，具备自动学习与知识检索能力",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")

@app.get("/")
async def root():
    return {
        "service": "Yuanfenju AI Agent (Learning Edition)",
        "version": "2.0.0",
        "features": ["9命理工具", "短期记忆", "长期记忆", "向量知识库(自动学习)", "反馈学习"],
        "endpoints": ["/api/v1/chat", "/api/v1/feedback", "/api/v1/tools", "/docs"]
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8009, reload=True)