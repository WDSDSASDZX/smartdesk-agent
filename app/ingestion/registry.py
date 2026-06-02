"""File-level ingestion registry."""
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from app.utils import config
from app.utils.file_utils import file_info
from app.utils.hash_utils import file_md5
from app.utils.json_utils import load_json_file, save_json_file

class FileRegistry:
    """Track ingested files by content hash."""
    def __init__(self, registry_path: Optional[str] = None):
        self.registry_path = registry_path or config.md5_path
        self.registry = self._load_registry()

    def _load_registry(self) -> Dict[str, Any]:
        """Load registry JSON; return an empty registry if it is empty or broken."""
        # 路径1：文件根本不存在 → 直接返回空字典
        if not os.path.exists(self.registry_path):
            return {}
        try:
            # 尝试加载JSON文件
            data = load_json_file(self.registry_path, default={})
            # 路径2：加载成功，且数据是字典类型 → 正常返回数据
            if isinstance(data, dict):
                return data
        # 路径3：加载过程中发生错误 → 备份损坏文件，返回空字典
        except (OSError, ValueError):
            self._backup_corrupt_registry()
            return {}
        # 路径4：加载成功，但数据不是字典类型 → 备份损坏文件，返回空字典
        self._backup_corrupt_registry()
        return {}

    # 保留损坏的文件用于后续调试，而不是直接删除它
    def _backup_corrupt_registry(self) -> None:
        """Keep a broken registry file for debugging instead of deleting it."""
        # 1. 先检查原文件是否存在
        if not os.path.exists(self.registry_path):
            return  # 文件都不存在，直接返回，什么也不做
        # 2. 生成精确到秒的UTC时间戳
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        # 3. 构造备份文件路径
        backup_path = f"{self.registry_path}.corrupt.{timestamp}"
        # 4. 原子性地将原文件重命名为备份文件
        try:
            os.replace(self.registry_path, backup_path)
        except OSError:
            pass  # 备份失败就忽略，不影响主程序运行

    def save(self) -> None:
        """Persist registry data to JSON."""
        #1.提取路径目录部分
        registry_dir = os.path.dirname(self.registry_path)
        #2.确保存在
        if registry_dir:
            os.makedirs(registry_dir, exist_ok=True)
        #3.保存注册表
        save_json_file(self.registry_path, self.registry)

    @staticmethod
    def file_hash(file_path: str) -> str:
        """Compatibility wrapper around the shared file hash helper."""
        #1.返回文件MD5值，文件的一般需要分块读取
        return file_md5(file_path)

    def is_ingested(self, file_path: str) -> bool:
        """Return True when this file content hash has a registry record."""
        #1.判断文件的MD5是否存在注册表里
        return self.file_hash(file_path) in self.registry

    def get_record(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get the registry record for a file path."""
        #1.record存放信息的，获取文件的信息，通过MD5值
        return self.registry.get(self.file_hash(file_path))

    #register是文件MD5作为键，record作为值的字典
    def register(
            self,
            file_path: str,
            *,
            vector_store: Optional[str] = None,
            extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        #1.取文件MD5值
        file_hash = self.file_hash(file_path)
        #2.设置record的值
        record = {
            "file_hash": file_hash,
            **file_info(file_path),
            "ingested_at": datetime.now(timezone.utc).isoformat(),
            "status": "completed",
        }
        #3.如果这些参数有就加进去
        if vector_store is not None:
            record["vector_store"] = vector_store

        if extra:
            record.update(extra)

        self.registry[file_hash] = record
        self.save()

        return record

    def remove(self, file_path: str) -> None:
        """Remove one file registry record."""
        #1.取文件MD5值后删除在注册表中的内容
        file_hash = self.file_hash(file_path)
        if file_hash in self.registry:
            del self.registry[file_hash]
            self.save()



