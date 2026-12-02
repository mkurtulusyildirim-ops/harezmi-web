// İsteğe bağlı gerçek tarayıcı duman testi.
// Kurulum: cd tests/e2e && npm install && npx playwright install chromium
// Sunucu:   .\venv\Scripts\python.exe run_app.py
// Çalıştır: npx playwright test
const { test, expect } = require('@playwright/test');
const fs = require('fs');

const baseURL = process.env.HAREZMI_BASE_URL || 'http://127.0.0.1:8000';

test('pano yüklenir, modül araması ve ana gezinme çalışır', async ({ page }) => {
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  await page.goto(baseURL + '/');
  await expect(page.locator('#workspace')).toBeVisible();
  await expect(page.locator('#project-select')).toBeVisible();
  await page.goto(baseURL + '/sekme7');
  await expect(page.locator('#module-select')).toBeVisible();
  await page.locator('input[aria-label="Modül ara"]').fill('VRF');
  await expect(page.locator('#module-select option')).not.toHaveCount(0);
  await page.locator('a[href="/sekme17"]').click();
  await expect(page.locator('#workspace')).toContainText('Proje Asistanı');
  expect(errors).toEqual([]);
});

test('PDF/DXF denetim ekranı ve erişilebilirlik bağlantısı', async ({ page }) => {
  await page.goto(baseURL + '/sekme14');
  await expect(page.locator('input[type=file][accept=".pdf"]')).toHaveAttribute('accept', '.pdf');
  await page.goto(baseURL + '/sekme15');
  // Sekme 15 aynı anda DXF ve karşılaştırma PDF'i sunduğu için seçiciler accept ile daraltılır.
  await expect(page.locator('input[type=file][accept=".dxf,.dwg"]')).toHaveAttribute('accept', '.dxf,.dwg');
  await page.keyboard.press('Tab');
  await expect(page.locator('.skip-link')).toBeFocused();
});

// Yeni hesap motoru: form -> hesapla -> uzman PDF indir.
// Sekme 3 (konfor) doğrudan modül bağlantısıyla açılır; form etiketleri
// Türkçe olmalı (ham anahtar adı görünmemeli) ve hesap sonrası uzman PDF
// düğmesi gerçek bir PDF üretmelidir.
test('konfor motoru form, hesap ve uzman PDF akışı', async ({ page }) => {
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  await page.goto(baseURL + '/sekme3?module=konfor-pmv_ppd');
  const form = page.locator('#calculation-form');
  await expect(form).toBeVisible();
  await expect(form).toContainText('Hava sıcaklığı (°C)');
  await expect(form).not.toContainText('hava_sicakligi_c');

  const expert = page.locator('#download-expert');
  await expect(expert).toBeDisabled();

  await page.getByRole('button', { name: 'Hesapla ve Kaydet →' }).click();
  await expect(expert).toBeEnabled({ timeout: 20000 });
  await expect(page.locator('#result-view')).toContainText('PMV');

  const [download] = await Promise.all([
    page.waitForEvent('download'),
    expert.click(),
  ]);
  expect(download.suggestedFilename()).toBe('mek-uzman-rapor.pdf');
  const dosya = await download.path();
  const veri = fs.readFileSync(dosya);
  expect(veri.subarray(0, 4).toString()).toBe('%PDF');
  expect(veri.length).toBeGreaterThan(2000);
  expect(errors).toEqual([]);
});
