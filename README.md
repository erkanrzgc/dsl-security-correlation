# DSL Tabanlı Güvenlik Olayı Tespit ve Korelasyon Sistemi

Suricata ağ güvenliği olayları ile Linux SSH kimlik doğrulama kayıtlarını ortak bir olay modelinde birleştiren bitirme projesi. Amaç, tespit mantığını alana özgü bir dil (DSL) ile tanımlamak ve üretilen alarmları dayanak kayıtlarla açıklamaktır.

## Mevcut durum

Prototip, RFC 5424 biçimli SSH ve Suricata EVE JSON kayıtlarını ortak olay modeline dönüştürür. Alan koşulu, olay sayımı, benzersiz değer sayımı, sıralı ilişkilendirme ve çok kaynaklı ilişkilendirme olmak üzere beş kural türünü destekler. Her kuralda kaynak IP istisnası tanımlanabilir. Uyarılar, kaynak IP ve dayanak kayıtların dosya/satır numaralarıyla JSON olarak verilir. Gruplama şu anda `src_ip` ile sınırlıdır. AI, arayüz ve SQLite henüz uygulanmamıştır.

## Çalıştırma

`main.py`, projenin `.venv` ortamında sentetik SSH ve EVE kayıtları üretir; `examples/` içindeki tüm `.dsl` dosyalarını bu verilere uygular. VS Code'da **Run Python File** ile çalıştırılabilir. Kayıtlar ve analiz sonucu `outputs/analysis/` klasörüne yazılır; her çalıştırmada bu üç dosya yenilenir. Veriler tanımlı bir senaryodan üretilir; gerçek SSH bağlantısı veya Suricata çalıştırılması söz konusu değildir.

Çalıştırma modülündeki adımlar ayrı fonksiyonlardır: `ornek_kayitlari_oku` veriyi hazırlar ve okur, `kurallari_calistir` kuralları doğrulayıp motoru çağırır, `sonuclari_goster` kısa çıktıyı yazar. Kural metinleri terminale tekrar basılmaz; `examples/` içindeki dosyalardan incelenir. Motor basit sözlük ve listelerle her IP'nin penceresini tutar; bu prototip büyük hacimli akış performansı için ölçülmemiştir.

Yedi örnek kural vardır: başarısız giriş sayımı, yetkili kullanıcı girişi, farklı kullanıcı adları, farklı hedef portları, başarısızlık sonrası başarılı giriş, SSH ve ağ alarmı ilişkisi, izinli kaynak istisnası. Örnek senaryoda ilk altı kural birer alarm üretir; izin listeli kural alarm üretmez. Bu sonuçlar sentetik işlev testidir, gerçek veri üzerindeki doğruluk ölçümü değildir.

GitHub'dan projeyi klonlayın veya **Code → Download ZIP** ile indirip arşivi açın. Terminali `pyproject.toml` dosyasının bulunduğu klasörde açın. `uv` kuruluysa aşağıdaki komutlarla ortamı hazırlayıp örnek analizi çalıştırabilirsiniz. Örnek analiz için API anahtarı gerekmez.

```powershell
uv sync --locked --python 3.12
uv run --locked python -m dsl_guvenlik.ornek_calistirma
```

Tek bir kuralı çalıştırmak veya testleri çalıştırmak için:

```powershell
uv run --locked dsl-guvenlik --kural examples/ssh_basarisiz_girisler.dsl --kayit examples/ssh_ornek.log
uv run --locked python -m unittest discover -s tests -v
```

Birden fazla kaynak kullanan kural için önce `main.py` çalıştırılıp üretilen kayıtlar CLI'ye verilebilir:

```powershell
uv run --locked dsl-guvenlik --kural examples/ag_ssh_iliskisi.dsl --kayit outputs/analysis/sentetik_ssh.log --eve outputs/analysis/suricata_eve.jsonl
```

Birden fazla SSH veya EVE dosyası için ilgili seçenek tekrarlanabilir.

Örnekte aynı IP'den 60 saniye içinde gerçekleşen beş başarısız giriş tek uyarı üretir. EvidenceForge çıktısı için `--kayit` değerini üretilen SSH sunucusu `syslog.log` dosyasının yoluyla değiştirin.

## Kaynak yapısı

| Konum | Sorumluluk |
|---|---|
| `src/dsl_guvenlik/olay.py` | Ortak olay modeli |
| `src/dsl_guvenlik/adapters/ssh.py` | Ham SSH satırlarını olaylara dönüştürme |
| `src/dsl_guvenlik/adapters/suricata.py` | EVE JSONL `flow` ve `alert` olaylarını dönüştürme |
| `src/dsl_guvenlik/adapters/sentetik.py` | Yerel sentetik SSH ve EVE kayıt üretimi |
| `src/dsl_guvenlik/dsl/` | Gramer, ayrıştırma ve anlamsal doğrulama |
| `src/dsl_guvenlik/motor.py` | IP başına zaman penceresi ve uyarı |
| `src/dsl_guvenlik/komut.py` | Komut satırı ve JSON çıktı |
| `main.py`, `src/dsl_guvenlik/ornek_calistirma.py` | Örnek kuralları topluca çalıştırma |
| `examples/`, `tests/` | Örnek girdi ve davranış testleri |

## Planlanan teslim kapsamı

- **Veri kaynakları:** Suricata EVE `alert`/`flow` ve Linux SSH başarısız/başarılı giriş kayıtları.
- **Analiz:** L3 IP, L4 protokol/port bilgileri ve kaynak kayıtların sunduğu seçili L7 olayları.
- **Dil ve motor:** Python/Lark, EBNF grameri, AST, anlamsal doğrulama, IR ve zaman pencereli korelasyon.
- **Beş kural türü:** alan koşulu, olay sayımı, benzersiz değer sayımı, aynı pencerede çok kaynaklı ilişkilendirme ve iki aşamalı sıralı ilişkilendirme. Türlere uygulanabilen izin listesi/istisna filtreleri.
- **Arayüz:** kural oluşturma ve test, hazır ve kullanıcı tanımlı şablonlar, alarm/kanıt inceleme ve `/help`.
- **AI desteği:** doğal dilden kural taslağı, kanıta bağlı log/alarm açıklaması ve test edilebilir yanlış pozitif filtre önerileri. Öneriler doğrulama, test ve kullanıcı onayından sonra etkinleşir.
- **Saklama ve erişim:** SQLite ve yardımcı CLI.

Temel teslim tespit ve korelasyondur. Otomatik trafik engelleme olası genişletmedir. Şifreli SSH/HTTPS içeriği çözülmez; uygulama bilgisi mevcut kaynak kayıtlarından alınır.

AI için ilk geliştirme adımı, motorun ürettiği alarmı ilgili kayıtlarla açıklatmaktır. Kural taslağı üretimi ve yanlış pozitif filtre önerileri sonraki adımlardır. AI tespit motorunun yerine geçmez; yeni kural türlerinin gramer ve motor uygulamasını biz geliştiririz. Görev ayrımı [mimari belgesinde](docs/mimari.md) açıklanmıştır.

## Belgeler ve örnekler

Görseller ve VS Code üzerinden örnek çalıştırma adımları için [kullanım akışına](docs/kullanim.md) bakın.

| İçerik | Dosya |
|---|---|
| Bileşenler ve veri akışı | [Mimari](docs/mimari.md) |
| Dil tasarımı ve kural türleri | [DSL tasarımı](docs/dsl-tasarimi.md) |
| Örnek SSH sayım kuralı | [ssh_basarisiz_girisler.dsl](examples/ssh_basarisiz_girisler.dsl) |
| Yedi iş paketi | [Geliştirme planı](docs/gelistirme-plani.md) |
| İlk model adayı ve değerlendirme metrikleri | [Gemma model seçimi](docs/gemma-model-secimi.md) |
| Sentetik veri deneyi ve yeniden çalıştırma | [EvidenceForge ön deneyi](datasets/evidenceforge/BENIOKU.md) |

## Teknik başvurular

- [Lark gramer başvurusu](https://lark-parser.readthedocs.io/en/stable/grammar.html)
- [Suricata EVE JSON biçimi](https://docs.suricata.io/en/latest/output/eve/eve-json-format.html)
- [Cisco Talos EvidenceForge](https://github.com/Cisco-Talos/EvidenceForge)

EvidenceForge bağımsız bir üçüncü taraf araçtır. Bu depodaki ön deney onun çıktı uygunluğunu inceler; geliştirilecek sistemin tespit doğruluğunu ölçmez.
