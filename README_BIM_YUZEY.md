# BIM mahal dış yüzeyi aktarımı

16 Kasım 2026

## Tamamlanan akış

Yerel uygulamanın BIM ekranında IfcSpace seçildiğinde **Mahalle ilişkili dış yüzeyler** incelemesi gösterilir. Duvar, pencere, kapı, çatı ve döşeme sınıfları için hesap elemanı eşlemesi vardır. Kapı, mevcut motorun opak yüzey türüyle ve ayrı kapı koduyla temsil edilir. Bütün türler için otomatik mühendislik uygunluğu iddiası yoktur.

- Yalnızca açık fiziksel dış sınırlar değerlendirilir. İç, sanal ve özel/toprak sınırları atlanır ve sayıları kaydedilir. İkinci düzey varsa daha alt düzeylerle karıştırılmaz.
- Alan, IfcRelSpaceBoundary'nin seçili mahale ait IfcCurveBoundedPlane geometrisindeki kapalı 2B poligondan okunur. Delikler çıkarılır. Bütün duvarın Qto alanı mahal alanı yerine kullanılmaz.
- Kendini kesen, açık veya uygunsuz poligonlar aktarılmaz. Desteklenmeyen eğri yüzeyler için alan uydurulmaz.
- Ana yüzeyin pencere/kapı açıklıklarıyla alt sınır alanları uyuşmazsa otomatik net alan kullanılmaz. Aynı elemana ait aynı yüzey geometrisi mükerrer sınırda kullanılmışsa aktarım engellenir.
- U değeri yalnızca ilgili Pset özelliği, açık birim ve doğru fiziksel boyut mevcutsa aktarılır. W/(m² K) dönüşümünde IFC'nin GRAM tabanlı kütle ölçeği kg tabanına normalize edilir. Eksik U kullanıcıdan istenir.
- Yön tahmin edilmez; kullanıcı seçer. Bu aşamada toprak teması mevcut özel elle hesap akışına bırakılır.
- Alan eksikse veya kullanıcı değiştirirse, kullanıcı düzeltmesi ayrıca onaylanır ve kaynak kaydında açıkça belirtilir.
- Dış sınırların her biri bir kez incelenmeden aktarım tamamlanmaz. Hesap sırasında yüzey değerleri sunucuda inceleme kaydıyla tekrar karşılaştırılır.
- İnceleme değerleri değişince hesap onayı kaldırılır. Yeniden uygulama veya açıkça elle girişe dönme gerekir. Elle girişe dönülürse artık BIM yüzey kaynağı iddiası taşınmaz.

## Rapor

Yeni örnek raporda 10 m² net opak duvar ve 2 m² pencere bulunur. Duvarın 12 m² brüt alanındaki 2 m² açıklık ayrıca duvar olarak hesaplanmaz. Her yüzey için alan, U ve yönün kaynağı yazılır; GlobalId ve sınır kayıtları teknik ekte saklanır.

Örnek kontrolü: 10 × 0,5 × 23 + 2 × 1,5 × 23 = 184 W zamsız iletim. Kayıtlı yüzde 12 düzeltmeyle 206,08 W; 460 W havalandırmayla toplam 666,08 W. Örnekte emniyet payı sıfırdır. Bu değerler yalnızca sentetik test örneğidir; gerçek proje veya standart uygunluk onayı değildir.

## Doğrulama

- 6 yeni yüzey testi geçti: net alan/açıklık, açık U birimi, eksik yön/U, açıklıksız ana sınırın kullanıcı düzeltmesi, mükerrer/sahte/eksik inceleme, mükerrer geometri, açıklık uyuşmazlığı, çatı/döşeme sınıfları ve yanlış U fiziksel boyutu.
- 10 BIM testi ve 5 okunabilir rapor testi geçti.
- 3 BIM DOM testi, 5 mevcut editör DOM testi ve 11 abonelik/kota testi geçti.
- Yeni PDF beş sayfa olarak Poppler ile görüntülendi. Kaynak tablosu, teknik ek ve sayfalama incelendi.
- Testler geçici veritabanlarında çalıştı; kullanıcı projeleri test verileriyle değiştirilmedi.

## Sınırlar ve sonraki adım

Gerçek müşteri IFC dosyasıyla bağımsız doğrulama yapılmadı. Bu dış yüzey aktarımı, tam mahal kabuğunun kapalı/eksiksiz olduğu denetimi değildir. İç komşular, toprak teması, eğrisel sınırlar ve bütün yapı kabuğunun tamlığı ayrıca ele alınmalıdır. WebGL görüntüsü ve yeni inceleme paneli gerçek tarayıcıda henüz yeniden doğrulanmadı; DOM testleri GPU testi değildir.

Önceden yüklenen ilk sürüm modelleri sınır verisi içermiyorsa IFC yeniden yüklenmelidir. Ayrıştırıcı sürümü değiştiği için aynı dosya önceki sonuçları koruyarak yeniden işlenir. Güncel model sürümü kontrolü ve rapor kotası korunur.

Değişiklikler yerel Python web uygulamasındadır. İnternetteki tanıtım sitesi henüz Python hesap hizmetine bağlı değildir. Sonraki geliştirme, gerçek IFC üzerinden tam mahal kabuğu ve kat/komşuluk doğrulaması ile ardından kanal/boru ağı bağlantılarıdır.
