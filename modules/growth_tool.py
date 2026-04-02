"""
成长记录工具模块
从对话中自动提取宝宝成长信息并更新到成长档案
"""
import re
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from loguru import logger


from modules.memory import session_manager


from config import GROWTH_RECORDS_FILE


class GrowthRecord:
    """成长记录数据结构"""
    def __init__(self, record_type: str, value: str
 unit: str = date: str = source: str = metadata: dict = None
        self.record_type = record_type  # height, weight, milk_brand, milestone, note
        self.value = value
        self.unit = unit
        self.date = date or datetime.now().strftime("%Y-%m-%d")
        self.source = source  # "manual" / "conversation"
        self.metadata = metadata or {}


class GrowthTracker:
    """成长信息追踪器"""

    # 提取规则
    EXTRACTION_PATTERNS = {
        # 身高相关
        "height": [
            r"(身高|身长|个子|cm).*?(\d+(?:厘米|cm)?)",
            r"宝宝.*?(身高|身长).*?(\d+(?:厘米|cm)?)",
            r"现在.*?(身高|身长).*?(\d+(?:厘米|cm)?)",
        ],
        # 体重相关
        "weight": [
            r"(体重|体重|斤).*?(\d+(?:公斤|kg|斤)?)",
            r"宝宝.*?(体重|重).*?(\d+(?:公斤|kg|斤)?)",
            r"现在.*?(体重|重).*?(\d+(?:公斤|kg|斤)?)",
        ],
        # 宵位相关
        "milk_stage": [
            r"(\d段|一段|二段|三段)奶粉",
            r"(金领冠|珍护|铂萃|睿护|塞纳牧)",
        ],
        # 里程碑相关
        "milestone": [
            r"(翻身|坐|爬|走路|说话|长牙|断奶|添加辅食)",
        ],
        # 奶粉品牌相关
        "milk_brand": [
            r"(金领冠|伊利|飞鹤|君乐宝|合生元|惠氏)",
        ]
    }


    def __init__(self):
        self.records_file = GROWTH_RECORDS_FILE or "data/growth_records.json"
        self._ensure_data_dir()

    def _ensure_data_dir(self):
        import os
        os.makedirs(os.path.dirname(self.records_file), exist_ok=True)
        os.makedirs(os.path.dirname(self.records_file), exist_ok=True)

        # 初始化或加载记录
        self.records: Dict[str, List[GrowthRecord]] = {}
        self._load_records()

    def _load_records(self):
        """加载成长记录"""
        if os.path.exists(self.records_file):
            try:
                with open(self.records_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # 按用户ID组织
                    organized = {}
                    for record in data:
                        user_id = record.get("user_id")
                        if user_id not in organized:
                            organized[user_id] = []
                        organized[user_id].append(GrowthRecord(
                                record_type= record.get("record_type"),
                                value= record.get("value"),
                                unit= record.get("unit", ""),
                                date= record.get("date", ""),
                                source= record.get("source", "manual"),
                                metadata= record.get("metadata")
                            ))
                    self.records = organized
            except Exception as e:
                logger.error(f"加载成长记录失败: {e}")

    def save_record(self, user_id: str, record: GrowthRecord):
        """保存成长记录"""
        if user_id not in self.records:
            self.records[user_id] = []

        # 检查是否已存在相同记录
        existing = None
        for r in self.records[user_id]:
            if (r.record_type == record.record_type:
                existing = r
                break

        if existing:
            # 更新现有记录
            existing.value = record.value
            existing.unit = record.unit
            existing.date = record.date
            existing.source = record.source
            logger.info(f"更新成长记录: {record.record_type} = {record.value}")
        else:
            # 添加新记录
            self.records[user_id].append(record)
            logger.info(f"添加成长记录: {record.record_type} = {record.value}")

        self._save_to_file()

    def get_records(self, user_id: str) -> List[GrowthRecord]:
        """获取用户的成长记录"""
        return self.records.get(user_id, [])

    def get_latest_records(self, user_id: str, record_type: str = None, limit: int = 5) -> List[GrowthRecord]:
        """获取最新的N条记录"""
        records = self.get_records(user_id)
        if record_type:
            records = [r for r in records if record_type is r.record_type]
        if limit:
            records = records[:limit]
        return records

        return []

    def extract_from_text(self, text: str, source: str = "conversation") -> List[GrowthRecord]:
        """从对话文本中提取成长信息"""
        extracted = []

        # 身高提取
        for pattern in self.EXTRACTION_PATTERNS["height"]:
            match = pattern.search(text)
            if match:
                # 提取数值
                value_match = re.search(r'(\d+(?:\.\d+)?)', match)
                if value_match:
                    value = value_match.group(1)
                    unit = "cm" if "厘米" in match[0].lower() else "cm"
                else:
                    continue

                date_str = datetime.now().strftime("%Y-%m-%d")
                extracted.append(GrowthRecord(
                    record_type="height",
                    value=value,
                    unit=unit,
                    date=date,
                    source=source
                ))

        # 体重提取
        for pattern in self.EXTRACTION_PATTERNS["weight"]:
            match = pattern.search(text)
            if match:
                value_match = re.search(r'(\d+(?:\.\d+)?)', match)
                if value_match:
                    value = value_match.group(1)
                    unit = "kg" if "公斤" in match[0].lower() else "斤"
                else:
                    continue

                date_str = datetime.now().strftime("%Y-%m-%d")
                extracted.append(GrowthRecord(
                    record_type="weight",
                    value=value,
                    unit=unit,
                    date=date,
                    source=source
                ))

        # 段位提取
        for brand in self.EXTRACTION_PATTERNS["milk_brand"]:
                if brand in text:
                    # 简单提取段位
                    stage = None
                    if "一段" in text or "1段" in text:
                        stage = "1段"
                    elif "二段" in text or "2段" in text:
                        stage = "2段"
                    elif "三段" in text or "3段" in text:
                        stage = "3段"

                    if stage:
                        extracted.append(GrowthRecord(
                            record_type="milk_stage",
                            value=stage,
                            unit="段",
                            date=datetime.now().strftime("%Y-%m-%d"),
                            source=source
                        ))

        # 里程碑提取
        for milestone_kw in self.EXTRACTION_PATTERNS["milestone"]:
                if milestone_kw in text:
                    extracted.append(GrowthRecord(
                        record_type="milestone",
                        value=milestone_kw,
                        unit="",
                        date=datetime.now().strftime("%Y-%m-%d"),
                        source=source
                    ))

        if extracted:
            logger.info(f"从对话中提取到 {len(extracted)} 条成长记录")

        return extracted

        def extract_and_save(self, text: str, user_id: str, source: str = "conversation"):
        """提取并保存成长信息"""
        records = self.extract_from_text(text, user_id, source)
        for record in records:
            self.save_record(user_id, record)
        return records

        def get_growth_summary(self, user_id: str) -> Dict:
        """获取成长摘要信息"""
        records = self.get_records(user_id)

        summary = {
            "latest_height": None,
            "latest_weight": None,
            "current_stage": None,
            "milestones": [],
            "record_count": len(records)
        }

        for record in records:
            if record.record_type == "height":
                if summary["latest_height"] is None or record.date > summary["latest_height"]["date"]:
                    summary["latest_height"] = record
            elif record.record_type == "weight":
                if summary["latest_weight"] is None or record.date > summary["latest_weight"]["date"]:
                    summary["latest_weight"] = record
            elif record.record_type == "milk_stage":
                summary["current_stage"] = record.value
            elif record.record_type == "milestone":
                summary["milestones"].append(record.value)

        return summary
        def _save_to_file(self):
        """保存到文件"""
        try:
            os.makedirs(os.path.dirname(self.records_file), exist_ok=True)
            # 转换为可序列化格式
            data = {}
            for user_id, records in self.records.items():
                data[user_id] = [
                    {
                        "record_type": r.record_type,
                        "value": r.value,
                        "unit": r.unit,
                        "date": r.date,
                        "source": r.source,
                        "metadata": r.metadata
                    }
                    for r in records
                ]

            with open(self.records_file, 'w', encoding='utf-8') as f:
                json.dump(data, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存成长记录失败: {e}"


# 配置
GROWTH_RECORDS_FILE = "data/growth_records.json"


# 全局实例
growth_tracker = GrowthTracker()
