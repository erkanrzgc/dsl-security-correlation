import json
import io
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from dsl_guvenlik.dsl.ayristirma import ayristir
from dsl_guvenlik.dsl.dogrulama import dogrula
from dsl_guvenlik.adapters.suricata import eve_olaylarini_oku
from dsl_guvenlik.adapters.sentetik import eve_kayitlarini_uret, ssh_kayitlarini_uret
from dsl_guvenlik.komut import main as komut
from dsl_guvenlik.motor import degerlendir
from dsl_guvenlik.olay import Olay


def kural(tespit, kaynak="linux_auth", istisna="", pencere=60):
    return dogrula(ayristir(
        f'rule deneme {{ source {kaynak}; detect {tespit}; '
        f'in {pencere}s; by src_ip; {istisna} then alert "Test"; }}'
    ))


def olay(saniye, tur="auth_failure", ip="203.0.113.50", kullanici="ayse"):
    return Olay(datetime(2026, 1, 1, tzinfo=UTC) + timedelta(seconds=saniye),
                "linux_auth", tur, ip, f"ssh.log:{saniye + 1}", username=kullanici)


def ag_olayi(saniye, port=22, tur="flow", ip="203.0.113.50"):
    return replace(olay(saniye, ip=ip), source="suricata_eve", event_type=tur,
                   source_ref=f"eve.jsonl:{saniye + 1}", username=None,
                   dst_ip="192.0.2.10", dst_port=port, protocol="TCP")


class KuralTurleriTesti(TestCase):
    def test_alan_kosulu_yalnizca_eslesen_olayi_secer(self):
        ir = kural('linux_auth.auth_success where username == "root"')
        veriler = [olay(0, "auth_success", kullanici="ayse"),
                   olay(1, kullanici="root"), olay(2, "auth_success", kullanici="root")]
        sonuc = degerlendir(ir, veriler)
        self.assertEqual([u.source_refs for u in sonuc], [("ssh.log:3",)])

    def test_ag_alanlarinda_sayisal_ve_mantiksal_kosul(self):
        ir = kural('suricata_eve.flow where dst_port >= 443 and protocol == "TCP"', "suricata_eve")
        sonuc = degerlendir(ir, [ag_olayi(0, 22), ag_olayi(1, 443),
                                replace(ag_olayi(2, 443), protocol="UDP")])
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0].source_refs, ("eve.jsonl:2",))

    def test_eksik_alan_esit_degil_kosulunu_saglamaz(self):
        ir = kural('suricata_eve.alert where dst_port != 22', "suricata_eve")
        self.assertEqual(degerlendir(ir, [replace(ag_olayi(0, tur="alert"), dst_port=None)]), [])

    def test_benzersiz_kullanici_sayimi_tekrarlari_saymaz(self):
        ir = kural("unique(linux_auth.auth_failure, username) >= 3")
        veriler = [olay(0), olay(1), olay(2, kullanici="mehmet"),
                   olay(3, ip="192.0.2.1", kullanici="root"), olay(4, kullanici="root")]
        self.assertEqual(degerlendir(ir, veriler[:-1]), [])
        sonuc = degerlendir(ir, reversed(veriler))
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(len(sonuc[0].source_refs), 3)

    def test_benzersiz_port_sayimi_tekrar_ve_pencere_sinirini_uygular(self):
        ir = kural("unique(suricata_eve.flow, dst_port) >= 3", "suricata_eve")
        self.assertEqual(degerlendir(ir, [ag_olayi(0, 22), ag_olayi(1, 80), ag_olayi(2, 80)]), [])
        self.assertEqual(len(degerlendir(ir, [ag_olayi(0, 22), ag_olayi(1, 80), ag_olayi(2, 443)])), 1)
        self.assertEqual(degerlendir(ir, [ag_olayi(0, 22), ag_olayi(1, 80), ag_olayi(60, 443)]), [])

    def test_sirali_iliskide_basarisizliklar_basaridan_once_olmali(self):
        ir = kural("sequence(linux_auth.auth_failure, linux_auth.auth_success) >= 2")
        veriler = [olay(0), olay(1), olay(2, "auth_success"), olay(3, "auth_success")]
        sonuc = degerlendir(ir, reversed(veriler))
        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0].source_refs, ("ssh.log:1", "ssh.log:2", "ssh.log:3"))
        self.assertEqual(degerlendir(ir, [olay(0, "auth_success"), olay(1), olay(2)]), [])

    def test_sirali_iliskide_ip_zaman_ve_esit_zaman_kontrolu(self):
        ir = kural("sequence(linux_auth.auth_failure, linux_auth.auth_success) >= 2")
        for veriler in [
            [olay(0), olay(1), olay(2, "auth_success", ip="192.0.2.1")],
            [olay(0), olay(1), olay(60, "auth_success")],
            [olay(0), olay(1), olay(1, "auth_success")],
        ]:
            with self.subTest(veriler=veriler):
                self.assertEqual(degerlendir(ir, veriler), [])

    def test_cok_kaynakli_iliskide_iki_sira_da_gecerli(self):
        ir = kural("all(linux_auth.auth_failure, suricata_eve.alert)", "linux_auth, suricata_eve")
        for veriler in [[olay(0), ag_olayi(1, tur="alert")], [ag_olayi(0, tur="alert"), olay(1)]]:
            with self.subTest(veriler=veriler):
                sonuc = degerlendir(ir, veriler)
                self.assertEqual(len(sonuc), 1)
                self.assertEqual(len(sonuc[0].source_refs), 2)

    def test_sirali_iliskide_esit_zamanli_yeni_basarisizlik_sonraki_basarida_kullanilir(self):
        ir = kural("sequence(linux_auth.auth_failure, linux_auth.auth_success) >= 1")
        once = olay(0)
        yeni = olay(1)
        basari = olay(1, "auth_success")
        sonra = olay(2, "auth_success")
        for veriler in [[once, yeni, basari, sonra], [once, basari, yeni, sonra]]:
            with self.subTest(veriler=veriler):
                self.assertEqual(len(degerlendir(ir, veriler)), 2)

    def test_cok_kaynakli_iliskide_eksik_kaynak_ip_ve_pencere_kontrolu(self):
        ir = kural("all(linux_auth.auth_failure, suricata_eve.alert)", "linux_auth, suricata_eve")
        for veriler in [[olay(0)], [olay(0), ag_olayi(1, tur="flow")],
                        [olay(0), ag_olayi(1, tur="alert", ip="192.0.2.1")],
                        [olay(0), ag_olayi(60, tur="alert")]]:
            with self.subTest(veriler=veriler):
                self.assertEqual(degerlendir(ir, veriler), [])

    def test_ip_istisnasi_butun_turlerde_uygulanir(self):
        istisna = 'except src_ip in ["203.0.113.50"];'
        kurallar = [
            kural("count(linux_auth.auth_failure) >= 1", istisna=istisna),
            kural('linux_auth.auth_failure where username == "ayse"', istisna=istisna),
            kural("unique(linux_auth.auth_failure, username) >= 1", istisna=istisna),
            kural("sequence(linux_auth.auth_failure, linux_auth.auth_success) >= 1", istisna=istisna),
            kural("all(linux_auth.auth_failure, suricata_eve.alert)", "linux_auth, suricata_eve", istisna),
        ]
        for ir in kurallar:
            self.assertEqual(degerlendir(ir, [olay(0), olay(1, "auth_success"), ag_olayi(2, tur="alert")]), [])

    def test_gecersiz_alan_tur_kaynak_ve_istisnalar_reddedilir(self):
        gecersizler = [
            ('linux_auth.auth_failure where dst_port == 22', "linux_auth", ""),
            ('suricata_eve.flow where dst_port == "22"', "suricata_eve", ""),
            ('linux_auth.auth_success where username > "root"', "linux_auth", ""),
            ('unique(linux_auth.auth_failure, src_ip) >= 3', "linux_auth", ""),
            ('unique(linux_auth.auth_failure, dst_port) >= 3', "linux_auth", ""),
            ('unique(linux_auth.auth_failure, username) >= 0', "linux_auth", ""),
            ('all(linux_auth.auth_failure, linux_auth.auth_success)', "linux_auth", ""),
            ('all(linux_auth.auth_failure, suricata_eve.alert)', "linux_auth", ""),
            ('count(linux_auth.auth_failure) >= 1', "linux_auth", 'except src_ip in ["bad-ip"];'),
        ]
        for tespit, kaynak, istisna in gecersizler:
            with self.subTest(tespit=tespit), self.assertRaises(ValueError):
                kural(tespit, kaynak, istisna)


class SuricataOkuyucuTesti(TestCase):
    def test_eve_json_alanlari_ve_kayit_referansi(self):
        with TemporaryDirectory() as klasor:
            p = Path(klasor) / "eve.jsonl"
            veri = {"timestamp": "2026-01-01T03:00:00+03:00", "event_type": "flow",
                    "src_ip": "203.0.113.50", "dest_ip": "192.0.2.10", "dest_port": 443, "proto": "TCP"}
            p.write_text(json.dumps({"event_type": "stats"}) + "\n" + json.dumps(veri) + "\n", encoding="utf-8")
            sonuc = list(eve_olaylarini_oku(p))
            self.assertEqual(len(sonuc), 1)
            self.assertEqual(sonuc[0].timestamp.hour, 0)
            self.assertEqual(sonuc[0].dst_port, 443)
            self.assertEqual(sonuc[0].source_ref, "eve.jsonl:2")

    def test_gecersiz_json_ip_port_ve_saat_dilimi_reddedilir(self):
        temel = {"timestamp": "2026-01-01T00:00:00Z", "event_type": "flow", "src_ip": "203.0.113.50"}
        with TemporaryDirectory() as klasor:
            p = Path(klasor) / "eve.jsonl"
            for metin in ["{", "[]", json.dumps(temel | {"src_ip": "bad"}),
                          json.dumps(temel | {"dest_port": 70000}),
                          json.dumps(temel | {"dest_port": True}),
                          json.dumps(temel | {"src_ip": 1234}),
                          json.dumps(temel | {"timestamp": "2026-01-01T00:00:00"})]:
                with self.subTest(metin=metin), self.assertRaisesRegex(ValueError, "eve.jsonl:1"):
                    p.write_text(metin, encoding="utf-8")
                    list(eve_olaylarini_oku(p))


class KomutTesti(TestCase):
    def test_cli_ssh_ve_eve_dosyalarini_birlikte_degerlendirir(self):
        with TemporaryDirectory() as klasor:
            r = Path(klasor)
            ssh, eve, dsl = r / "ssh.log", r / "eve.jsonl", r / "kural.dsl"
            baslangic = datetime(2026, 1, 1, tzinfo=UTC)
            ssh_kayitlarini_uret(ssh, baslangic)
            eve_kayitlarini_uret(eve, baslangic)
            dsl.write_text('rule ortak { source linux_auth, suricata_eve; '
                           'detect all(linux_auth.auth_failure, suricata_eve.alert); '
                           'in 60s; by src_ip; then alert "Ortak"; }', encoding="utf-8")
            with redirect_stdout(io.StringIO()) as cikti:
                sonuc = komut(["--kural", str(dsl), "--kayit", str(ssh), "--eve", str(eve)])
            self.assertEqual(sonuc, 0)
            veri = json.loads(cikti.getvalue())
            self.assertEqual(veri["olay_sayisi"], 12)
            self.assertEqual(len(veri["uyarilar"]), 1)
            self.assertEqual({r.split(":")[0] for r in veri["uyarilar"][0]["source_refs"]},
                             {"ssh.log", "eve.jsonl"})

    def test_cli_veri_dosyasi_gerektirir(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as hata:
            komut(["--kural", "yok.dsl"])
        self.assertEqual(hata.exception.code, 2)
