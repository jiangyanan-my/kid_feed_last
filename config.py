"""
育儿智能体系统配置文件
"""
import os
from typing import Optional

# ============ 模型配置 ============
# 豆包模型配置
DOUBAO_API_KEY = os.getenv("DOUBAO_API_KEY", "ce1c6eef-e887-4f70-82df-6e60452d5964")
DOUBAO_API_BASE = os.getenv("DOUBAO_API_BASE", "https://ark.cn-beijing.volces.com/api/v3")
DOUBAO_MODEL = os.getenv("DOUBAO_MODEL", "doubao-seed-2-0-pro-260215")

# GLM模型配置
GLM_API_KEY = os.getenv("GLM_API_KEY", "sk-oiQZ34OKClVRhF0b7sedakiU1y7ZpblnHOHf4r4sbeLDVhSl")
GLM_API_BASE = os.getenv("GLM_API_BASE", "https://newapi.epsq.cn")
GLM_MODEL = os.getenv("GLM_MODEL", "glm-5")

# ============ 模型选择 ============
# 主模型用于意图识别、对话生成
PRIMARY_MODEL = "doubao"  # doubao / glm
# 备用模型
FALLBACK_MODEL = "glm"

# ============ 知识库配置 ============
KNOWLEDGE_BASE_DIR = "output"
PROCESSED_CHUNKS_FILE = os.path.join(KNOWLEDGE_BASE_DIR, "processed_chunks.json")
VECTOR_DB_FILE = os.path.join(KNOWLEDGE_BASE_DIR, "vector_db.faiss")
METADATA_FILE = os.path.join(KNOWLEDGE_BASE_DIR, "metadata.pkl")

# 产品知识库（待处理）
PRODUCT_KNOWLEDGE_DIR = "产品知识"
PRODUCT_CHUNKS_FILE = os.path.join(KNOWLEDGE_BASE_DIR, "product_chunks.json")
PRODUCT_VECTOR_DB_FILE = os.path.join(KNOWLEDGE_BASE_DIR, "product_vector_db.faiss")
PRODUCT_METADATA_FILE = os.path.join(KNOWLEDGE_BASE_DIR, "product_metadata.pkl")

# ============ 检索配置 ============
# 关键词检索配置
TOP_K_RETRIEVAL = 5  # 检索返回的top-k结果
KEYWORD_MATCH_THRESHOLD = 0.3
MIN_KEYWORD_MATCH = 1  # 最少匹配关键词数量

# ============ 安全审查配置 ============
# 敏感词列表
SENSITIVE_KEYWORDS = {
    "violence": ["暴力", "杀人", "自杀", "伤害", "攻击"],
    "porn": ["色情", "裸体", "性行为"],
    "life_safety": ["窒息", "溺水", "中毒", "触电", "严重出血", "昏迷", "抽搐", "高烧惊厥","呼吸困难","嘴唇发紫","意识不清","误食异物","严重过敏"]
}

# ============ 外部搜索配置 ============
EXTERNAL_SEARCH_TIMEOUT = 5  # 秒
EXTERNAL_SEARCH_RETRY = 3
EXTERNAL_SEARCH_WHITELIST = [
    "dxy.com",  # 丁香医生
    "aap.org",  # 美国儿科学会
    "who.int",  # 世界卫生组织
    "babycenter.com",
    "parenting.com"
]

# ============ 对话配置 ============
MAX_HISTORY_TURNS = 10  # 滑动窗口保留的最大对话轮数
MAX_TOKENS = 4096
TEMPERATURE = 0.7

# ============ 免责声明 ============
DISCLAIMER = "\n\n⚠️ 本内容仅供参考，如果宝宝出现不适或健康问题，请及时咨询专业医生的意见。"

# ============ 用户档案配置 ============
USER_PROFILE_DIR = "data/user_profiles"
SESSION_DIR = "data/sessions"

# ============ API配置 ============
API_HOST = "0.0.0.0"
API_PORT = 8088

# ============ 日志配置 ============
LOG_LEVEL = "INFO"
LOG_FILE = "logs/agent.log"


def get_model_config(model_type: str = "doubao") -> dict:
    """获取模型配置"""
    configs = {
        "doubao": {
            "api_key": DOUBAO_API_KEY,
            "api_base": DOUBAO_API_BASE,
            "model": DOUBAO_MODEL
        },
        "glm": {
            "api_key": GLM_API_KEY,
            "api_base": GLM_API_BASE,
            "model": GLM_MODEL
        }
    }
    return configs.get(model_type, configs["doubao"])
