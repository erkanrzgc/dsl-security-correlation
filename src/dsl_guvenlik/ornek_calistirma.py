"""Sentetik kayıtların okunması ve örnek kuralların çalıştırılması."""

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from dsl_guvenlik.dsl.ayristirma import ayristir
from dsl_guvenlik.dsl.dogrulama import dogrula
from dsl_guvenlik.adapters.sentetik import eve_kayitlarini_uret, ssh_kayitlarini_uret
from dsl_guvenlik.adapters.ssh import ssh_olaylarini_oku
from dsl_guvenlik.adapters.suricata import eve_olaylarini_oku
from dsl_guvenlik.motor import degerlendir


_TURLER = {
    "alan": "Alan koşulu",
    "sayim": "Olay sayımı",
    "benzersiz": "Benzersiz değer sayımı",
    "sirali": "Sıralı ilişkilendirme",
    "birlikte": "Çok kaynaklı ilişkilendirme",
}


def ornek_kayitlari_oku(ciktilar):
    baslangic = datetime.now(UTC).replace(microsecond=0)
    ssh_dosyasi = ciktilar / "sentetik_ssh.log"
    eve_dosyasi = ciktilar / "suricata_eve.jsonl"
    ssh_kayitlarini_uret(ssh_dosyasi, baslangic)
    eve_kayitlarini_uret(eve_dosyasi, baslangic)

    olaylar = list(ssh_olaylarini_oku(ssh_dosyasi))
    olaylar.extend(eve_olaylarini_oku(eve_dosyasi))
    return olaylar


def kurallari_calistir(kural_klasoru, olaylar):
    dosyalar = sorted(kural_klasoru.glob("*.dsl"))
    if not dosyalar:
        raise ValueError("Kural klasöründe DSL dosyası bulunamadı.")

    sonuclar = []
    for dosya in dosyalar:
        metin = dosya.read_text(encoding="utf-8-sig")
        try:
            taslak = ayristir(metin)
            kural = dogrula(taslak)
        except ValueError as hata:
            raise ValueError(f"{dosya.name}: {hata}") from hata
        uyarilar = degerlendir(kural, olaylar)

        kayitlar = []
        for uyari in uyarilar:
            kayit = asdict(uyari)
            kayit["timestamp"] = uyari.timestamp.isoformat()
            kayitlar.append(kayit)
        sonuclar.append({
            "dosya": dosya.name,
            "kural": kural.name,
            "tur": kural.tespit.tur,
            "alarm_sayisi": len(uyarilar),
            "uyarilar": kayitlar,
        })
    return sonuclar


def sonuclari_goster(sonuclar):
    for sonuc in sonuclar:
        tur = _TURLER[sonuc["tur"]]
        print(f"\n{sonuc['dosya']} | {tur} | Alarm: {sonuc['alarm_sayisi']}")
        for uyari in sonuc["uyarilar"]:
            print(f"  IP: {uyari['src_ip']} | {uyari['message']}")
            print(f"  Dayanak kayıtlar: {', '.join(uyari['source_refs'])}")


def main():
    proje = Path(__file__).resolve().parents[2]
    ciktilar = proje / "outputs/analysis"
    sonuc_dosyasi = ciktilar / "sonuc.json"
    print("GÜVENLİK OLAY ANALİZİ — SENTETİK VERİ", flush=True)
    try:
        olaylar = ornek_kayitlari_oku(ciktilar)
        sonuclar = kurallari_calistir(proje / "examples", olaylar)
        sonuc = {"veri_turu": "sentetik", "olay_sayisi": len(olaylar), "kural_sonuclari": sonuclar}
        metin = json.dumps(sonuc, ensure_ascii=False, indent=2)
        sonuc_dosyasi.write_text(metin, encoding="utf-8")
        print(f"İşlenen olay: {len(olaylar)} | Kural dosyası: {len(sonuclar)}")
        sonuclari_goster(sonuclar)
        print(f"\nKayıt ve sonuç klasörü: {ciktilar}")
    except (OSError, ValueError) as hata:
        print(f"Kayıt analizi tamamlanamadı: {hata}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
