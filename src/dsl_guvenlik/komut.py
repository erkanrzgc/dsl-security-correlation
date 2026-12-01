import argparse
import json
from dataclasses import asdict
from pathlib import Path

from dsl_guvenlik.dsl.ayristirma import ayristir
from dsl_guvenlik.dsl.dogrulama import dogrula
from dsl_guvenlik.adapters.ssh import ssh_olaylarini_oku
from dsl_guvenlik.adapters.suricata import eve_olaylarini_oku
from dsl_guvenlik.motor import degerlendir


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(description="DSL kuralını SSH ve Suricata EVE kayıtlarında çalıştır.")
    cli.add_argument("--kural", type=Path, required=True, help="DSL kural dosyası")
    cli.add_argument("--kayit", type=Path, action="append", default=[], help="RFC 5424 biçimli SSH kayıt dosyası")
    cli.add_argument("--eve", type=Path, action="append", default=[], help="Suricata EVE JSONL dosyası")
    args = cli.parse_args(argv)
    if not args.kayit and not args.eve:
        cli.error("En az bir --kayit veya --eve dosyası gerekli.")

    try:
        metin = args.kural.read_text(encoding="utf-8-sig")
        taslak = ayristir(metin)
        kural = dogrula(taslak)
        olaylar = []
        for dosya in args.kayit:
            olaylar.extend(ssh_olaylarini_oku(dosya))
        for dosya in args.eve:
            olaylar.extend(eve_olaylarini_oku(dosya))
        uyarilar = degerlendir(kural, olaylar)
    except (OSError, ValueError) as hata:
        cli.error(str(hata))

    sonuc = []
    for uyari in uyarilar:
        kayit = asdict(uyari)
        kayit["timestamp"] = uyari.timestamp.isoformat()
        sonuc.append(kayit)
    print(json.dumps({"olay_sayisi": len(olaylar), "uyarilar": sonuc}, indent=2))
    return 0
