# Anlaşılır ısı kaybı raporu

15 Kasım 2026

Yeni şablon mevcut web uygulamasının `/api/web/report/{id}` indirme akışına bağlandı. Sadece `isi-kaybi` modülüne uygulanır; diğer modüller mevcut şablonla çalışır. Kayıtlı girdiler ve hesap sonuçları değiştirilmez, PDF üretiminde hesap yeniden çalıştırılmaz ve yeni rapor hakkı tüketilmez.

## Rapor bölümleri

1. **Sonuç özeti:** toplam kW/W, bileşenler, emniyet payı ve önemli uyarılar.
2. **Girdi kaynakları:** değer, birim ve BIM/kayıtlı kullanıcı girdisi ayrımı; tanımlı yapı elemanlarının alan, U, sıcaklık farkı ve son kaybı.
3. **Hesap adımları:** kayıtlı formüller ve ara sonuçlar, aritmetik toplam kontrolü. Doğal/mekanik havalandırmanın birlikte toplanmadığı ve ısı köprüsünün ikinci kez eklenmediği açıkça yazılır.
4. **BIM görünümü:** hesabın bağlı olduğu model sürümünden seçili elemanın gerçek geometrisi; model değişimi ve kapsam uyarıları. BIM bağlantısı olmayan raporlarda bu bölüm bulunmaz.
5. **Teknik ek:** GlobalId, dosya özeti, kayıt kimlikleri ve ek hesap parametreleri.

Örnek BIM raporu beş sayfadır. Geometrisi bulunmayan kayıtlarda temsili bir bina uydurulmaz. Geçmişte kaydedilmemiş girdiler güncel varsayılanlarla doldurulmaz. Eski model uyarısı ilk sayfada da gösterilir. Aritmetik tutarsızlıklar sonuç değiştirilmeden işaretlenir.

## Kontroller

- 5 yeni rapor testi geçti: anlaşılır bölümler, kayıtların değişmemesi, eksik kaynak ve sayısal farkın görünmesi, eski model uyarısının ilk sayfada bulunması, uzun adlar/çok eleman için sayfalama ve yeni sonuç oluşturmadan PDF indirme.
- 10 BIM testi geçti.
- Mevcut 12 entegrasyon testi geçti. Önceki `SONUÇLAR` başlığı kontrolü ısı kaybı için yeni `SONUÇ ÖZETİ` başlığına uyarlandı; diğer modüllerde aynı kontrol korunur.
- Beş sayfa Poppler ile PNG'ye çevrilerek incelendi. Türkçe karakterler, tablo düzeni, birimler ve model görünümü kontrol edildi. Alt indisli rakamlar, yazı tipi uyumsuzluğuna karşı normal rakamlarla yazıldı.
- Örnek hesabın bağımsız aritmetik karşılaştırması: 20 × 0,5 × 23 × 1,12 + 1200 × 60 × 23 / 3600 = 717,6 W. Bu, bütün motorun veya standardın doğruluk onayı değildir.

Yeni rapor modülü `backend/app/heat_loss_report.py` dosyasıdır. Önceki yönlendirici kaynak yedeği `web_router_rapor_oncesi.py` olarak bu klasördedir. Kullanıcı proje verileri değiştirilmedi; testler ayrı SQLite veritabanlarında çalıştı.

## Açık işler

Gerçek müşteri IFC modeliyle tam iş akışı doğrulaması, eleman sınırlarının hesap yüzeyleriyle eşlenmesi, diğer modüllerin raporlarının aynı yapıya taşınması ve canlı Python barındırması sürmektedir. İnternetteki tanıtım sitesinde bu hesap/PDF akışı henüz açık değildir.
