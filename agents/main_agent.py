"""
主智能体
负责全局任务拆解、意图路由、多轮会话管控及流程闭环管理
"""
from typing import AsyncGenerator, Dict, Optional
from modules.llm import LLMManager
from modules.safety import safety_checker
from modules.intent import intent_recognizer
from modules.memory import session_manager, ShortTermMemory, UserProfile
from .qa_agent import QAAgent
from .product_agent import ProductAgent
from config import DISCLAIMER
from loguru import logger


class MainAgent:
    """主智能体 - 总指挥"""

    def __init__(self):
        self.llm = LLMManager.get_client()
        self.qa_agent = QAAgent()
        self.product_agent = ProductAgent()

    async def chat(
        self,
        user_input: str,
        session_id: str = None
    ) -> AsyncGenerator[str, None]:
        """
        主对话入口

        流程:
        1. 安全审查
        2. 意图识别
        3. 路由到子智能体
        4. 返回结果
        """
        # 创建或获取会话
        if not session_id:
            session_id = session_manager.create_session()

        session = session_manager.get_session(session_id)
        memory = session["short_term_memory"]
        profile = session_manager.get_profile(session_id)

        # 1. 安全审查
        is_safe, category, safe_response = safety_checker.check(user_input)
        if not is_safe:
            if category == "life_safety":
                # 生命安全问题，情绪安抚 + 建议寻求专业帮助
                yield safe_response
            else:
                # 敏感问题直接拒绝
                yield safe_response
            return

        # 2. 意图识别
        intent_result = await intent_recognizer.recognize(user_input)
        intent = intent_result["intent"]
        logger.info(f"意图识别结果: {intent_result}")

        # 记录用户消息
        memory.add_message("user", user_input, {"intent": intent})

        # 3. 路由到子智能体
        full_response = ""

        if intent == "children_care":
            # 育儿问答
            async for chunk in self.qa_agent.answer(
                user_input, memory, profile, intent_result.get("sub_category")
            ):
                full_response += chunk
                yield chunk

        elif intent == "product":
            # 产品推荐
            async for chunk in self.product_agent.recommend(
                user_input, memory, profile
            ):
                full_response += chunk
                yield chunk

        else:
            # 闲聊 - 主智能体直接处理
            async for chunk in self._handle_chat(user_input, memory):
                full_response += chunk
                yield chunk

        # 添加免责声明（健康相关）
        if intent in ["children_care", "product"]:
            yield DISCLAIMER

        # 记录助手回复
        memory.add_message("assistant", full_response)

    async def _handle_chat(
        self,
        user_input: str,
        memory: ShortTermMemory
    ) -> AsyncGenerator[str, None]:
        """处理闲聊"""
        system_prompt = """你是一个亲切友好的育儿助手。
如果用户在闲聊，可以友善回应，并适时引导到育儿话题。
回答要简洁温暖，不超过100字。"""

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(memory.get_context())
        messages.append({"role": "user", "content": user_input})

        async for chunk in self.llm.chat_stream(messages):
            yield chunk

    async def chat_with_history(
        self,
        user_input: str,
        history: list,
        user_profile: dict = None
    ) -> AsyncGenerator[str, None]:
        """带历史记录的对话（用于API调用）"""
        # 创建临时会话
        session_id = session_manager.create_session()
        memory = session_manager.get_memory(session_id)

        # 恢复历史
        for h in history:
            memory.add_message(h["role"], h["content"])

        # 设置用户档案
        if user_profile:
            profile = session_manager.get_profile(session_id)
            profile.update_baby_info(user_profile)

        # 调用主对话
        async for chunk in self.chat(user_input, session_id):
            yield chunk
