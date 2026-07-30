from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class PlanItem:
    product: str
    source: Path
    target: Path
    old_name: str
    new_name: str
    date_text: str
    sequence: int
    status: str = "待处理"
    error: str = ""

    def to_dict(self) -> dict:
        data = asdict(self)
        data["source"] = str(self.source)
        data["target"] = str(self.target)
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "PlanItem":
        values = dict(data)
        values["source"] = Path(values["source"])
        values["target"] = Path(values["target"])
        return cls(**values)
