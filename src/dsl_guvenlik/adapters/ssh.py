import re
from collections.abc import Iterator
from datetime import UTC, datetime
from ipaddress import ip_address
from pathlib import Path

from dsl_guvenlik.olay import Olay


_BASLIK = re.compile(
    r"^<\d{1,3}>1 (?P<timestamp>\S+) \S+ sshd \S+ \S+ - (?P<message>.*)$"
)
_GIRIS = re.compile(
    r"^(?P<result>Failed password|Accepted (?:password|publickey))"
    r" for (?:invalid user )?(?P<username>\S+) from (?P<src_ip>\S+) port \d+\b"
)


def ssh_olaylarini_oku(dosya: Path) -> Iterator[Olay]:
    """EvidenceForge örneğindeki RFC 5424 biçimli sshd satırlarını okur."""
    with dosya.open(encoding="utf-8-sig") as satirlar:
        for no, satir in enumerate(satirlar, 1):
            baslik = _BASLIK.match(satir)
            if baslik is None:
                continue
            giris = _GIRIS.match(baslik["message"])
            if giris is None:
                continue
            referans = f"{dosya.name}:{no}"
            try:
                timestamp = datetime.fromisoformat(baslik["timestamp"])
                if timestamp.utcoffset() is None:
                    raise ValueError("zaman damgasında saat dilimi eksik")
                src_ip = str(ip_address(giris["src_ip"]))
            except ValueError as hata:
                raise ValueError(f"{referans} geçersiz SSH kaydı: {hata}") from hata
            event_type = "auth_failure" if giris["result"] == "Failed password" else "auth_success"
            yield Olay(timestamp.astimezone(UTC), "linux_auth", event_type, src_ip, referans,
                       username=giris["username"])
