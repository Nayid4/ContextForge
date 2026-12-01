from __future__ import annotations
from dataclasses import dataclass
from application.common import IQuery

@dataclass(frozen=True)
class McpQueryContextQuery(IQuery[str]):
    tool_name: str
    query: str
    project_slug: str = "default"
    top_k: int = 5
