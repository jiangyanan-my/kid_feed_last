"""
知识库检索模块
基于关键词的育儿知识检索
"""
import json
import jieba
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from config import (
    PROCESSED_CHUNKS_FILE, PRODUCT_CHUNKS_FILE,
    TOP_K_RETRIEVAL, KEYWORD_MATCH_THRESHOLD, MIN_KEYWORD_MATCH
)
from loguru import logger


class KnowledgeRetriever:
    """知识库检索器"""

    def __init__(self):
        self.knowledge_base: List[Dict] = []
        self.product_base: List[Dict] = []
        self._load_knowledge_base()

    def _load_knowledge_base(self):
        """加载知识库"""
        # 加载育儿知识库
        if Path(PROCESSED_CHUNKS_FILE).exists():
            try:
                with open(PROCESSED_CHUNKS_FILE, "r", encoding="utf-8") as f:
                    self.knowledge_base = json.load(f)
                logger.info(f"加载育儿知识库成功，共 {len(self.knowledge_base)} 条记录")
            except Exception as e:
                logger.error(f"加载育儿知识库失败: {e}")

        # 加载产品知识库
        if Path(PRODUCT_CHUNKS_FILE).exists():
            try:
                with open(PRODUCT_CHUNKS_FILE, "r", encoding="utf-8") as f:
                    self.product_base = json.load(f)
                logger.info(f"加载产品知识库成功，共 {len(self.product_base)} 条记录")
            except Exception as e:
                logger.warning(f"产品知识库暂未就绪")

    def _tokenize(self, text: str) -> List[str]:
        """分词"""
        return list(jieba.cut(text))

    def _calculate_keyword_score(self, query: str, doc: Dict) -> Tuple[float, List[str]]:
        """
        计算关键词匹配分数
        返回 (分数, 匹配的关键词列表)
        """
        query_tokens = set(self._tokenize(query))
        # 过滤停用词
        query_tokens = {t for t in query_tokens if len(t) > 1}

        # 获取文档内容
        doc_content = doc.get("content", "") or doc.get("text", "")
        doc_tokens = set(self._tokenize(doc_content))

        # 计算交集
        matched = query_tokens & doc_tokens
        if len(matched) < MIN_KEYWORD_MATCH:
            return 0.0, []

        # 计算分数
        score = len(matched) / len(query_tokens) if query_tokens else 0
        return score, list(matched)

    def retrieve(
        self,
        query: str,
        knowledge_type: str = "children_care",
        top_k: int = TOP_K_RETRIEVAL
    ) -> List[Dict]:
        """
        检索知识库

        Args:
            query: 用户查询
            knowledge_type: 知识类型 (children_care / product)
            top_k: 返回数量

        Returns:
            检索结果列表，每项包含:
            - content: 内容
            - source: 来源
            - score: 匹配分数
            - matched_keywords: 匹配的关键词
        """
        # 选择知识库
        if knowledge_type == "product":
            base = self.product_base
        else:
            base = self.knowledge_base

        if not base:
            logger.warning(f"知识库为空: {knowledge_type}")
            return []

        # 计算所有文档的分数
        results = []
        for doc in base:
            score, matched_keywords = self._calculate_keyword_score(query, doc)
            if score >= KEYWORD_MATCH_THRESHOLD:
                results.append({
                    "content": doc.get("content", "") or doc.get("text", ""),
                    "source": doc.get("source", "知识库"),
                    "category": doc.get("category", ""),
                    "score": score,
                    "matched_keywords": matched_keywords
                })

        # 按分数排序并返回top_k
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]

    def retrieve_with_context(
        self,
        query: str,
        context: str = "",
        knowledge_type: str = "children_care",
        top_k: int = TOP_K_RETRIEVAL
    ) -> List[Dict]:
        """
        带上下文的检索
        将上下文和当前查询拼接后检索
        """
        if context:
            combined_query = f"{context}\n{query}"
        else:
            combined_query = query

        return self.retrieve(combined_query, knowledge_type, top_k)

    def get_relevant_context(self, query: str, knowledge_type: str = "children_care") -> str:
        """获取检索结果拼接的上下文"""
        results = self.retrieve(query, knowledge_type)
        if not results:
            return ""

        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(f"【参考{i}】(来源: {r['source']})\n{r['content']}")

        return "\n\n".join(context_parts)


# 全局实例
knowledge_retriever = KnowledgeRetriever()
