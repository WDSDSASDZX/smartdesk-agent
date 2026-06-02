"""Text splitting wrapper with chunk metadata enrichment."""
from collections import defaultdict
# 访问不存在的键时，自动创建该键并赋值为0
from typing import List, Tuple
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.utils import config

class TextSplitter:
    """Build and apply a RecursiveCharacterTextSplitter from project config."""
    def __init__(self):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap,
            separators=config.separators,
        )

    @staticmethod
    #为每个原始文档内部分块独立编号
    def _source_key(doc: Document) -> Tuple[str, int]:
        metadata = doc.metadata or {}
        return (
            str(metadata.get("source", "__unknown_source__")),
            int(metadata.get("doc_index", 0) or 0),
        )

    def split_documents(self, docs: List[Document]) -> List[Document]:
        """Split documents and annotate global and source-local chunk ids."""
        split_docs = self.splitter.split_documents(docs)
        # source_counters = defaultdict(int)的唯一作用：为每个原始文档内部的分块生成独立、连续、从0开始的编号
        source_counters = defaultdict(int)
        for global_chunk_id, doc in enumerate(split_docs):
            if doc.metadata is None:
                doc.metadata = {}
            source_key = self._source_key(doc)  # 结果是：**(字符串, 整数)** 这样的元组
            source_chunk_id = source_counters[source_key]  # 结果是：**整数 0、1、2...**
            source_counters[source_key] += 1
            doc.metadata["global_chunk_id"] = global_chunk_id
            doc.metadata["source_chunk_id"] = source_chunk_id
            doc.metadata["chunk_size"] = len(doc.page_content)

        return split_docs


if __name__ == "__main__":
    # 1. 创建3个测试文档（模拟从文件加载的原始文档）
    raw_docs = [
        Document(
            page_content="人工智能是一门研究和开发用于模拟、延伸和扩展人的智能的理论、方法、技术及应用系统的技术科学。它试图了解智能的实质，并生产出一种新的能以人类智能相似的方式做出反应的智能机器。",
            metadata={"source": "人工智能导论.pdf", "doc_index": 0}
        ),
        Document(
            page_content="机器学习是人工智能的一个分支，它使计算机能够在没有明确编程的情况下学习。机器学习算法从数据中学习模式，并使用这些模式进行预测或决策。",
            metadata={"source": "机器学习基础.pdf", "doc_index": 1}
        ),
        Document(
            page_content="深度学习是机器学习的一个子集，它使用多层神经网络来学习数据的复杂表示。",
            metadata={"source": "深度学习入门.pdf", "doc_index": 2}
        )
    ]

    # 2. 创建分块器并执行分块
    splitter = TextSplitter()
    result_docs = splitter.split_documents(raw_docs)

    # 3. 打印最终结果
    print("=" * 80)
    print("分块完成！共生成", len(result_docs), "个分块")
    print("=" * 80)

    for i, doc in enumerate(result_docs):
        print(f"\n【分块 {i} 内容】")
        print(f"文本：{doc.page_content}")
        print(f"元数据：{doc.metadata}")
