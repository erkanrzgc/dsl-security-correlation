# Güvenlik olay analizi · Canlı gösterim

**Süre:** Yaklaşık 4 dakika. VS Code'da `DSL2` klasörünü aç. Dosyaları bulmak için **Ctrl + P** tuşlarına bas, aşağıdaki yolu yaz ve **Enter**'a bas. Bu rehberi görsellerle açmak için **Ctrl + Shift + V** kullan.

## 1. Sistemin akışını göster

![Çalışan prototip ve planlanan AI adımı](images/system-flow.png)

> “Hocam, ilk başta tek bir SSH sayım kuralımız vardı. Şimdi iki kayıt biçimini ortak bir yapıya çevirip beş kural türünü çalıştırıyoruz. Lark kuralı ayrıştırıyor, Python motoru ise koşulu olaylara uyguluyor.”

## 2. Kuralı aç ve programı çalıştır

1. `examples/ssh_basarisiz_sonrasi_basarili.dsl` dosyasını aç. `sequence(...)`, `>= 2`, `in 60s` ve `by src_ip` bölümlerini göster.
2. Kök dizindeki [main.py](../main.py) dosyasını aç. Sağ üstteki **▶ Run Python File** düğmesine bas.
3. Terminalde `ssh_basarisiz_sonrasi_basarili.dsl` ve yanındaki **Alarm: 1** sonucunu bul. Altındaki üç dayanak referansını göster.
4. `outputs/analysis/sentetik_ssh.log` dosyasını aç. İlk iki satırdaki `Failed password` ve üçüncü satırdaki `Accepted publickey` ifadelerini göster.

> “Bu kural aynı IP’den 60 saniyelik pencere içinde en az iki başarısız girişin ardından başarılı giriş arıyor. Alarmın dayanağı logun ilk üç satırı. Bu kayıtları program çalışırken sentetik senaryodan oluşturuyoruz.”

## 3. Eşiği canlı değiştir

1. Aynı [sıralı kuralı](../examples/ssh_basarisiz_sonrasi_basarili.dsl) aç. `>= 2` değerini **`>= 3`** yap ve **Ctrl + S** ile kaydet.
2. `main.py` sekmesine dön ve **▶** düğmesine tekrar bas. Terminalde bu kuralın sonucunu bul. **Alarm: 0** görürsün.
3. Değeri tekrar **`>= 2`** yapıp kaydet ve yeniden çalıştır. Sonuç **Alarm: 1** değerine döner.

> “Şimdi başarılı girişten *önce* üç başarısızlık arıyoruz. Başarıdan önce iki başarısızlık var, sonraki başarısız kayıtlar bu sırayı tamamlamıyor. DSL dosyasındaki tek değişiklikle motorun sonucu değişti.”

## 4. İki kaynaklı kuralı göster ve kapat

Terminalde `ag_ssh_iliskisi.dsl` sonucunu göster. Dayanaklar `sentetik_ssh.log:2` ve `suricata_eve.jsonl:5`. İstersen dosyaları `outputs/analysis/` altında açıp **Ctrl + G** ile ilgili satıra git. [İki kaynaklı DSL kuralı](../examples/ag_ssh_iliskisi.dsl)

> “Burada aynı kaynak IP ve zaman penceresi içinde bir SSH başarısızlığıyla bir ağ alarmını eşleştiriyoruz. İki farklı dosyadan gelen kayıtlar tek alarmı destekliyor.”

> “Varsayılan senaryoda 12 sentetik olayı 7 örnek kuralla değerlendirdik. Altı kural alarm verdi, izin listeli kural sıfır alarm verdi. Sonraki adımımız normal ve şüpheli örnekleri çeşitlendirmek. AI tarafında ilk hedefimiz, motorun ürettiği alarmı dayanak kayıtlarla açıklatmak.”

## Kod sorulursa

| Açılacak dosya | Gösterilecek yer |
|---|---|
| [ornek_calistirma.py](../src/dsl_guvenlik/ornek_calistirma.py) | `kurallari_calistir` içinde kural okunur, ayrıştırılır, doğrulanır ve motor çağrılır. |
| [kurallar.lark](../src/dsl_guvenlik/dsl/kurallar.lark) | `count`, `unique`, `condition`, `sequence` ve `together` gramer tanımları. |
| [motor.py](../src/dsl_guvenlik/motor.py) | `degerlendir` içinde IP grupları, zaman penceresi ve alarm dayanakları. |
| [sonuc.json](../outputs/analysis/sonuc.json) | Çalıştırma sonrası kural başına alarm sayısı ve kanıt referansları. |

![Sayım, sıralı ilişki ve çok kaynaklı ilişki](images/rule-examples.png)
