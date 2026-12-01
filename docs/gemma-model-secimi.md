# Gemma 4 31B model seçimi

**İlk model adayımız Gemma 4 31B.** EVREN’deki model adı `gemma-4-31b`. Bu modeli ilk aday olarak aldık çünkü EVREN API’si üzerinden erişebildik ve deneme isteğine yanıt aldık. Şu ana kadarki deneme bağlantıyı doğruladı. Alarm açıklama kalitesini ve diğer modellere göre başarımını henüz ölçmedik.

## Modelin projedeki görevi

DSL motoru alarmı üretir. İlk AI entegrasyonunda modele yalnızca tetiklenen kural ve alarmın dayanağı olan kayıtlar verilecek. Model hangi koşulun gerçekleştiğini, hangi satırların bunu gösterdiğini ve kayıtlardan neyin çıkarılamayacağını açıklayacak.

Bir SSH alarmında ilk iki kayıt başarısız giriş, üçüncü kayıt başarılı giriş gösteriyorsa açıklama bu sırayı ve ilgili satırları belirtmeli. Yalnızca bu üç kayda bakarak hesabın ele geçirildiğini ileri sürmemeli.

## Karşılaştırmada kullanacağımız metrikler

| Metrik | Nasıl ölçeriz? |
|---|---|
| Açıklama doğruluğu | IP, olay sırası ve alarmın tetiklenme nedeni doğru verilen örneklerin oranı. |
| Kayıt referansı doğruluğu | Açıklamayı gerçekten destekleyen dosya ve satır referanslarının, verilen tüm referanslara oranı. |
| Dayanaksız iddia oranı | Verilen kayıtlardan çıkarılamayan en az bir iddia içeren yanıtların oranı. |
| Yanıt süresi | İsteği göndermemiz ile tam yanıtı almamız arasında geçen süre. Birden fazla denemede ortanca süreyi karşılaştırırız. |
| Kullanım sınırları | EVREN’de aday model için geçerli kota ve varsa maliyetin beklenen kullanımımıza yeterliliği. |

Aday modellere aynı sentetik alarm örneklerini ve aynı talimatı vereceğiz. Önce her örnek için beklenen açıklama ve doğru satırları belirleyeceğiz. Seçimde açıklama ve referans doğruluğuna öncelik vereceğiz. Benzer kalitedeki modelleri yanıt süresi ve kullanım sınırlarıyla karşılaştıracağız.

## Hocaya kısa anlatım

> “Hocam, Gemma 4 31B’ye EVREN üzerinden erişebildiğimizi bir API isteğiyle doğruladık. Bu yüzden onu ilk aday olarak seçtik. Alarmı DSL motorumuz üretiyor. Modelin ilk görevi, alarmın neden oluştuğunu dayanak loglarla açıklamak. Aynı örnekleri diğer adaylarda da deneyip hangisinin olayları doğru aktardığını, doğru satırlara işaret ettiğini ve ne kadar sürede yanıt verdiğini karşılaştıracağız.”

[AI’nin proje akışındaki yeri](mimari.md#arayüz-ve-ai)
