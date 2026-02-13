import json
import os
from typing import Dict, Any

def write_status(job_dir: str, data: Dict[str, Any]) -> None:
    path = os.path.join(job_dir, "status.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def read_status(job_dir: str) -> Dict[str, Any]:
    path = os.path.join(job_dir, "status.json")
    if not os.path.exists(path):
        return {"status": "unknown"}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
