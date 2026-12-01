from datetime import timedelta
from ipaddress import ip_address

from dsl_guvenlik.dsl.kural import Kural, KuralTaslagi


_KAYNAKLAR = {
    "linux_auth": {"auth_failure", "auth_success"},
    "suricata_eve": {"flow", "alert"},
}
_ALANLAR = {
    "linux_auth": {"src_ip": str, "username": str},
    "suricata_eve": {"src_ip": str, "dst_ip": str, "dst_port": int, "protocol": str},
}


def dogrula(taslak: KuralTaslagi) -> Kural:
    for kaynak in taslak.sources:
        if kaynak not in _KAYNAKLAR:
            raise ValueError(f"Desteklenmeyen kaynak: {kaynak}")
    if len(set(taslak.sources)) != len(taslak.sources):
        raise ValueError("Aynı kaynak birden fazla tanımlanamaz.")
    for olay in taslak.tespit.olaylar:
        if olay.source not in taslak.sources:
            raise ValueError("Tespitin olay kaynağı source listesinde bulunmalı.")
        if olay.event_type not in _KAYNAKLAR[olay.source]:
            raise ValueError(f"Desteklenmeyen olay türü: {olay.source}.{olay.event_type}")
    if set(taslak.sources) != {o.source for o in taslak.tespit.olaylar}:
        raise ValueError("source listesi yalnızca tespitte kullanılan kaynakları içermeli.")
    if taslak.group_by != "src_ip":
        raise ValueError(f"Desteklenmeyen gruplama alanı: {taslak.group_by}")
    if taslak.tespit.threshold < 1 or taslak.window_seconds < 1:
        raise ValueError("Eşik ve pencere süresi en az 1 olmalı.")
    try:
        window = timedelta(seconds=taslak.window_seconds)
    except OverflowError as hata:
        raise ValueError("Pencere süresi temsil edilemeyecek kadar büyük.") from hata

    tespit = taslak.tespit
    alanlar = _ALANLAR[tespit.olaylar[0].source]
    if tespit.tur == "benzersiz":
        if tespit.field not in alanlar:
            raise ValueError(f"Desteklenmeyen benzersiz sayım alanı: {tespit.field}")
        if tespit.field == taslak.group_by:
            raise ValueError("Benzersiz sayım alanı gruplama alanından farklı olmalı.")
    for kosul in tespit.kosullar:
        if kosul.field not in alanlar:
            raise ValueError(f"Desteklenmeyen koşul alanı: {kosul.field}")
        if type(kosul.value) is not alanlar[kosul.field]:
            raise ValueError(f"Koşul değerinin türü alanla uyuşmuyor: {kosul.field}")
        if alanlar[kosul.field] is str and kosul.operator not in {"==", "!="}:
            raise ValueError("Metin alanlarında yalnızca == ve != kullanılabilir.")
        if kosul.field == "dst_port" and not 0 <= kosul.value <= 65535:
            raise ValueError("Hedef portu 0–65535 aralığında olmalı.")
        if kosul.field in {"src_ip", "dst_ip"}:
            try:
                if str(ip_address(kosul.value)) != kosul.value:
                    raise ValueError("IP adresi standart gösterimde olmalı.")
            except ValueError as hata:
                raise ValueError(f"Geçersiz IP koşulu: {kosul.value}") from hata
    if tespit.tur == "birlikte" and len({o.source for o in tespit.olaylar}) != 2:
        raise ValueError("all ifadesi iki farklı olay kaynağı gerektirir.")
    if tespit.tur == "sirali" and tespit.olaylar[0] == tespit.olaylar[1]:
        raise ValueError("Sıralı ilişkilendirmede olay seçimleri farklı olmalı.")
    try:
        excluded_ips = tuple(str(ip_address(ip)) for ip in taslak.excluded_ips)
    except ValueError as hata:
        raise ValueError("İstisna listesinde geçersiz IP adresi.") from hata
    return Kural(taslak.name, taslak.sources, tespit, window, taslak.group_by,
                 taslak.message, excluded_ips)
