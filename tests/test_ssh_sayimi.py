from datetime import timedelta
from pathlib import Path
from unittest import TestCase

from dsl_guvenlik.dsl.ayristirma import ayristir
from dsl_guvenlik.dsl.dogrulama import dogrula
from dsl_guvenlik.adapters.ssh import ssh_olaylarini_oku
from dsl_guvenlik.motor import degerlendir


ORNEKLER = Path(__file__).resolve().parents[1] / "examples"


class SshSayimTesti(TestCase):
    def setUp(self):
        self.metin = (ORNEKLER / "ssh_basarisiz_girisler.dsl").read_text(encoding="utf-8")
        self.kural = dogrula(ayristir(self.metin))
        self.olaylar = list(ssh_olaylarini_oku(ORNEKLER / "ssh_ornek.log"))

    def test_besinci_hatada_tek_uyari_ve_bes_kayit_referansi(self):
        uyarilar = degerlendir(self.kural, reversed(self.olaylar))
        self.assertEqual(len(uyarilar), 1)
        uyari = uyarilar[0]
        self.assertEqual(uyari.src_ip, "203.0.113.50")
        self.assertEqual(uyari.timestamp.second, 20)
        self.assertEqual(len(uyari.source_refs), 5)
        self.assertEqual(uyari.source_refs[-1], "ssh_ornek.log:7")

    def test_basarili_giris_ve_diger_ip_esigi_tamamlamaz(self):
        olaylar = [olay for olay in self.olaylar if olay.source_ref != "ssh_ornek.log:7"]
        self.assertEqual(degerlendir(self.kural, olaylar), [])

    def test_pencerenin_sol_siniri_haric(self):
        kural = dogrula(ayristir(self.metin.replace("60s", "20s")))
        self.assertEqual(kural.window, timedelta(seconds=20))
        self.assertEqual(degerlendir(kural, self.olaylar), [])

    def test_ssh_disindaki_satir_atlanir_ve_basarili_giris_ayri_tiptedir(self):
        self.assertEqual(len(self.olaylar), 7)
        self.assertEqual(self.olaylar[2].event_type, "auth_success")

    def test_sozdizimi_hatasi_satir_konumu_verir(self):
        with self.assertRaisesRegex(ValueError, r"satır \d+"):
            ayristir(self.metin.replace("in 60s;", "in 60s"))

    def test_desteklenmeyen_alan_ve_gecersiz_degerler_reddedilir(self):
        for eski, yeni in [
            ("by src_ip", "by user"),
            ("linux_auth.auth_failure", "other.auth_failure"),
            ("auth_failure", "unknown"),
            (">= 5", ">= 0"),
            ("60s", "0s"),
        ]:
            with self.subTest(yeni=yeni), self.assertRaises(ValueError):
                dogrula(ayristir(self.metin.replace(eski, yeni)))
