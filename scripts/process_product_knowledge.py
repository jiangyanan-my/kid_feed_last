"""
产品知识处理脚本
将产品知识文档按行分块处理，生成检索用的JSON文件
"""
import json
import os
from pathlib import Path
from typing import List, Dict
import re

# 配置
PRODUCT_KNOWLEDGE_DIR = "产品知识"
OUTPUT_FILE = "output/product_chunks.json"


def read_excel_file(file_path: str) -> List[Dict]:
    """读取Excel文件"""
    try:
        import pandas as pd
        df = pd.read_excel(file_path)
        chunks = []

        for idx, row in df.iterrows():
            # 将每行转换为一个知识块
            content_parts = []
            for col in df.columns:
                value = row.get(col)
                if pd.notna(value) and str(value).strip():
                    content_parts.append(f"{col}: {value}")

            if content_parts:
                content = "\n".join(content_parts)
                chunks.append({
                    "content": content,
                    "source": os.path.basename(file_path),
                    "row_index": int(idx),
                    "type": "product"
                })

        return chunks
    except Exception as e:
        print(f"读取Excel文件失败 {file_path}: {e}")
        return []


def read_docx_file(file_path: str) -> List[Dict]:
    """读取Word文档"""
    try:
        from docx import Document
        doc = Document(file_path)
        chunks = []

        current_content = []
        current_title = ""

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue

            # 判断是否为标题
            if para.style.name.startswith('Heading') or len(text) < 30 and text.endswith(('：', ':', '?', '？')):
                # 保存之前的内容
                if current_content:
                    content = "\n".join(current_content)
                    chunks.append({
                        "content": content,
                        "source": os.path.basename(file_path),
                        "section": current_title,
                        "type": "product"
                    })
                    current_content = []

                current_title = text
            else:
                current_content.append(text)

        # 保存最后的内容
        if current_content:
            content = "\n".join(current_content)
            chunks.append({
                "content": content,
                "source": os.path.basename(file_path),
                "section": current_title,
                "type": "product"
            })

        return chunks
    except Exception as e:
        print(f"读取Word文档失败 {file_path}: {e}")
        return []


def read_pdf_file(file_path: str) -> List[Dict]:
    """读取PDF文件"""
    try:
        import pdfplumber

        chunks = []
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages):
                text = page.extract_text()
                if text and text.strip():
                    chunks.append({
                        "content": text.strip(),
                        "source": os.path.basename(file_path),
                        "page": i + 1,
                        "type": "product"
                    })

        return chunks
    except Exception as e:
        print(f"读取PDF文件失败 {file_path}: {e}")
        return []


def process_file(file_path: str) -> List[Dict]:
    """根据文件类型处理文件"""
    ext = Path(file_path).suffix.lower()

    if ext in ['.xlsx', '.xls']:
        return read_excel_file(file_path)
    elif ext in ['.docx', '.doc']:
        return read_docx_file(file_path)
    elif ext == '.pdf':
        return read_pdf_file(file_path)
    else:
        print(f"不支持的文件类型: {ext}")
        return []


def clean_content(content: str) -> str:
    """清理内容"""
    # 移除多余的空白
    content = re.sub(r'\s+', ' ', content)
    # 移除特殊字符
    content = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', content)
    return content.strip()


def process_all_files():
    """处理所有产品知识文件"""
    all_chunks = []

    # 遍历产品知识目录
    knowledge_dir = Path(PRODUCT_KNOWLEDGE_DIR)
    if not knowledge_dir.exists():
        print(f"产品知识目录不存在: {PRODUCT_KNOWLEDGE_DIR}")
        return

    for file_path in knowledge_dir.rglob('*'):
        if file_path.is_file() and file_path.suffix.lower() in ['.xlsx', '.xls', '.docx', '.doc', '.pdf']:
            print(f"处理文件: {file_path}")
            chunks = process_file(str(file_path))
            print(f"  提取到 {len(chunks)} 个知识块")
            all_chunks.extend(chunks)

    # 清理内容
    for chunk in all_chunks:
        chunk["content"] = clean_content(chunk["content"])

    # 过滤空内容
    all_chunks = [c for c in all_chunks if c["content"] and len(c["content"]) > 10]

    # 确保输出目录存在
    output_dir = Path(OUTPUT_FILE).parent
    output_dir.mkdir(parents=True, exist_ok=True)

    # 保存结果
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)

    print(f"\n处理完成！共生成 {len(all_chunks)} 个产品知识块")
    print(f"输出文件: {OUTPUT_FILE}")


if __name__ == "__main__":
    process_all_files()
