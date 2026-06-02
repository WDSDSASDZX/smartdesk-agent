from typing import List
import re
from langchain_core.documents import Document


_ZW_CHARS = ["\u200b", "\u200e", "\u200f", "\ufeff"]
# 零宽空格 \u200b、零宽左右标记 \u200e/\u200f、BOM 字符 \ufeff，这些字符不可见但会影响文本处理。

def _strip_zero_width(text: str) -> str:
	"""Remove invisible Unicode markers that can break retrieval matching."""
	for ch in _ZW_CHARS:
		text = text.replace(ch, "")
	return text

def _clean_str(text: str) -> str:
	"""清洗单个文本字符串并返回规范化结果（内部实现）。

	- 统一换行为 \n
	- 删除控制字符（0x00-0x08,0x0b-0x0c,0x0e-0x1f），保留常用的换行与制表
	- 去除零宽字符
	- 缩减连续空格与空行
	"""
	if not text:
		return ""

	# 统一换行
	text = text.replace("\r\n", "\n").replace("\r", "\n")

	# 删除不可见的零宽字符
	text = _strip_zero_width(text)

	# 删除除 \n, \t 之外的控制字符
	text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]+", "", text)

	# 合并超过2个连续换行为最多2个，保留段落边界
	text = re.sub(r"\n{3,}", "\n\n", text)

	# 将超过2个空白（含空格、制表）缩为单个空格
	text = re.sub(r"[ \t]{2,}", " ", text)

	# 去除每行首尾空白
	lines = [ln.strip() for ln in text.split("\n")]
	text = "\n".join(lines)

	# 去除行内多余空格（对中英混合做最小破坏）
	text = re.sub(r"[ ]{2,}", " ", text).strip()

	# 最终去除首尾空白
	return text

def clean_documents(docs: List[Document]) -> List[Document]:
		"""Clean document content while preserving metadata on each Document."""
		cleaned_docs: List[Document] = []
		for doc in docs:
			cleaned = _clean_str(doc.page_content)
			# 如果清洗后的内容是空的，直接跳过，不加入结果
			if not cleaned:
				continue
			new_doc = Document(
				page_content=cleaned,
				metadata=dict(doc.metadata) if doc.metadata else {},
			)#Document就page_content和metadata两个参数
			cleaned_docs.append(new_doc)
		return cleaned_docs



