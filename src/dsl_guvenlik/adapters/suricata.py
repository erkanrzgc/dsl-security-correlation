import json
from collections.abc import Iterator
from datetime import UTC, datetime
from ipaddress import ip_address
from pathlib import Path

from dsl_guvenlik.olay import Olay


def eve_olaylarini_oku(dosya: Path) -> Iterator[Olay]:
    """Satır bazlı Suricata EVE JSON içindeki flow ve alert olaylarını okur."""
    with dosya.open(encoding="utf-8-sig") as satirlar:
        for no, satir in enumerate(satirlar, 1):
            if not satir.strip():
                continue
            referans = f"{dosya.name}:{no}"
            try:
                veri = json.loads(satir)
                if not isinstance(veri, dict):
                    raise ValueError("JSON nesnesi bekleniyor")
                if veri.get("event_type") not in {"flow", "alert"}:
                    continue
                zaman = datetime.fromisoformat(veri["timestamp"])
                if zaman.utcoffset() is None:
                    raise ValueError("zaman damgasında saat dilimi eksik")
                if not isinstance(veri["src_ip"], str):
                    raise ValueError("kaynak IP metin olmalı")
                if "dest_ip" in veri and not isinstance(veri["dest_ip"], str):
                    raise ValueError("hedef IP metin olmalı")
                kaynak = str(ip_address(veri["src_ip"]))
                hedef = str(ip_address(veri["dest_ip"])) if "dest_ip" in veri else None
                port = veri.get("dest_port")
                if port is not None and (type(port) is not int or not 0 <= port <= 65535):
                    raise ValueError("hedef portu 0–65535 arasında tamsayı olmalı")
                protokol = veri.get("proto")
                if protokol is not None and not isinstance(protokol, str):
                    raise ValueError("protokol metin olmalı")
            except (ValueError, KeyError, TypeError) as hata:
                raise ValueError(f"{referans} geçersiz EVE kaydı: {hata}") from hata
            yield Olay(zaman.astimezone(UTC), "suricata_eve", veri["event_type"], kaynak,
                       referans, dst_ip=hedef, dst_port=port, protocol=protokol)
