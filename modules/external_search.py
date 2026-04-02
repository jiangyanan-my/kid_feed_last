"""
外部搜索工具模块
当知识库无结果时进行联网搜索
"""
import httpx
from typing import List, Dict, Optional
from config import EXTERNAL_SEARCH_TIMEOUT, EXTERNAL_SEARCH_RETRY, EXTERNAL_SEARCH_WHITELIST
from loguru import logger
from tenacity import retry, stop_after_attempt, retry_if_exception_type


class ExternalSearchTool:
    """外部搜索工具"""

    def __init__(self):
        self.timeout = EXTERNAL_SEARCH_TIMEOUT
        self.max_retries = EXTERNAL_SEARCH_RETRY
        self.whitelist = EXTERNAL_SEARCH_WHITELIST
        self.client = httpx.AsyncClient(timeout=self.timeout + 5)

    async def close(self):
        await self.client.aclose()

    @retry(
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(httpx.HTTPError),
        reraise=True
    )
    async def search(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        执行外部搜索

        Args:
            query: 搜索查询
            max_results: 最大结果数

        Returns:
            搜索结果列表
        """
        # TODO: 接入实际搜索API
        # 当前返回模拟结果，实际部署时替换为真实API
        logger.info(f"外部搜索: {query}")

        try:
            # 模拟搜索结果
            # 实际部署时可接入：
            # - Bing Search API
            # - Google Custom Search API
            # - 或其他专业育儿网站API

            results = await self._mock_search(query, max_results)
            return results

        except Exception as e:
            logger.error(f"外部搜索失败: {e}")
            return []

    async def _mock_search(self, query: str, max_results: int) -> List[Dict]:
        """模拟搜索结果（开发阶段使用）"""
        # 返回空结果，提示需要配置真实API
        return [{
            "title": "搜索功能待配置",
            "url": "",
            "snippet": "外部搜索API待配置，请接入Bing/Google或其他搜索服务",
            "source": "system"
        }]

    async def search_childcare_sites(self, query: str) -> List[Dict]:
        """搜索专业育儿网站"""
        # 添加育儿相关限定词
        childcare_query = f"育儿 {query} 婴幼儿"
        return await self.search(childcare_query)

    def _filter_whitelist(self, results: List[Dict]) -> List[Dict]:
        """过滤白名单域名"""
        filtered = []
        for result in results:
            url = result.get("url", "")
            for domain in self.whitelist:
                if domain in url:
                    filtered.append(result)
                    break
        return filtered


class SearchFallback:
    """搜索降级处理"""

    @staticmethod
    def get_fallback_response(query: str) -> str:
        """获取降级响应"""
        return f"""抱歉，关于"{query}"的问题，我暂时没有找到相关信息。

**建议您：**
1. 咨询专业儿科医生
2. 拨打妇幼保健热线：12320
3. 访问专业育儿网站获取更多信息

⚠️ 本内容仅供参考，不构成医疗诊断，如有不适请及时就诊。"""


# 全局实例
external_search = ExternalSearchTool()
