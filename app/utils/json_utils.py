"""JSON helpers shared by storage, ingestion, memory, and evaluation."""
import json
from pathlib import Path
from typing import Any, Dict, Union

PathLike = Union[str, Path]

def json_safe(value: Any) -> Any:
    """Convert common non-JSON values into JSON-serializable values."""
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    if isinstance(value, set):
        return [json_safe(v) for v in sorted(value, key=str)]
    if isinstance(value, Path):
        return str(value)
    return value

# *后面的所有参数，在调用函数时必须以关键字参数的形式传递，不能作为位置参数传递。
def load_json_file(path: PathLike, default: Any = None, *, allow_empty: bool = True) -> Any:
    file_path = Path(path)
    if not file_path.exists():
        return default
    with file_path.open("r", encoding="utf-8-sig") as f:
    #with open(file_path,"r", encoding="utf-8-sig") as f:功能一样
        content = f.read().strip()
    if not content and allow_empty:
        return default
    return json.loads(content)


def save_json_file(path: PathLike, data: Any, *, indent: int = 2) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    # Python的文件打开模式中，所有以w、a、x开头的模式都会在文件不存在时自动创建文件。
    with file_path.open("w", encoding="utf-8") as f:
        json.dump(json_safe(data), f, ensure_ascii=False, indent=indent)


def require_json_object(data: Any) -> Dict[str, Any]:
    """Return a dict or raise a clear error when the JSON shape is wrong."""
    if isinstance(data, dict):
        return data
    raise ValueError("Expected a JSON object")


