"""
育儿答疑智能体
基于知识库的育儿问题答疑
"""
from typing import AsyncGenerator, Optional
from modules.llm import LLMManager
from modules.retrieval import knowledge_retriever
from modules.external_search import external_search, SearchFallback
from modules.memory import ShortTermMemory, UserProfile
from config import DISCLAIMER
from loguru import logger


import json


class QAAgent:
    """育儿答疑智能体"""

    def __init__(self):
        self.llm = LLMManager.get_client()

    async def answer(
        self,
        user_input: str,
        memory: ShortTermMemory,
        profile: Optional[UserProfile] = None,
        sub_category: str = None
    ) -> AsyncGenerator[str, None]:
        """
        育儿问题答疑

        流程:
        1. 知识库检索
        2. 如果无结果或置信度低，调用外部搜索
        3. 整合结果生成回答
        """
        # 1. 知识库检索
        context = memory.get_last_n_turns(2) if memory else ""
        retrieval_results = knowledge_retriever.retrieve_with_context(
            user_input, context, "children_care"
        )

        # 标记知识库结果（不需要标注来源）
        for r in retrieval_results:
            r["source_type"] = "knowledge_base"

        # 2. 判断是否需要外部搜索
        need_external = len(retrieval_results) == 0 or retrieval_results[0]["score"] < 0.3

        external_results = []
        if need_external:
            logger.info("知识库检索结果不足，尝试外部搜索")
            try:
                external_results = await external_search.search_childcare_sites(user_input)
                # 标记外部搜索结果（需要标注来源）
                for r in external_results:
                    r["source_type"] = "external_search"
                # 合并结果
                if external_results:
                    retrieval_results.extend(external_results)
            except Exception as e:
                logger.error(f"外部搜索失败: {e}")

        # 3. 检查是否有可用结果
        if not retrieval_results:
            fallback = SearchFallback.get_fallback_response(user_input)
            yield fallback
            return

        # 4. 生成回答
        async for chunk in self._generate_answer(
            user_input, retrieval_results, memory, profile
        ):
            yield chunk

    async def _generate_answer(
        self,
        user_input: str,
        retrieval_results: list,
        memory: ShortTermMemory,
        profile: Optional[UserProfile] = None
    ) -> AsyncGenerator[str, None]:
        """生成回答"""

        # 构建系统提示
        system_prompt = self._build_system_prompt(profile)

        # 构建检索上下文
        context_text = self._build_context(retrieval_results)

        # 构建用户消息
        user_message = f"""请根据以下参考资料回答用户问题。

【参考资料】
{context_text}

【用户问题】
{user_input}
【回答要求】
1. 回答要准确、专业、亲切
2. 只有参考资料中标注了[外部来源: xxx]的内容才需要在回答中标注来源，格式：[来源: xxx]
3. 来自知识库的参考资料无需标注来源，直接使用即可
4. 如果资料不足，诚实说明并建议咨询专业医生
5. 回答要结合宝宝的实际情况给出个性化建议
6. 语言通俗易懂,适合家长理解"""

        messages = [{"role": "system", "content": system_prompt}]
        # 添加历史对话
        messages.extend(memory.get_context()[-6:])  # 最近3轮
        messages.append({"role": "user", "content": user_message})

        # 流式生成
        async for chunk in self.llm.chat_stream(messages):
            yield chunk

    def _build_system_prompt(self, profile: Optional[UserProfile] = None) -> str:
        """构建系统提示"""
        base_prompt = """你是一位专业的育儿顾问，专门为0-6岁儿童的家长提供育儿建议。

你的职责：
- 基于专业知识回答育儿问题
- 提供个性化、可操作的建议
- 用温暖亲切的语言与家长沟通

回答风格：
- 专业准确但不生硬
- 亲切温暖但不做作
- 简洁明了,重点突出"""

        if profile:
            baby_context = profile.get_baby_context()
            if baby_context:
                base_prompt += f"\n\n当前宝宝信息： {baby_context}\n请结合宝宝情况给出个性化建议。"

        return base_prompt
    
    def _build_context(self, retrieval_results: list) -> str:
        """构建检索上下文"""
        context_parts = []
        for i, r in enumerate(retrieval_results[:5], 1):
            content = r.get("content", "")
            source_type = r.get("source_type", "knowledge_base")

            # 只对外部搜索结果标注来源
            if source_type == "external_search":
                source = r.get("source", "外部搜索")
                context_parts.append(f"[外部来源: {source}]\n{content}")
            else:
                # 知识库结果不标注来源
                context_parts.append(content)

        return "\n\n".join(context_parts)
