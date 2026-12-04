# Üçüncü taraf bildirimleri (NOTICE)

Bu depo **tescilli** bir yazılımdır: kullanım koşulları `LICENSE` dosyasındadır
(Harezmi MEP — Tescilli Yazılım Lisans Sözleşmesi). Bu dosya, yazılımın
taşıdığı üçüncü taraf bileşenlerin lisanslarını ve bilinçli kabul edilen
sapmaları kayda geçirir. Hukuki inceleme için girdi belgesidir.

## 1. Doğrulama

```powershell
python -m backend.app.lisanslar --check      # uyumsuzlukta çıkış kodu 1
python -m backend.app.lisanslar              # tam envanteri JSON döker
```

Envanter `requirements-web.txt` ile karşılaştırılır: bu dosyada listelenmeyen
bir bağımlılık yayın kapısını (`tests/web/test_release_gate.py` →
`LisansEnvanteriTestleri`) kırmızıya döndürür.

## 2. Doğrudan çalışma zamanı bağımlılıkları

| Paket | Lisans | Not |
|---|---|---|
| fastapi | MIT | Web çatısı |
| uvicorn | BSD-3-Clause | ASGI sunucu |
| jinja2 | BSD-3-Clause | Şablonlar |
| pydantic | MIT | Şema doğrulama |
| python-multipart | Apache-2.0 | Dosya yükleme |
| numpy | BSD-3-Clause | Sayısal çekirdek |
| matplotlib | PSF-2.0 (BSD uyumlu) | Grafikler |
| reportlab | BSD-3-Clause | PDF üretimi |
| pandas | BSD-3-Clause | Tablo işleme |
| openpyxl | MIT | XLSX |
| sqlalchemy | MIT | Veritabanı katmanı |
| ezdxf | MIT | DXF okuma/yazma |
| pypdf | BSD-3-Clause | PDF denetimi |
| python-pptx | MIT | PPTX sunum |
| cryptography | Apache-2.0 OR BSD-3-Clause | AES-256-GCM yedek şifreleme |
| ifcopenshell | LGPL-3.0 | IFC; **sapma kaydı** (§3) |
| pymupdf | AGPL-3.0 | OCR/görüntü; **sapma kaydı** (§3) |
| rapidocr-onnxruntime | Apache-2.0 | OCR motoru |

System paketi: `fonts-dejavu-core` (DejaVu Yazı Tipleri Lisansı, izin verici)
Türkçe glifler için Docker imajına kurulur.

## 3. Bilinçli kabul edilen sapmalar

Aşağıdaki bileşenler güçlü/zayıf copyleft lisans taşır. Kayıt
`backend/app/lisanslar.py` → `KABUL_EDILEN_SAPMALAR` içinde tutulur ve gate
testi bu kaydın gerekçesiz silinmesini engeller.

### 3.1 pymupdf — AGPL-3.0

- **Gerekçe:** OCR ve görüntü dönüşümünde kullanılıyor. AGPL, ağ üzerinden
  hizmet verilen yazılımlarda kaynak paylaşımı yükümlülüğü doğurur; tescilli
  `LICENSE` ile çelişmemesi için ticari lisans gerekir.
- **Kapatma:** Artifex ticari lisansı satın alınana kadar ürün **iç
  kullanım/pilot** modunda kalır. Alternatifler (pdfium, Ghostscript) açık iştir.
- **Sorumlu:** Ürün sahibi + hukuk.

### 3.2 ifcopenshell — LGPL-3.0

- **Gerekçe:** IFC okuma/yazma. Kütüphane değiştirilmeden, ayrı süreçte
  kullanıldığı için tescilli kodun lisansını bulaştırmaz.
- **Kapatma:** Sürüm `requirements-web.txt` içinde sabitlenir; kaynak kodu
  değiştirilmez. Değişiklik gerekirse yama yayınlanır.
- **Sorumlu:** Teknik lider.

## 4. Üçüncü taraf içerik

- Örnek proje/şablon verileri ve ekran görüntüleri bu depoda üretilmiştir.
- Müşteri IFC/glTF modelleri yalnızca çalışma zamanında işlenir; depoya
  girmez ve raporlara gömülmez.
