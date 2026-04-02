"""
FastAPI后端服务
育儿智能体API接口
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional, Dict
from pathlib import Path
import uvicorn
import json

from agents.main_agent import MainAgent
from modules.memory import session_manager
from config import API_HOST, API_PORT
from loguru import logger

# 初始化FastAPI应用
app = FastAPI(
    title="育儿智能体API",
    description="面向0-6岁宝宝家长的育儿智能体系统",
    version="1.0.0"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化主智能体
main_agent = MainAgent()


# ============ 请求模型 ============

class ChatRequest(BaseModel):
    """对话请求"""
    message: str
    session_id: Optional[str] = None
    user_profile: Optional[Dict] = None


class ChatWithHistoryRequest(BaseModel):
    """带历史的对话请求"""
    message: str
    history: List[Dict]
    user_profile: Optional[Dict] = None


class UpdateProfileRequest(BaseModel):
    """更新用户档案请求"""
    session_id: str
    baby_info: Dict


class CreateSessionRequest(BaseModel):
    """创建会话请求"""
    user_id: Optional[str] = None


# ============ API路由 ============

# 获取静态文件目录
STATIC_DIR = Path(__file__).parent / "static"

@app.get("/")
async def root():
    """根路径 - 返回前端页面"""
    index_path = STATIC_DIR / "index.html"
    logger.info(f"查找前端页面: {index_path}, 存在: {index_path.exists()}")
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "育儿智能体API服务运行中", "version": "1.0.0"}


@app.get("/api/health")
async def health():
    """健康检查"""
    return {"status": "ok", "message": "育儿智能体服务运行中"}


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """对话接口（流式返回）"""

    async def generate():
        try:
            async for chunk in main_agent.chat(request.message, request.session_id):
                # SSE格式
                data = json.dumps({"content": chunk}, ensure_ascii=False)
                yield f"data: {data}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            logger.error(f"对话错误: {e}")
            error_data = json.dumps({"error": str(e)}, ensure_ascii=False)
            yield f"data: {error_data}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.post("/api/chat/complete")
async def chat_complete(request: ChatWithHistoryRequest):
    """完整对话接口（非流式，返回完整响应）"""
    try:
        full_response = ""
        async for chunk in main_agent.chat_with_history(
            request.message, request.history, request.user_profile
        ):
            full_response += chunk

        return {
            "success": True,
            "response": full_response
        }
    except Exception as e:
        logger.error(f"对话错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/session/create")
async def create_session(request: CreateSessionRequest = None):
    """创建新会话"""
    request = request or CreateSessionRequest()
    session_id = session_manager.create_session(request.user_id)
    session = session_manager.get_session(session_id)

    return {
        "success": True,
        "session_id": session_id,
        "user_id": session["user_id"]
    }


@app.get("/api/session/{session_id}")
async def get_session(session_id: str):
    """获取会话信息"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    memory = session["short_term_memory"]
    return {
        "success": True,
        "session_id": session_id,
        "user_id": session["user_id"],
        "history": memory.get_context()
    }


@app.post("/api/profile/update")
async def update_profile(request: UpdateProfileRequest):
    """更新用户档案"""
    profile = session_manager.get_profile(request.session_id)
    if not profile:
        raise HTTPException(status_code=404, detail="会话不存在")

    profile.update_baby_info(request.baby_info)
    session_manager.long_term_memory.save_profile(profile.user_id)

    return {
        "success": True,
        "message": "档案更新成功",
        "profile": profile.profile
    }


@app.get("/api/profile/{session_id}")
async def get_profile(session_id: str):
    """获取用户档案"""
    profile = session_manager.get_profile(session_id)
    if not profile:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {
        "success": True,
        "profile": profile.profile
    }


@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("育儿智能体API服务启动")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    from modules.llm import LLMManager
    await LLMManager.close_all()
    logger.info("育儿智能体API服务关闭")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=API_HOST,
        port=API_PORT,
        reload=True
    )
