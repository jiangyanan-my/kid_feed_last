"""
LLM调用封装模块
支持豆包和GLM模型
"""
import httpx
import json
from typing import AsyncGenerator, Optional, List, Dict
from config import get_model_config, PRIMARY_MODEL, FALLBACK_MODEL, MAX_TOKENS, TEMPERATURE
from loguru import logger


class LLMClient:
    """LLM客户端封装"""

    def __init__(self, model_type: str = None):
        self.model_type = model_type or PRIMARY_MODEL
        self.config = get_model_config(self.model_type)
        self.client = httpx.AsyncClient(timeout=60.0)

    async def close(self):
        await self.client.aclose()

    def _build_request_body(
        self,
        messages: List[Dict],
        stream: bool = False,
        temperature: float = TEMPERATURE,
        max_tokens: int = MAX_TOKENS
    ) -> dict:
        """构建请求体"""
        return {
            "model": self.config["model"],
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream
        }

    async def chat(
        self,
        messages: List[Dict],
        temperature: float = TEMPERATURE,
        max_tokens: int = MAX_TOKENS
    ) -> str:
        """同步对话"""
        try:
            response = await self.client.post(
                f"{self.config['api_base']}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.config['api_key']}",
                    "Content-Type": "application/json"
                },
                json=self._build_request_body(messages, stream=False, temperature=temperature, max_tokens=max_tokens)
            )
            response.raise_for_status()
            result = response.json()
            return result["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            # 尝试备用模型
            if self.model_type != FALLBACK_MODEL:
                logger.info(f"尝试备用模型: {FALLBACK_MODEL}")
                fallback_client = LLMClient(FALLBACK_MODEL)
                return await fallback_client.chat(messages, temperature, max_tokens)
            raise

    async def chat_stream(
        self,
        messages: List[Dict],
        temperature: float = TEMPERATURE,
        max_tokens: int = MAX_TOKENS
    ) -> AsyncGenerator[str, None]:
        """流式对话"""
        try:
            async with self.client.stream(
                "POST",
                f"{self.config['api_base']}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.config['api_key']}",
                    "Content-Type": "application/json"
                },
                json=self._build_request_body(messages, stream=True, temperature=temperature, max_tokens=max_tokens)
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            if chunk["choices"][0].get("delta", {}).get("content"):
                                yield chunk["choices"][0]["delta"]["content"]
                        except:
                            continue
        except Exception as e:
            logger.error(f"流式LLM调用失败: {e}")
            # 降级为非流式
            result = await self.chat(messages, temperature, max_tokens)
            yield result


class LLMManager:
    """LLM管理器"""

    _instances: Dict[str, LLMClient] = {}

    @classmethod
    def get_client(cls, model_type: str = None) -> LLMClient:
        """获取LLM客户端"""
        model_type = model_type or PRIMARY_MODEL
        if model_type not in cls._instances:
            cls._instances[model_type] = LLMClient(model_type)
        return cls._instances[model_type]

    @classmethod
    async def close_all(cls):
        """关闭所有客户端"""
        for client in cls._instances.values():
            await client.close()
        cls._instances.clear()
