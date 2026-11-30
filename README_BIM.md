# BIM geliştirmesi — ilk çalışan aşama

15 Kasım 2026

## Kullanılabilir işlevler

Yerel web uygulamasında sol menüye **BIM Model ve Hesap** sekmesi eklendi. Mevcut uygulama normal şekilde başlatıldıktan sonra `/sekme19` adresinden açılır. İnternetteki tanıtım sitesi henüz Python hesap hizmetine bağlı değildir; bu sürüm orada kullanılamaz.

1. `.ifc` modeli yüklenir ve modelin özgün dosyası projeye kaydedilir.
2. IFC elemanları kat, tür ve ad/GlobalId ile filtrelenir. WebGL destekli tarayıcıda gerçek IFC geometri üçgenlerinden üretilen 3B model döndürülür, yakınlaştırılır ve eleman seçilir. WebGL yoksa liste ve hesap bağlantısı çalışır.
3. 102 kayıtlı hesap alt modülü ve ayrı çalışan U değeri hesabından biri seçilir. Böylece havuz ve yangın dahil modüller, kullanıcı tarafından doğrulanan hesap girdileriyle IFC elemanına ilişkilendirilebilir.
4. İlk otomatik aktarım: IfcSpace içindeki açık NetFloorArea, yoksa GrossFloorArea miktarı, ısı kaybı hesabının mahal_alan_m2 alanına **Model değerini uygula** düğmesiyle alınır. Birim uygun değilse aktarılmaz. Malzeme, U değeri veya sıcaklık gibi eksik bilgiler uydurulmaz.
5. Kullanıcı girdileri onaylamadan hesap çalışmaz. Başlangıç değerleri örnektir; tasarım kabulleri olarak onaylanmış değildir. Mevcut U kütüphanesi bağlantısı ısı kaybı/kazancı hesaplarında korunur.
6. Sonuçla birlikte IFC dosya SHA-256 özeti, model sürümü, GlobalId, kat ve aktarılan alanlar aynı işlemde saklanır. Bunlar PDF raporunda gösterilir.
7. Yeni model yüklenince önceki sonuçlar silinmez. Arşiv ve PDF, eski sürümde hesaplandığını ve güncel model için yeniden hesap gerektiğini gösterir. Eski modelden yeni hesap kaydı oluşturulması engellenir.
8. Model yükleme ve görüntüleme rapor hakkı tüketmez. BIM üzerinden hesap kaydı normal abonelik kotasını kullanır. Aynı girdiler, eleman ve modelle tekrar hesap ek hak tüketmez; farklı model/eleman ayrı rapordur.
9. **Model ve hesap arşivini indir** özgün IFC sürümlerini, sonuçları ve kaynak bağlantılarını ZIP dosyasında saklar. Bu arşiv için otomatik geri yükleme henüz yoktur. Eski JSON proje dışa aktarımı BIM dosyalarını içermez; BIM için bu ayrı arşivi kullanın.
10. **IFC sonuç dışa aktarımı** (`/api/web/bim/export/{result_id}`) seçili elemana `Harezmi_Hesap` property set'ini yazar. Modül, sonuç kimliği, model SHA-256 özeti, girdi ve sonuçtaki sayı/metin alanları IFC dosyasına aktarılır. Kaynak model değiştirilmez; indirilen kopya üretilir.

## İlk sürüm sınırları

- Havuz, yangın ve diğer modüllerde otomatik mühendislik girdisi eşlemesi henüz yapılmadı. Ortak eleman/kaynak bağlantısı vardır; bunun tüm alt modüllerde otomatik tasarım yapıldığı anlamına gelmediğine dikkat edilmelidir.
- Gerçek CFD, otomatik kanal/boru güzergâhı, çakışma kontrolü ve Revit eklentisi henüz yoktur. IFC'ye sonuç yazımı `Harezmi_Hesap` property set'i ile yapılır; tüm MEP sistem topolojisini üreten tam IFC yazımı değildir.
- Bir sonuç bir IFC elemanına bağlanır. Çok elemanlı sistem eşlemesi, sistem topolojisi ve ağ bağlantılarını doğrulama sonraki aşamadır.
- Model değişimi şu aşamada bütün önceki model sonuçlarını eski kabul eder; eleman bazında değişiklik karşılaştırması henüz yoktur.
- PDF kaynak metadatasını içerir; etkileşimli 3B model görüntüsü henüz PDF'ye eklenmez.
- En fazla 25 MB, 1500 IfcProduct, 250.000 gösterim üçgeni ve 60 saniyelik işleme sınırı uygulanır. Gösterilemeyen geometriler uyarılır. IFCZIP ve RVT doğrudan kabul edilmez.
- Yerel uygulamaya IfcOpenShell 0.9.0.post1 kuruldu; requirements-web.txt güncellendi. Three.js dosyaları ve lisansı yerel statik dosyalar olarak saklandı; çalışma sırasında CDN gerektirmez.

## Doğrulama ve kanıt

10 BIM testi geçti: mm → m geometri, açık alan/uzunluk birimleri, miktara özel cm² birimi, eksik birimin aktarılmaması, model sahipliği, bozuk dosya/yinelenen GlobalId reddi, kullanıcı onayı, kaynak sahteciliği reddi, eski sürümün engellenmesi, U hesabı, arşiv içeriği ve kota/tekrar rapor akışları dahil.

2 yeni DOM testi WebGL açılamadığında liste/formun kullanılmasını ve seçim değişince eski asenkron sonuçtan PDF gösterilmemesini doğruladı. Mevcut 12 entegrasyon, 11 kota/abonelik ve 5 görsel editör DOM testi de geçti.

Örnek dosya sentetik IFC4 modelidir; gerçek müşteri projesiyle doğrulama yapılmadı. Yerel HTTP önizlemesine dış araçtan erişim zaman aşımına uğradı. Bu nedenle gerçek tarayıcıda WebGL görüntüsü henüz doğrulanmış sayılmaz. DOM testleri gerçek GPU çizimi testi değildir.

Örnek IFC ve PDF bu klasörde bulunur. Kaynak değişikliklerinden önce ZIP yedeği oluşturuldu. Kullanıcının mevcut projeleri test verisiyle değiştirilmedi; testler ve önizleme ayrı SQLite dosyalarında çalıştı.

## Sıradaki geliştirme

Gerçek bir mimari/MEP IFC dosyasında geometri ve miktar eşlemesini doğrulamak; ardından havuz, yangın ve kanal ağı için ayrı birim/topoloji sözleşmeleri ve bağımsız hesap örnekleri eklemek. Canlı Python barındırması ayrı bir açık iştir. Bu aşama bütün mühendislik hesaplarının doğruluk onayı değildir.
