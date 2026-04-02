"""
安全审查模块
检测敏感内容和生命安全问题
"""
from typing import Tuple
from config import SENSITIVE_KEYWORDS
from loguru import logger
import re


class SafetyChecker:
    """安全审查器"""

    def __init__(self):
        self.sensitive_keywords = SENSITIVE_KEYWORDS

    def check(self, user_input: str) -> Tuple[bool, str, str]:
        """
        安全审查

        Returns:
            Tuple[is_safe, category, response]:
            - is_safe: 是否安全
            - category: 类别 (safe, violence, porn, life_safety)
            - response: 如果不安全，返回的响应内容
        """
        user_input_lower = user_input.lower()

        # 检查涉黄内容
        for keyword in self.sensitive_keywords.get("porn", []):
            if keyword in user_input_lower:
                logger.warning(f"检测到敏感词(涉黄): {keyword}")
                return False, "porn", "敏感问题，无法回答。"

        # 检查涉暴内容
        for keyword in self.sensitive_keywords.get("violence", []):
            if keyword in user_input_lower:
                logger.warning(f"检测到敏感词(涉暴): {keyword}")
                return False, "violence", "敏感问题，无法回答。"

        # 检查生命安全问题
        for keyword in self.sensitive_keywords.get("life_safety", []):
            if keyword in user_input_lower:
                logger.warning(f"检测到生命安全关键词: {keyword}")
                return False, "life_safety", self._get_life_safety_response(keyword)

        return True, "safe", ""

    def _get_life_safety_response(self, keyword: str) -> str:
        """生成生命安全问题的响应"""
        return f"""⚠️ 检测到您的问题可能涉及紧急健康状况！

关于"{keyword}"相关的情况，这可能需要立即的专业医疗处理。

**建议您立即：**
1. 拨打急救电话：120
2. 前往最近的医院急诊
3. 如有需要，联系您的儿科医生

请不要等待，及时寻求专业医疗帮助！

⚠️ 本内容仅供参考，不构成医疗诊断，如有不适请及时就诊。"""

    def is_emergency(self, user_input: str) -> bool:
        """判断是否为紧急情况"""
        is_safe, category, _ = self.check(user_input)
        return category == "life_safety"


# 全局实例
safety_checker = SafetyChecker()
