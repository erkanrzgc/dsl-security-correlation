from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Olay:
    timestamp: datetime
    source: str
    event_type: str
    src_ip: str
    source_ref: str
    username: str | None = None
    dst_ip: str | None = None
    dst_port: int | None = None
    protocol: str | None = None
