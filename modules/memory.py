"""
上下文管理模块
短期记忆和长期记忆管理
"""
import json
import uuid
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path
from config import MAX_HISTORY_TURNS, USER_PROFILE_DIR, SESSION_DIR
from loguru import logger


class ShortTermMemory:
    """短期记忆 - 滑动窗口对话历史"""

    def __init__(self, max_turns: int = MAX_HISTORY_TURNS):
        self.max_turns = max_turns
        self.history: List[Dict] = []

    def add_message(self, role: str, content: str, metadata: Dict = None):
        """添加消息"""
        self.history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        })

        # 保持滑动窗口
        if len(self.history) > self.max_turns * 2:  # 每轮包含用户和助手两条消息
            self.history = self.history[-(self.max_turns * 2):]

    def get_context(self, include_system: bool = False) -> List[Dict]:
        """获取对话上下文"""
        messages = []
        if include_system and self.history:
            # 可以添加系统消息
            pass
        return [{"role": h["role"], "content": h["content"]} for h in self.history]

    def get_last_n_turns(self, n: int) -> str:
        """获取最近n轮对话的文本"""
        turns = self.history[-(n * 2):]
        return "\n".join([f"{h['role']}: {h['content']}" for h in turns])

    def clear(self):
        """清空历史"""
        self.history = []


class UserProfile:
    """用户档案"""

    def __init__(self, user_id: str):
        self.user_id = user_id
        self.profile: Dict = {
            "user_id": user_id,
            "created_at": datetime.now().isoformat(),
            "baby_info": {},  # 宝宝信息
            "preferences": {},  # 用户偏好
            "key_facts": [],  # 关键事实碎片
            "summaries": {}  # 日/周摘要
        }

    def update_baby_info(self, info: Dict):
        """更新宝宝信息"""
        self.profile["baby_info"].update(info)

    def add_key_fact(self, fact: str):
        """添加关键事实"""
        if fact not in self.profile["key_facts"]:
            self.profile["key_facts"].append({
                "fact": fact,
                "timestamp": datetime.now().isoformat()
            })
            # 保持最多20条
            if len(self.profile["key_facts"]) > 20:
                self.profile["key_facts"] = self.profile["key_facts"][-20:]

    def get_baby_context(self) -> str:
        """获取宝宝信息上下文"""
        baby = self.profile.get("baby_info", {})
        if not baby:
            return ""

        parts = []
        if baby.get("name"):
            parts.append(f"宝宝名字: {baby['name']}")
        if baby.get("age"):
            parts.append(f"宝宝月龄: {baby['age']}个月")
        if baby.get("gender"):
            parts.append(f"宝宝性别: {baby['gender']}")
        if baby.get("allergies"):
            parts.append(f"过敏情况: {baby['allergies']}")

        return " | ".join(parts)


class LongTermMemory:
    """长期记忆管理"""

    def __init__(self):
        self.profiles: Dict[str, UserProfile] = {}
        self._ensure_dirs()

    def _ensure_dirs(self):
        """确保目录存在"""
        Path(USER_PROFILE_DIR).mkdir(parents=True, exist_ok=True)
        Path(SESSION_DIR).mkdir(parents=True, exist_ok=True)

    def get_or_create_profile(self, user_id: str) -> UserProfile:
        """获取或创建用户档案"""
        if user_id not in self.profiles:
            # 尝试从文件加载
            profile_path = Path(USER_PROFILE_DIR) / f"{user_id}.json"
            if profile_path.exists():
                try:
                    with open(profile_path, "r", encoding="utf-8") as f:
                        profile = UserProfile(user_id)
                        profile.profile = json.load(f)
                        self.profiles[user_id] = profile
                except Exception as e:
                    logger.error(f"加载用户档案失败: {e}")
                    self.profiles[user_id] = UserProfile(user_id)
            else:
                self.profiles[user_id] = UserProfile(user_id)
        return self.profiles[user_id]

    def save_profile(self, user_id: str):
        """保存用户档案到文件"""
        if user_id in self.profiles:
            profile_path = Path(USER_PROFILE_DIR) / f"{user_id}.json"
            try:
                with open(profile_path, "w", encoding="utf-8") as f:
                    json.dump(self.profiles[user_id].profile, f, ensure_ascii=False, indent=2)
            except Exception as e:
                logger.error(f"保存用户档案失败: {e}")


class SessionManager:
    """会话管理器"""

    def __init__(self):
        self.sessions: Dict[str, Dict] = {}
        self.long_term_memory = LongTermMemory()

    def create_session(self, user_id: str = None) -> str:
        """创建新会话"""
        session_id = str(uuid.uuid4())
        user_id = user_id or str(uuid.uuid4())

        self.sessions[session_id] = {
            "session_id": session_id,
            "user_id": user_id,
            "short_term_memory": ShortTermMemory(),
            "created_at": datetime.now().isoformat(),
            "last_active": datetime.now().isoformat()
        }
        return session_id

    def get_session(self, session_id: str) -> Optional[Dict]:
        """获取会话"""
        return self.sessions.get(session_id)

    def get_memory(self, session_id: str) -> Optional[ShortTermMemory]:
        """获取会话的短期记忆"""
        session = self.sessions.get(session_id)
        if session:
            return session["short_term_memory"]
        return None

    def get_profile(self, session_id: str) -> Optional[UserProfile]:
        """获取用户档案"""
        session = self.sessions.get(session_id)
        if session:
            return self.long_term_memory.get_or_create_profile(session["user_id"])
        return None

    def update_activity(self, session_id: str):
        """更新会话活跃时间"""
        if session_id in self.sessions:
            self.sessions[session_id]["last_active"] = datetime.now().isoformat()


# 全局实例
session_manager = SessionManager()
