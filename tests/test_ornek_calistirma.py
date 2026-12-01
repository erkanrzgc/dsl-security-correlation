import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from dsl_guvenlik.dsl.ayristirma import ayristir
from dsl_guvenlik.dsl.dogrulama import dogrula
from dsl_guvenlik.adapters.ssh import ssh_olaylarini_oku
from dsl_guvenlik.motor import degerlendir
from dsl_guvenlik.adapters.sentetik import ssh_kayitlarini_uret


class OrnekCalistirmaTesti(unittest.TestCase):
    def test_uretilen_kayitlar_gercek_motorla_esige_gore_degerlendirilir(self):
        kural_yolu = Path(__file__).resolve().parents[1] / "examples/ssh_basarisiz_girisler.dsl"
        kural_metni = kural_yolu.read_text(encoding="utf-8")
        with TemporaryDirectory() as klasor:
            dosya = Path(klasor) / "sentetik_ssh.log"
            ssh_kayitlarini_uret(dosya, datetime(2026, 1, 1, tzinfo=UTC))
            olaylar = list(ssh_olaylarini_oku(dosya))
            self.assertEqual(len(dosya.read_text(encoding="utf-8").splitlines()), 8)
            self.assertEqual(len(olaylar), 7)
            uyarilar = degerlendir(dogrula(ayristir(kural_metni)), olaylar)
            self.assertEqual(len(uyarilar), 1)
            self.assertEqual(uyarilar[0].src_ip, "203.0.113.50")
            self.assertEqual(len(uyarilar[0].source_refs), 5)
            for ref in uyarilar[0].source_refs:
                satir_no = int(ref.rsplit(":", 1)[1])
                satir = dosya.read_text(encoding="utf-8").splitlines()[satir_no - 1]
                self.assertIn("Failed password", satir)
                self.assertIn("203.0.113.50", satir)
            alti_esigi = dogrula(ayristir(kural_metni.replace(">= 5", ">= 6")))
            self.assertEqual(degerlendir(alti_esigi, olaylar), [])
