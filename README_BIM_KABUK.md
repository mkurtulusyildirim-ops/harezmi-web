# BIM mahal sınırı kenar kontrolü

16 Kasım 2026

## Eklenen işlev

IFC mahal sınırlarının kenar bağlantıları incelenir. Seçili sınır düzeyindeki iç, dış ve sanal sınırların okunabilen poligon geometrileri ortak mahal koordinat sisteminde değerlendirilir. Kontrol sonucu BIM inceleme ekranına, hesap kaynak kaydına ve PDF'nin ilk sayfasına eklenir.

Sonuçlar:

- **Açık:** eşleşmeyen kenar var.
- **Kontrol edilemedi:** eksik/desteklenmeyen sınır geometrisi veya kontrol boyut sınırı var.
- **Belirsiz:** aynı kenarda çoklu yüzey, birden fazla bağlantısız bileşen veya üç boyutlu kabuk için yetersiz geometri var.
- **Kenarlar eşleşiyor:** desteklenen yüzeylerin kenar eşleşmesi bu kontrolde sağlandı. Hacim, kendi kendini kesme, geometrinin gerçek mekânı kapsaması ve ısıl kabuk tamlığı bu sonuçla onaylanmaz.

Kenar eşleştirme toleransı 0,00001 m'dir. T-bağlantı oluşturacak ara köşe noktalarıyla doğrusal kenarlar bölünerek karşılaştırılır. Küçük açıklıklar keyfi olarak kapatılmaz. Tek mahal için toplam poligon köşesi 2500'ü geçerse bu kontrol doğrulanamadı durumuna geçer; bütün modelin desteklendiği iddia edilmez.

## Kısıtlı kapsam onayı

Sonuç kenar eşleşmesi değilse dış yüzey aktarımı için ayrıca kapsam onayı gerekir. Bu onay hem hazırlama hem hesap endpoint'inde aranır. Kayda onayın verilip verilmediği yazılır. Onay, modelin doğru olduğunu kabul etmek değildir; hesabın yalnızca aktarılan dış yüzeylerle sınırlı olduğunun kabulüdür.

Elle hesap ekranı korunur. Bekleyen bir yüzey aktarımı sırasında inceleme değiştirilirse eski yanıt forma uygulanmaz. İncelemeyi kapatıp elle girişe dönülmesi de bekleyen aktarımı geçersiz kılar.

## Doğrulama

- 5 kabuk testi geçti: pencere deliği olan kapalı örnek, ara köşeyle bölünmüş kenar, çatının eksik olması, 1 mm açıklık, eksik geometri, mükerrer yüzey ve kısıtlı kapsam onayı.
- 7 yüzey aktarım testi geçti. Onay verilmeden yapılan hazırlama/hesap isteklerinin reddedildiği ve sonuç kaydı oluşturmadığı doğrulandı.
- 10 BIM ve 5 rapor testi geçti.
- 5 BIM DOM testi geçti; bunlardan biri kapsam onayını, biri bekleyen aktarım yanıtının daha yeni incelemeyi ezmemesini kontrol ediyor.
- Beş sayfalık sentetik örnek rapor güncellendi ve PNG görüntüleri incelendi. İlk sayfada eksik mahal sınırı uyarısı bulunduğu ayrıca metin kontrolüyle doğrulandı.

İşlemci sürümü 3'e yükseltildi. Önceki ayrıştırıcıyla yüklenmiş IFC yeniden yüklendiğinde yeni kontrollerle işlenir; eski hesaplar silinmez ve model sürümü değişimi izlenir.

## Açık işler

Bu, gerçek müşteri IFC projesi üzerinde bağımsız doğrulanmış bir tam kabuk denetimi değildir. Gerçek WebGL arayüzü bu aşamada yeniden test edilmedi; DOM testleri GPU testi değildir. Sıradaki işler hacim/topoloji doğrulamasını gerçek modellerle genişletmek, iç komşuluk ve toprak temasını ayrı hesap kurallarıyla eşlemek, ardından kanal/boru ağlarına geçmektir.

Değişiklikler yerel Python web uygulamasındadır. Canlı sitede hesap sunucusu henüz bağlı değildir. Kullanıcı proje dosyaları test verileriyle değiştirilmedi; doğrulamalar ayrı veritabanlarında yapıldı.
