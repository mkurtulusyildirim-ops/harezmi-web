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
