# app/ingestion/dedup.py

from typing import Dict, List, Tuple
from langchain_core.documents import Document
from app.utils.hash_utils import text_md5
# =========================================================
# 文本hash
# =========================================================


def build_reference(
        metadata: dict
) -> dict:
    """
    构建原始引用信息

    每个reference对应：
    一个原始chunk来源
    """
    ref = dict(metadata)
    # 去除内部字段
    ref.pop("references", None)
    ref.pop("chunk_hash", None)
    ref.pop("reference_keys", None)
    ref.pop("chunk_id", None)
    ref.pop("source_doc_index", None)
    return ref



def build_reference_key(metadata: dict) -> Tuple:
    """
    构建reference唯一标识

    设计原则：
    1. 只包含能唯一标识一个来源的关键字段
    2. 所有字段都有合理的默认值，保证不会崩溃
    3. 默认值不会和真实业务值冲突
    4. 可以随时添加或移除字段
    """
    return (
        # 核心标识：文件路径，最可靠的来源标识
        metadata.get("source", "__unknown_source__"),
        # 辅助标识：文件名，方便人类阅读
        metadata.get("file_name", "__unknown_file__"),
        # 辅助标识：页码，PDF和Word文档特有
        metadata.get("page", 0),
        # 辅助标识：文档索引，多文档合并时特有
        metadata.get("doc_index", 0),
        # 辅助标识：源文档内的块ID，分割器生成
        metadata.get("source_chunk_id", 0),
    )


def dedup_documents(
        docs: List[Document]
) -> List[Document]:
    """
    chunk级去重

    功能：
    1. 相同chunk去重
    2. 自动过滤空chunk
    3. 保留完整原始引用关系
    4. 支持citation/source trace
    5. reference稳定去重
    """
    # chunk_hash -> Document
    unique_docs: Dict[str, Document] = {}
    for doc in docs:
        content = doc.page_content.strip()
        # 空chunk跳过
        if not content:
            continue
        h = text_md5(content, normalize=True)
        raw_metadata = dict(doc.metadata)
        current_ref = build_reference(raw_metadata)
        current_ref_key = build_reference_key(
            raw_metadata
        )
        if h not in unique_docs:
            metadata = {
                "chunk_hash": h,
            #     如果 references 用集合：直接报错！因为集合不能存字典。
            # 如果 reference_keys用列表：巨慢 + 重复！列表查重慢，还会加重复来源。
            "references": [
                    current_ref
                ],
                "reference_keys": {
                    current_ref_key
                },
            }
            unique_docs[h] = Document(
                page_content=content,
                metadata=metadata,
            )

        else:
            exist_doc = unique_docs[h]
            metadata = exist_doc.metadata
            refs = metadata["references"]
            ref_keys = metadata["reference_keys"]
            if current_ref_key not in ref_keys:
                # 列表追加用append集合添加用add
                refs.append(current_ref)
                ref_keys.add(
                    current_ref_key
                )
    # 最终清理
    result_docs: List[Document] = []
    for doc in unique_docs.values():
        metadata = doc.metadata
        # set不可JSON序列化
        # 最终移除内部字段
        metadata.pop(
            "reference_keys",
            None
        )
        result_docs.append(doc)
    return result_docs
# 运行展示
# [
#     # 第一个去重文档（合并了2个来源）
#     Document(
#         page_content="人工智能是一门研究如何使计算机模拟人类智能的学科",
#         metadata={
#             "chunk_hash": "a1b2c3d4e5f6g7h8",
#             "references": [
#                 {
#                     "source": "/data/docs/file1.pdf",
#                     "file_name": "人工智能导论.pdf",
#                     "page": 1,
#                     "doc_index": 0,
#                     "source_chunk_id": 5,
#                     "author": "张三",
#                     "publish_date": "2025-01-01"
#                 },
#                 {
#                     "source": "/data/docs/file2.pdf",
#                     "file_name": "AI技术白皮书.pdf",
#                     "page": 3,
#                     "doc_index": 1,
#                     "source_chunk_id": 12,
#                     "author": "李四",
#                     "publish_date": "2025-03-15"
#                 }
#             ]
#         }
#     ),
#     # 第二个去重文档（唯一内容）
#     Document(
#         page_content="机器学习是人工智能的核心分支，专注于从数据中学习规律",
#         metadata={
#             "chunk_hash": "9876543210fedcba",
#             "references": [
#                 {
#                     "source": "/data/docs/file1.pdf",
#                     "file_name": "人工智能导论.pdf",
#                     "page": 2,
#                     "doc_index": 0,
#                     "source_chunk_id": 8,
#                     "author": "张三",
#                     "publish_date": "2025-01-01"
#                 }
#             ]
#         }
#     )
# ]
# =========================================================
# 测试
# =========================================================

if __name__ == "__main__":

    doc1 = Document(
        page_content="人类",
        metadata={
            "source": "1.txt",
            "page": 1,
            "doc_index": 0,
            "source_chunk_id": 0,
        }
    )

    doc2 = Document(
        page_content="人类",
        metadata={
            "source": "2.txt",
            "page": 3,
            "doc_index": 1,
            "source_chunk_id": 0,
        }
    )

    doc3 = Document(
        page_content="人类",
        metadata={
            "source": "1.txt",
            "page": 1,
            "doc_index": 0,
            "source_chunk_id": 0,
        }
    )

    result = dedup_documents(
        [doc1, doc2, doc3]
    )

    for d in result:

        print("\n内容:")
        print(d.page_content)

        print("\nmetadata:")
        print(d.metadata)

        print("=" * 50)
