from dataclasses import dataclass
from datetime import timedelta


@dataclass(frozen=True, slots=True)
class OlaySecimi:
    source: str
    event_type: str


@dataclass(frozen=True, slots=True)
class AlanKosulu:
    field: str
    operator: str
    value: str | int


@dataclass(frozen=True, slots=True)
class Tespit:
    tur: str
    olaylar: tuple[OlaySecimi, ...]
    threshold: int = 1
    field: str | None = None
    kosullar: tuple[AlanKosulu, ...] = ()


@dataclass(frozen=True, slots=True)
class KuralTaslagi:
    name: str
    sources: tuple[str, ...]
    tespit: Tespit
    window_seconds: int
    group_by: str
    message: str
    excluded_ips: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Kural:
    name: str
    sources: tuple[str, ...]
    tespit: Tespit
    window: timedelta
    group_by: str
    message: str
    excluded_ips: tuple[str, ...]
