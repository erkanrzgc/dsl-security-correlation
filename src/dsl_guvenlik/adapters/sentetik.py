import json
from datetime import UTC, datetime, timedelta
from pathlib import Path


def ssh_kayitlarini_uret(dosya: Path, baslangic: datetime | None = None) -> None:
    """RFC 5424 biçiminde sentetik SSH ve sistem kayıtları üretir."""
    baslangic = baslangic or datetime.now(UTC).replace(microsecond=0)
    senaryo = [
        (0, "sshd", "Failed password for ayse from 203.0.113.50 port 40101 ssh2"),
        (5, "sshd", "Failed password for mehmet from 203.0.113.50 port 40102 ssh2"),
        (6, "sshd", "Accepted publickey for root from 203.0.113.50 port 40103 ssh2"),
        (10, "sshd", "Failed password for ayse from 203.0.113.50 port 40104 ssh2"),
        (12, "sshd", "Failed password for ayse from 192.0.2.20 port 40105 ssh2"),
        (15, "sshd", "Failed password for root from 203.0.113.50 port 40106 ssh2"),
        (20, "sshd", "Failed password for root from 203.0.113.50 port 40107 ssh2"),
        (21, "cron", "job finished"),
    ]
    satirlar = []
    for no, (saniye, uygulama, mesaj) in enumerate(senaryo, 101):
        zaman = (baslangic + timedelta(seconds=saniye)).isoformat()
        satirlar.append(f"<84>1 {zaman} ssh-lab {uygulama} {no} - - {mesaj}")
    dosya.parent.mkdir(parents=True, exist_ok=True)
    dosya.write_text("\n".join(satirlar) + "\n", encoding="utf-8")


def eve_kayitlarini_uret(dosya: Path, baslangic: datetime | None = None) -> None:
    """Suricata çalıştırmadan EVE şemasının desteklenen alanlarında test verisi üretir."""
    baslangic = baslangic or datetime.now(UTC).replace(microsecond=0)
    veriler = []
    for saniye, port, tur in [(1, 22, "flow"), (3, 80, "flow"), (4, 80, "flow"),
                             (8, 443, "flow"), (9, 22, "alert")]:
        veri = {
            "timestamp": (baslangic + timedelta(seconds=saniye)).isoformat(),
            "event_type": tur, "src_ip": "203.0.113.50", "src_port": 40000 + saniye,
            "dest_ip": "192.0.2.10", "dest_port": port, "proto": "TCP",
        }
        if tur == "alert":
            veri["alert"] = {"signature_id": 9000001, "signature": "Synthetic test alert", "severity": 2}
        veriler.append(json.dumps(veri))
    dosya.parent.mkdir(parents=True, exist_ok=True)
    dosya.write_text("\n".join(veriler) + "\n", encoding="utf-8")
