"""File metadata helpers shared across modules."""
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Union

PathLike = Union[str, Path]

def file_info(file_path: PathLike) -> Dict[str, Any]:
    """Return normalized metadata for a local file."""
    path = Path(file_path)
    stat = path.stat()
    return {
        "file_name": path.name,
        "file_path": os.path.abspath(path),
        "file_size": stat.st_size,
        "modified_at": datetime.fromtimestamp(
            stat.st_mtime,
            tz=timezone.utc,
        ).isoformat(),
    }
