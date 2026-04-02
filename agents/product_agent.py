"""
产品推荐智能体
根据用户育儿话题择机推荐产品
"""
from typing import AsyncGenerator, Optional
from modules.llm import LLMManager
from modules.retrieval import knowledge_retriever
from modules.memory import ShortTermMemory, UserProfile
from config import DISCLAIMER
from loguru import logger


class ProductAgent:
    """产品推荐智能体"""

    def __init__(self):
        self.llm = LLMManager.get_client()

    async def recommend(
        self,
        user_input: str,
        memory: ShortTermMemory,
        profile: Optional[UserProfile] = None
    ) -> AsyncGenerator[str, None]:
        """
        产品推荐

        流程:
        1. 检索产品知识库
        2. 结合用户需求生成推荐
        3. 给出推荐理由
        """
        # 1. 检索产品知识库
        retrieval_results = knowledge_retriever.retrieve(
            user_input, "product"
        )

        # 2. 如果没有找到产品信息
        if not retrieval_results:
            # 尝试从育儿知识库找相关信息
            childcare_results = knowledge_retriever.retrieve(
                user_input, "children_care"
            )
            if childcare_results:
                async for chunk in self._recommend_from_childcare(
                    user_input, childcare_results, memory, profile
                ):
                    yield chunk
            else:
                yield "抱歉，暂未找到相关产品信息。您可以描述更具体的需求，我来为您推荐合适的产品。"
            return

        # 3. 生成产品推荐
        async for chunk in self._generate_recommendation(
            user_input, retrieval_results, memory, profile
        ):
            yield chunk

    async def _generate_recommendation(
        self,
        user_input: str,
        retrieval_results: list,
        memory: ShortTermMemory,
        profile: Optional[UserProfile] = None
    ) -> AsyncGenerator[str, None]:
        """生成产品推荐"""

        system_prompt = self._build_system_prompt(profile)

        context_text = self._build_context(retrieval_results)

        user_message = f"""请根据以下产品信息，为用户推荐合适的产品。

【产品信息】
{context_text}

【用户需求】
{user_input}

【推荐要求】
1. 根据用户需求推荐最合适的产品
2. 说明推荐理由，突出产品优势
3. 如果有多个选择，对比说明各自特点
4. 使用亲切的营销话术，但不要过于夸张
5. 引用产品信息时要标注来源，格式：[来源: xxx]
6. 给出使用建议或注意事项"""

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(memory.get_context()[-4:])  # 最近2轮
        messages.append({"role": "user", "content": user_message})

        async for chunk in self.llm.chat_stream(messages):
            yield chunk

    async def _recommend_from_childcare(
        self,
        user_input: str,
        childcare_results: list,
        memory: ShortTermMemory,
        profile: Optional[UserProfile] = None
    ) -> AsyncGenerator[str, None]:
        """从育儿问题延伸到产品推荐"""
        system_prompt = """你是一位专业的育儿顾问和产品推荐专家。

当用户咨询育儿问题时，在解答问题的同时，可以适时推荐相关的育儿产品。
推荐要自然融入，不要生硬推销。"""

        context_text = self._build_context(childcare_results)

        user_message = f"""用户咨询育儿问题，请在解答的同时，择机推荐合适的产品。

【参考资料】
{context_text}

【用户问题】
{user_input}

【回答要求】
1. 先解答用户的育儿问题
2. 自然地引入产品推荐（如果有相关产品）
3. 推荐要适度，不要喧宾夺主
4. 标注信息来源"""

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(memory.get_context()[-4:])
        messages.append({"role": "user", "content": user_message})

        async for chunk in self.llm.chat_stream(messages):
            yield chunk

    def _build_system_prompt(self, profile: Optional[UserProfile] = None) -> str:
        """构建系统提示"""
        base_prompt = """你是一位专业的育儿产品顾问，精通各类母婴产品的特点和优势。

你的职责：
- 根据家长需求推荐合适的产品
- 提供专业的产品对比和建议
- 帮助家长做出明智的购买决策

回答风格：
- 专业可信，有理有据
- 亲切推荐，不强推销
- 突出产品优势，但客观公正"""

        if profile:
            baby_context = profile.get_baby_context()
            if baby_context:
                base_prompt += f"\n\n当前宝宝信息：{baby_context}\n请根据宝宝情况推荐合适的产品。"

        return base_prompt

    def _build_context(self, retrieval_results: list) -> str:
        """构建检索上下文"""
        context_parts = []
        for i, r in enumerate(retrieval_results[:5], 1):
            source = r.get("source", "产品知识库")
            content = r.get("content", "")
            context_parts.append(f"[产品信息{i}: {source}]\n{content}")

        return "\n\n".join(context_parts)
