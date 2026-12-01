# DSL kuralları

Prototip dosyadan okunan SSH ve Suricata EVE olaylarında beş tespit türünü çalıştırır. Kurallar Lark ile ayrıştırılır; kaynak, alan ve değer türleri doğrulandıktan sonra motor tarafından değerlendirilir.

## Çalışan örnekler

| Tür | Koşul | Dosya |
|---|---|---|
| Olay sayımı | Aynı IP'den 60 saniyede en az 5 başarısız SSH girişi | [ssh_basarisiz_girisler.dsl](../examples/ssh_basarisiz_girisler.dsl) |
| Alan koşulu | root kullanıcısı için başarılı SSH girişi | [ssh_yetkili_giris.dsl](../examples/ssh_yetkili_giris.dsl) |
| Benzersiz değer sayımı | Aynı IP'den en az 3 farklı kullanıcıya başarısız giriş | [ssh_coklu_kullanici.dsl](../examples/ssh_coklu_kullanici.dsl) |
| Benzersiz değer sayımı | Aynı IP'den en az 3 farklı hedef portuna akış | [ag_port_taramasi.dsl](../examples/ag_port_taramasi.dsl) |
| Sıralı ilişkilendirme | En az 2 başarısız girişten sonra başarılı giriş | [ssh_basarisiz_sonrasi_basarili.dsl](../examples/ssh_basarisiz_sonrasi_basarili.dsl) |
| Çok kaynaklı ilişkilendirme | Aynı IP için SSH başarısızlığı ve EVE alarmı | [ag_ssh_iliskisi.dsl](../examples/ag_ssh_iliskisi.dsl) |
| Kaynak IP istisnası | İzin listesindeki IP'yi yalnızca ilgili kuraldan çıkarma | [ssh_izinli_kaynak.dsl](../examples/ssh_izinli_kaynak.dsl) |

## İfade biçimleri

```text
detect count(linux_auth.auth_failure) >= 5;
detect linux_auth.auth_success where username == "root";
detect unique(linux_auth.auth_failure, username) >= 3;
detect unique(suricata_eve.flow, dst_port) >= 3;
detect sequence(linux_auth.auth_failure, linux_auth.auth_success) >= 2;
detect all(linux_auth.auth_failure, suricata_eve.alert);
```

Her kural tek bir `detect` ifadesi içerir. Olay seçiminde kaynak ve olay türü birlikte yazılır. `all` için iki farklı kaynak `source linux_auth, suricata_eve;` biçiminde tanımlanır. Kaynak listesi kullanılan olay kaynaklarıyla eşleşmelidir.

`where` ifadesi bir veya daha fazla alan koşulunu `and` ile birleştirebilir. Metin alanları `==` ve `!=`; tamsayı alanları ayrıca `>`, `>=`, `<`, `<=` destekler. Örneğin:

```text
detect suricata_eve.flow where dst_port >= 443 and protocol == "TCP";
```

SSH alanları `src_ip` ve `username`; EVE alanları `src_ip`, `dst_ip`, `dst_port` ve `protocol` ile sınırlıdır. EVE `dest_ip`/`dest_port` alanları ortak olay modelinde `dst_ip`/`dst_port` olarak tutulur. Eksik alan koşulu sağlamaz ve benzersiz sayıma katılmaz. Metin karşılaştırmaları büyük/küçük harfe duyarlıdır. IP koşulları standart adres gösterimiyle yazılır. Port değerleri 0–65535 aralığındadır.

## Zaman ve alarm davranışı

- `in 60s;`, olay zamanına göre `(t-60s, t]` penceresini tanımlar. Tam 60 saniye önceki olay hariçtir. Dosya sırası yerine zaman damgası kullanılır; kayıtlar önce sıralanır.
- `by src_ip;`, her kaynak IP için ayrı durum tutar. Şu anda başka gruplama alanı desteklenmez. Farklı hedef sunucular ayrıca gruplanmaz.
- `count`, pencere sayacı eşiğin altından eşiğe çıktığında alarm verir. Pencere eşiğin altına düşmeden gelen ek olaylar tekrar alarm üretmez.
- `unique`, ilgili alandaki farklı değerleri sayar; aynı port veya kullanıcı tekrarları sayıyı artırmaz. Aynı eşik geçişi davranışı uygulanır.
- `sequence(A, B) >= N`, B'den kesin olarak önceki N adet A olayını arar. Eşik A olaylarının sayısıdır. A ve B aynı zaman damgasındaysa aralarında sıra varsayılmaz. N adet A ile B'nin tamamı aynı pencerede olmalıdır. Alarmdan sonra B'den önceki A olayları tüketilir; yeni bir alarm yeni A olayları gerektirir.
- `all(A, B)`, aynı pencere ve kaynak IP içinde her iki kaynaktan en az bir olay arar; sıra önemli değildir. Alarmdan sonra o IP'nin eşleştirme durumu temizlenir. Sonraki alarm yeni bir çift gerektirir.
- Alan koşulu, eşleşen her olay için ayrı alarm verir; bu türde pencere üzerinde toplulaştırma yapılmaz.
- Alarm dayanakları sayımda eşik kayıtlarını, benzersiz sayımda her farklı değer için bir kaydı, sıralı ilişkide N adet A ve bir B'yi, çok kaynaklı ilişkide birer A/B kaydını içerir.

Her kural, gruplama satırından sonra isteğe bağlı `except src_ip in ["203.0.113.50"];` satırı içerebilir. IP istisnası bütün tespit türlerinde sayım/eşleştirmeden önce uygulanır; diğer kuralları değiştirmez. CIDR/ağ aralığı ve başka alanlarda istisna henüz desteklenmez.

## Uygulama sınırları

Sentetik EVE örneklerini yerel üretici oluşturur; Suricata çalıştırılıp gerçek trafik yakalanmış değildir. Okuyucu `flow` ve `alert` kayıtlarını destekler; prototip çevrimdışı dosya değerlendirmesidir. Mevcut örnekler işlev doğrulaması içindir, gerçek saldırı başarımını ölçmez.

Hazır şablon yönetimi, kullanıcı arayüzü, AI, kalıcı alarm saklama, CIDR eşleştirme ve daha geniş mantıksal ifadeler geliştirme kapsamındadır. Şu anda kullanıcı `.dsl` dosyalarını değiştirerek veya yeni dosya ekleyerek kural tanımlar. `main.py`, `examples/` içindeki tüm `.dsl` dosyalarını çalıştırır; CLI tek kuralı seçili kayıt dosyalarına uygular.
