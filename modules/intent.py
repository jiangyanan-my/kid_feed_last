"""
意图识别模块 - 优化版
优先关键词匹配，减少LLM调用，提升响应速度
"""
from typing import Dict, List, Optional
from loguru import logger
import json


class IntentRecognizer:
    """意图识别器 - 优化版"""

    # 意图类别
    INTENT_CHILDREN_CARE = "children_care"  # 育儿相关
    INTENT_PRODUCT = "product"  # 产品相关
    INTENT_CHAT = "chat"  # 闲聊

    # 育儿关键词（扩展覆盖面）
    CHILDREN_KEYWORDS = [
        # 称呼
        "宝宝", "婴儿", "孩子", "小孩", "幼儿", "新生儿", "胎儿", "孕妇", "妈妈", "宝妈",
        # 喂养
        "喂养", "喂奶", "母乳", "奶粉", "辅食", "断奶", "奶量", "吃奶", "喝奶", "吐奶", "打嗝",
        # 睡眠
        "睡眠", "睡觉", "哄睡", "夜醒", "作息", "午睡", "哭闹", "落地醒", "闹觉",
        # 护理
        "护理", "洗澡", "换尿布", "红屁股", "湿疹", "皮肤", "穿衣", "尿布", "纸尿裤", "屁屁",
        # 发育
        "发育", "成长", "身高", "体重", "长牙", "学走路", "说话", "翻身", "爬", "坐", "抬头",
        # 健康
        "感冒", "发烧", "咳嗽", "腹泻", "便秘", "过敏", "健康", "生病", "不舒服", "鼻塞", "流鼻涕",
        # 疫苗
        "疫苗", "接种", "打针", "预防针",
        # 早教
        "早教", "启蒙", "游戏", "玩具", "学习", "绘本",
        # 常见问题
        "怎么办", "如何", "怎样", "正常吗", "多久",
    ]

    # 产品关键词
    PRODUCT_KEYWORDS = [
        # 产品相关
        "产品", "推荐", "品牌", "对比", "选择", "购买", "价格", "优惠", "活动", "买",
        # 配方相关
        "配方", "成分", "营养", "功效", "功能", "段位",
        # 品牌名
        "金领冠", "珍护", "铂萃", "睿护", "塞纳牧", "菁赐", "伊利", "奶粉",
        # 段位
        "1段", "2段", "3段", "一段", "二段", "三段",
        # 常见问法
        "哪个好", "哪个牌子", "什么牌子", "怎么样", "好不好", "区别", "对比", "更适合",
    ]

    # 闲聊关键词
    CHAT_KEYWORDS = [
        "你好", "在吗", "谢谢", "感谢", "再见", "早上好", "晚上好", "下午好",
        "哈哈", "呵呵", "嘻嘻", "你好呀", "哈喽", "嗨",
    ]

    # 简单缓存
    _cache: Dict[str, Dict] = {}
    _cache_max_size = 100

    def __init__(self):
        self.llm = None  # 延迟初始化

    def _get_llm(self):
        """延迟初始化LLM客户端"""
        if self.llm is None:
            from modules.llm import LLMManager
            self.llm = LLMManager.get_client()
        return self.llm

    def _keyword_match(self, user_input: str) -> Dict[str, int]:
        """关键词匹配"""
        scores = {
            self.INTENT_CHILDREN_CARE: 0,
            self.INTENT_PRODUCT: 0,
            self.INTENT_CHAT: 0
        }

        for keyword in self.CHILDREN_KEYWORDS:
            if keyword in user_input:
                scores[self.INTENT_CHILDREN_CARE] += 1

        for keyword in self.PRODUCT_KEYWORDS:
            if keyword in user_input:
                scores[self.INTENT_PRODUCT] += 1

        for keyword in self.CHAT_KEYWORDS:
            if keyword in user_input:
                scores[self.INTENT_CHAT] += 1

        return scores

    def _get_sub_category(self, user_input: str) -> str:
        """获取育儿问题的子类别"""
        categories = {
            "feeding": ["喂养", "喂奶", "母乳", "奶粉", "辅食", "断奶", "吃饭", "奶量", "吃奶", "喝奶"],
            "sleep": ["睡眠", "睡觉", "哄睡", "夜醒", "作息", "午睡", "哭闹", "闹觉"],
            "care": ["护理", "洗澡", "换尿布", "红屁股", "湿疹", "皮肤", "穿衣", "尿布"],
            "education": ["早教", "启蒙", "游戏", "玩具", "学习", "绘本", "说话", "走路"],
            "health": ["感冒", "发烧", "咳嗽", "腹泻", "便秘", "疫苗", "过敏", "健康", "生病", "不舒服"]
        }

        for category, keywords in categories.items():
            for keyword in keywords:
                if keyword in user_input:
                    return category

        return "general"

    def _get_cache(self, key: str) -> Optional[Dict]:
        """获取缓存"""
        return self._cache.get(key)

    def _set_cache(self, key: str, value: Dict):
        """设置缓存"""
        if len(self._cache) >= self._cache_max_size:
            # 简单清理：清除一半
            keys = list(self._cache.keys())[:self._cache_max_size // 2]
            for k in keys:
                del self._cache[k]
        self._cache[key] = value

    async def recognize(self, user_input: str, use_llm: bool = True) -> Dict:
        """
        意图识别 - 优化版

        优先级：
        1. 缓存命中
        2. 关键词匹配（高置信度直接返回）
        3. LLM识别（仅在模糊情况）
        """
        # 1. 检查缓存
        cache_key = user_input.strip().lower()
        cached = self._get_cache(cache_key)
        if cached:
            logger.debug(f"缓存命中: {cached}")
            return cached

        # 2. 关键词匹配
        scores = self._keyword_match(user_input)
        total_children = scores[self.INTENT_CHILDREN_CARE]
        total_product = scores[self.INTENT_PRODUCT]
        total_chat = scores[self.INTENT_CHAT]

        # 3. 根据匹配结果决定
        result = None

        # 聊天优先（如果有明显聊天特征）
        if total_chat >= 1 and total_children == 0 and total_product == 0:
            result = {
                "intent": self.INTENT_CHAT,
                "confidence": 0.9,
                "sub_category": "greeting" if "你好" in user_input or "在吗" in user_input else "other"
            }

        # 育儿问题明确（育儿关键词>=2，产品关键词<2）
        elif total_children >= 2 and total_product < 2:
            result = {
                "intent": self.INTENT_CHILDREN_CARE,
                "confidence": 0.85,
                "sub_category": self._get_sub_category(user_input)
            }

        # 产品问题明确（产品关键词>=2，育儿关键词<2）
        elif total_product >= 2 and total_children < 2:
            result = {
                "intent": self.INTENT_PRODUCT,
                "confidence": 0.85,
                "sub_category": "product_inquiry"
            }

        # 产品关键词明显多于育儿
        elif total_product > total_children and total_product >= 1:
            result = {
                "intent": self.INTENT_PRODUCT,
                "confidence": 0.7,
                "sub_category": "product_inquiry"
            }

        # 育儿关键词明显多于产品
        elif total_children > total_product and total_children >= 1:
            result = {
                "intent": self.INTENT_CHILDREN_CARE,
                "confidence": 0.7,
                "sub_category": self._get_sub_category(user_input)
            }

        # 4. 如果关键词匹配不明确，使用LLM
        if result is None and use_llm:
            result = await self._llm_recognize(user_input)

        # 5. 默认为育儿问题
        if result is None:
            result = {
                "intent": self.INTENT_CHILDREN_CARE,
                "confidence": 0.5,
                "sub_category": "general"
            }

        # 缓存结果
        self._set_cache(cache_key, result)
        return result

    async def _llm_recognize(self, user_input: str) -> Optional[Dict]:
        """使用LLM进行意图识别（简化prompt）"""
        # 简化的prompt，减少token
        prompt = f"""判断意图返回JSON：
"{user_input}"
意图: children_care(育儿)/product(产品)/chat(闲聊)
返回: {{"intent":"意图","confidence":0.9,"sub_category":"feeding/sleep/care/education/health/recommend/compare/greeting/other"}}"""

        try:
            llm = self._get_llm()
            response = await llm.chat([{"role": "user", "content": prompt}])
            # 清理响应
            response = response.strip()
            if response.startswith("```"):
                response = response.split("```")[1]
                if response.startswith("json"):
                    response = response[4:]
            result = json.loads(response.strip())
            return result
        except Exception as e:
            logger.warning(f"LLM意图识别失败: {e}")
            return None


# 全局实例
intent_recognizer = IntentRecognizer()
