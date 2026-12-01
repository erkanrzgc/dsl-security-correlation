# Önerilen sistem mimarisi

![Bileşenler ve veri akışı](images/mimari.png)

## Mevcut prototip

Çalışan akış: sentetik kayıt üretimi → SSH/EVE okuyucuları → ortak olaylar → DSL ayrıştırma ve doğrulama → beş kural türünün değerlendirilmesi → JSON sonuç. Gruplama kaynak IP'ye, değerlendirme kaynak zamanına dayanır. AI, arayüz ve SQLite henüz uygulanmamıştır; aşağıdaki ilgili bölümler geliştirme hedefleridir.

## Olay hattı

Suricata EVE `alert` ve `flow` ile Linux SSH kayıtları kaynak adaptörleriyle normalize edilir. Ortak olay modelinde kaynak referansı, zaman, IP/port/protokol ve mevcut uygulama alanları korunur. Eksik alanlar tahmin edilmez. Port çeşitliliği senaryosu için bağlantı görünürlüğü sağlayan `flow` kayıtları kullanılır.

## Kural hattı

Kullanıcı, hazır/özel şablon veya AI taslağından gelen DSL metni Lark ile ayrıştırılır. Sözdizim ağacından AST üretilir; kaynak, alan, eşik, süre ve gruplama denetimleri sonrasında IR oluşturulur. Lark ayrıştırmadan, tespit motoru sayım ve korelasyondan sorumludur.

## Değerlendirme ve kayıt

Motor her kural ve grup için zaman penceresini değerlendirir. Canlı değerlendirmede pencere alma zamanına göre `(t-W, t]` olarak planlanmıştır; kaynak zamanı kanıt için ayrıca saklanır. Yeniden oynatımda kontrollü saat kullanılarak aynı sınırlar sınanacaktır. Tekrar kayıt, geç gelen kayıt, aynı zamanlı olay, yeniden başlatma ve alarm tekrarının davranışı dil/motor sözleşmesinde tanımlanacaktır.

Alarmlar ilgili kural ve dayanak olaylarla SQLite içinde saklanır. IP ortaklığı ilişkilendirme anahtarıdır; tek başına kimlik veya nedensellik kanıtı değildir.

## Arayüz ve AI

Arayüz kural/şablon düzenleme, test etme ve alarmdan dayanak kayıtlara erişme akışlarını sunacaktır. AI entegrasyonu üç adımda geliştirilecektir:

1. **Alarm açıklaması:** Motor alarmı oluşturduktan sonra, kullanıcının isteğiyle kural ve yalnızca o alarma dayanak olan kayıtlar modele verilir. Model hangi olayların hangi koşulu sağladığını açıklar; kullandığı kayıt referanslarını ve belirsizlikleri belirtir. IP ortaklığı saldırgan kimliği veya başarılı bir saldırı olarak yorumlanmaz. Döndürülen referansların sağlanan kayıtlar arasında olup olmadığı uygulamada kontrol edilir; bu kontrol açıklamanın tamamen doğru olduğunu tek başına kanıtlamaz.
2. **Kural taslağı:** Kullanıcı doğal dille bir tespit isteği yazar. Modele mevcut gramer, desteklenen alanlar ve örnek kurallar verilir. Model yalnızca bir DSL taslağı önerir. Taslak Lark ve anlamsal doğrulamadan geçirilir, örnek kayıtlarda sınanır ve kullanıcı kabul ederse kaydedilir. AI yeni bir operatör veya motorun desteklemediği kural türünü kendiliğinden ekleyemez.
3. **Yanlış pozitif incelemesi:** Kural, dayanak kayıtlar ve kullanıcı tarafından verilmiş meşru etkinlik bilgisiyle eşik/pencere/istisna önerisi hazırlanır. Öneri, başlangıç kuralıyla aynı etiketli test verisinde karşılaştırılır. Azalan yanlış alarmlarla birlikte kaçırılan saldırılar da gösterilir. Kullanıcı kabul ederse değişiklik uygulanır. AI yorumu gerçek etiket yerine kullanılmaz.

İlk entegrasyon hedefi yalnızca alarm açıklamasıdır. Çalışan tespit yolu değişmez: **kayıt → kural motoru → alarm**. AI, alarm sonrasında çağrılan isteğe bağlı bir yardımcıdır. Servis çalışmazsa alarm ve dayanaklar korunur; çekirdek tespit devam eder. API anahtarı modele veya kayıtlara eklenmez. Log metinleri veri olarak ele alınır, talimat olarak kullanılmaz; bu yaklaşım prompt injection riskini tamamen ortadan kaldırdığı iddiası taşımaz.

Kural çeşitliliği gramer ve motor geliştirmesiyle artırılır. Yeni tür önce Python tarafında uygulanıp test edilir; daha sonra AI'ye verilen gramer ve örnekler güncellenir. Aynı türde farklı eşik/port/kullanıcı kuralları oluşturmak yeni bir değerlendirme türü sayılmaz. İlk model adayı EVREN üzerinden erişilen Gemma'dır; bağlantı testi, görev başarımı veya modeller arası üstünlük kanıtı değildir.

Bu belge uygulanacak tasarımı anlatır. Bileşenlerin tamamlandığı iddiası taşımaz.
