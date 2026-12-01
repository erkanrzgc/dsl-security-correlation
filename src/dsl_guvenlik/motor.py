from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from dsl_guvenlik.dsl.kural import Kural, OlaySecimi
from dsl_guvenlik.olay import Olay


@dataclass(frozen=True, slots=True)
class Uyari:
    rule: str
    timestamp: datetime
    src_ip: str
    message: str
    source_refs: tuple[str, ...]


def _karsilastir(sol, islem, sag):
    if islem == "==":
        return sol == sag
    if islem == "!=":
        return sol != sag
    if islem == ">=":
        return sol >= sag
    if islem == "<=":
        return sol <= sag
    if islem == ">":
        return sol > sag
    if islem == "<":
        return sol < sag
    raise ValueError(f"Desteklenmeyen karşılaştırma: {islem}")


def _eslesir(olay: Olay, secim: OlaySecimi) -> bool:
    return olay.source == secim.source and olay.event_type == secim.event_type


def _alan_kosullari(kural: Kural, olay: Olay) -> bool:
    for kosul in kural.tespit.kosullar:
        deger = getattr(olay, kosul.field)
        if deger is None:
            return False
        if not _karsilastir(deger, kosul.operator, kosul.value):
            return False
    return True


def _benzersizler(pencere: list[Olay], alan: str) -> dict[str | int, Olay]:
    sonuc = {}
    for olay in pencere:
        deger = getattr(olay, alan)
        if deger is not None and deger not in sonuc:
            sonuc[deger] = olay
    return sonuc


def degerlendir(kural: Kural, olaylar: Iterable[Olay]) -> list[Uyari]:
    """Olay zamanına göre (t-W, t] penceresinde kuralı değerlendirir."""
    pencereler = {}
    uyarilar: list[Uyari] = []
    tespit = kural.tespit
    secimler = tespit.olaylar
    veriler = []
    for olay in olaylar:
        if olay.src_ip in kural.excluded_ips:
            continue
        for secim in secimler:
            if _eslesir(olay, secim):
                veriler.append(olay)
                break
    for olay in sorted(veriler, key=lambda o: o.timestamp):
        if olay.src_ip not in pencereler:
            pencereler[olay.src_ip] = []
        pencere = pencereler[olay.src_ip]
        while pencere and olay.timestamp - pencere[0].timestamp >= kural.window:
            pencere.pop(0)
        kanitlar = ()
        if tespit.tur == "alan":
            if _alan_kosullari(kural, olay):
                kanitlar = (olay,)
        elif tespit.tur == "sayim":
            once = len(pencere)
            pencere.append(olay)
            if once < tespit.threshold <= len(pencere):
                kanitlar = tuple(pencere)
        elif tespit.tur == "benzersiz":
            once = len(_benzersizler(pencere, tespit.field))
            pencere.append(olay)
            benzersizler = _benzersizler(pencere, tespit.field)
            if once < tespit.threshold <= len(benzersizler):
                kanitlar = tuple(benzersizler.values())
        elif tespit.tur == "sirali":
            if _eslesir(olay, secimler[0]):
                pencere.append(olay)
            else:
                oncekiler = []
                kalanlar = []
                for kayit in pencere:
                    if kayit.timestamp < olay.timestamp:
                        oncekiler.append(kayit)
                    else:
                        kalanlar.append(kayit)
                if len(oncekiler) >= tespit.threshold:
                    kanit_listesi = oncekiler[-tespit.threshold:]
                    kanit_listesi.append(olay)
                    kanitlar = tuple(kanit_listesi)
                    pencereler[olay.src_ip] = kalanlar
        elif tespit.tur == "birlikte":
            pencere.append(olay)
            ilk = None
            ikinci = None
            for kayit in pencere:
                if _eslesir(kayit, secimler[0]):
                    ilk = kayit
                if _eslesir(kayit, secimler[1]):
                    ikinci = kayit
            if ilk is not None and ikinci is not None:
                kanitlar = tuple(sorted((ilk, ikinci), key=lambda o: o.timestamp))
                pencere.clear()
        else:
            raise ValueError(f"Desteklenmeyen tespit türü: {tespit.tur}")
        if kanitlar:
            referanslar = []
            for kayit in kanitlar:
                referanslar.append(kayit.source_ref)
            uyari = Uyari(kural.name, olay.timestamp, olay.src_ip, kural.message,
                          tuple(referanslar))
            uyarilar.append(uyari)
    return uyarilar
