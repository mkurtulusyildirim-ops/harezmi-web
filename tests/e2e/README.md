# Tarayıcı E2E testleri (isteğe bağlı)

Bu klasör gerçek Chromium üzerinde pano, modül arama, PDF/DXF denetim ekranı ve
erişilebilirlik skip-link davranışını doğrular. Test paketi normal `unittest`
sayımına dahil değildir; Playwright ve tarayıcı indirmesi gerektirir.

```powershell
cd tests\e2e
npm install
npx playwright install chromium
# Ayrı terminalde: .\venv\Scripts\python.exe run_app.py
$env:HAREZMI_BASE_URL='http://127.0.0.1:8000'
npx playwright test
```

Sunucu çalışmıyorsa testler bağlantı hatası verir; bu, uygulama regresyonu
değildir. CI ortamında `HAREZMI_BASE_URL` ve Playwright kurulumu sağlanmalıdır.

## Doğrulama notları

- 1 Aralık 2026: Chromium 1.55 ile yerelde **2/2 geçti**. `/sekme15` aynı anda DXF
  ve karşılaştırma PDF'i sunduğu için dosya seçicileri `accept` ile daraltılır.
- 2 Aralık 2026: üçüncü senaryo eklendi (`konfor motoru form, hesap ve uzman PDF
  akışı`) — `/sekme3?module=konfor-pmv_ppd` formu Türkçe etiketlerle açılır, hesap
  sonrası `#download-expert` etkinleşir ve indirilen `mek-uzman-rapor.pdf`
  gerçekten `%PDF` + 2 KB'dan büyüktür. Yerelde **3/3 geçti** (`npx playwright
  test`, Chromium 1.55).
- `#workspace` kimliği yalnızca `<main>` üzerindedir; skip-link ve JS yerleşimi bu
  tek hedefi kullanır (iç kap `workspace-placeholder` sınıfındadır).
