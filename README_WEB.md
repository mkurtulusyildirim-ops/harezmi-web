# Harezmi MEP — resmî web sitesi

**Marka:** Harezmi MEP (kısa ad: MEP; kısaltma: Mekanik · Elektrik · Tesisat) · **Alan adı:** `buildmepai.com`.

## 2 Aralık 2026 — ödeme adaptörü, rclone offsite, KVKK envanteri ve lisans kapısı

Yayın öncesi "dış işler" listesindeki kalemlerin **kod tarafı** kapatıldı; geriye
yalnızca hesap/satın alma ve hukuki karar adımları kaldı.

- **Ödeme sağlayıcı adaptörleri:** `backend/app/payment_adapters.py` — `generic`
  (mevcut HMAC-SHA256 sözleşmesi) ve `stripe` (`Stripe-Signature: t=..,v1=..`)
  adaptörleri. Adaptör, imzayı sağlayıcının şemasıyla doğrular ve ham gövdeyi
  ortak olaya çevirir (`checkout.session.completed` → `subscription.paid`,
  `invoice.paid` → `subscription.renewed`). Webhook ucu sağlayıcıyı
  `X-Harezmi-Payment-Provider` başlığından veya `Stripe-Signature` varlığından
  tanır; `GET /api/web/payments/status` artık adaptör kataloğunu döndürür.
  `tests/web/test_payment_adapters.py` — 21 test (imza, zaman aşımı, çoklu `v1`,
  alan eşlemesi, uçtan uca abonelik aktivasyonu ve idempotency).
- **Uzak (offsite) yedek:** `backend/app/backup_offsite.py` +
  `python -m backend.app.backup --sync-offsite`. `rclone copy --checksum
  --immutable` ile yalnızca `web_projects-*` dosyalarını taşır, `rclone check
  --one-way` ile doğrular; hata `status=error` + çıkış kodu `1` üretir (cron
  alarmı). Preflight uzak hedef tanımlıysa `uzak:yol` biçimini ve rclone ikili
  dosyasını denetler. Testler sahte runner ile gerçek rclone gerektirmez
  (`tests/web/test_backup_offsite.py` — 10 test).
- **KVKK veri işleme envanteri:** `GET /api/web/privacy/envanter`
  (`backend/app/privacy.py`) — yedi kayıt: veri, amaç, hukuki dayanak, saklama,
  imha yöntemi ve **işleyen kod dosyası**. Süreler ortamdan okunur
  (`HAREZMI_BACKUP_KEEP_DAYS`, `HAREZMI_VOICE_RETENTION_DAYS`,
  `HAREZMI_LOG_BACKUP_COUNT`), böylece envanter `.env.production` ile çelişmez.
  Testler kaynak dosyaların gerçekten var olduğunu da doğrular
  (`tests/web/test_privacy_inventory.py` — 11 test).
- **Üçüncü taraf lisans kapısı:** `NOTICE.md` + `backend/app/lisanslar.py`
  (`python -m backend.app.lisanslar --check`). `requirements-web.txt` içindeki
  her paket lisansıyla eşlenir; güçlü copyleft (AGPL/GPL/SSPL) **gerekçeli sapma
  kaydı** olmadan geçemez. Bu envanter iki gerçek bulguyu kayda geçirdi:
  `pymupdf` AGPL-3.0 (ticari lisans veya alternatif gerekli) ve `ifcopenshell`
  LGPL-3.0 (değiştirilmeden, ayrı süreçte kullanım). `LICENSE` artık `NOTICE.md`
  ve `--check` komutuna işaret eder.
- **Yayın katmanı kapıya bağlandı:** `YayinKatmaniTestleri` Caddyfile'ın HSTS +
  güvenlik başlıklarını, gateway başlık enjeksiyonunu ve
  `header_up -Authorization` temizliğini; `compose.pilot.yml`'in uygulamayı
  yalnızca `127.0.0.1:8000`'de tuttuğunu; proxy'nin yalnızca 80/443 açtığını,
  `${HAREZMI_GATEWAY_SECRET:?}` zorunluluğunu ve `.env.production.example`'ın
  kapının istediği anahtarları taşıdığını denetler.
- **Playwright e2e genişletildi:** yeni motor akışı gerçek tarayıcıda sınanıyor —
  `/sekme3?module=konfor-pmv_ppd` formu Türkçe etiketlerle açılıyor, "Hesapla ve
  Kaydet" sonrası uzman PDF düğmesi etkinleşiyor ve indirilen dosya `%PDF` +
  2 KB'dan büyük oluyor. Yerelde **3/3 geçti**.
- **Doğrulama:** `python -m unittest discover -s tests\web -p "test_*.py"` →
  **355/355 OK** (2.12.2026, 298 sn); yayın kapısı tek başına
  `python -m unittest tests.web.test_release_gate -v` → **33/33 OK** (8 sınıf);
  `python -m backend.app.lisanslar --check` → çıkış kodu `0`. GitHub Actions
  run #11 (`0214640`) dört işle yeşil.

## 2 Aralık 2026 — uygunluk kaydı, standart senkronu ve yayın kapısı

- **Uygunluk kaydı:** `UYGUNLIK_KAYDI.md` — 97 standart kaydının (21 kodda
  uygulanır · 30 kısmi · 42 yalnızca referans · 4 kapsam dışı), 21 sekmenin
  formül/standart yoğunluğunun ve beş hesap motorunun (PMV/PPD, lümen yöntemi,
  paralel kanal dalı, saatlik 5R1C, U değeri + TS 825) doğrulama testi/ölçütünün
  tek belgede toplandığı kayıt. Belge **elle yazılmaz**: `standart_katalogu` ve
  modül belgelerinden `backend/core/uygunluk_kaydi.py` ile üretilir
  (`python backend/core/uygunluk_kaydi.py`).
- **Yeni motorlar artık uzman PDF üretiyor:** konfor (PMV/PPD), aydınlatma
  (lümen), paralel kanal dalı ve saatlik 5R1C hesapları için `core/reporting/
  hesap_motoru_raporlari.py` eklendi; her rapor kapak + yönetici özeti +
  metodoloji (standart/formül) + girdi + sonuç tabloları + **doğrulama ölçütü ve
  onu ölçen test sınıfı** künyesini taşır. `reporting_bridge.REPORT_KEYS` bu dört
  modülü `pdf_registry` üreticilerine bağlar; web rapor ucu artık `canli:` genel
  dökümü yerine `uzman:` raporu döndürür.
- **Yeni yayın kapısı:** `tests/web/test_release_gate.py` — 19 test. Belgenin
  kaynakla birebir aynı olduğunu (elle düzenleme veya eskimiş belge yayına
  çıkamaz), katalogdaki kodların benzersizliğini, her motorun kaynak dosyasının
  ve doğrulama testinin gerçekten var olduğunu, motor standartlarının
  sınıflandırıldığını (kapsam dışı/belirsiz yasak, en az biri kodda uygulanır ya
  da kısmi), 21 sekmenin tamamının belgede yer aldığını, hiçbir modül belgesinin
  "belirsiz" standart iddia etmediğini, `/api/web/kapsam` ucunun ve PDF rapor
  künyesinin aynı katalogdan beslendiğini denetler. `MotorRaporZinciriTestleri`
  ayrıca uygunluk kaydındaki her motor modülünün bir uzman PDF üreticisine bağlı
  olduğunu (modül → `REPORT_KEYS` → `pdf_registry`) ve o üreticinin geçerli PDF
  yazdığını doğrular; "hesapladım ama belge yok" durumu kapıyı kırmızıya çevirir.
- **Katalog temizliği:** `backend/core/standart_katalogu.py` içinde çift
  kodlanmış (mojibake) üç kopya kayıt (`BEP Yönetmeliği`, `TS EN 806-1–5`,
  `TS EN 12056-1–5`) kaldırıldı; katalog 100 → **97 benzersiz kod**. Kapı testi
  artık mojibake işaretlerini ve yinelenen kodları yakalar.
- **Enerji motoru doğruluğu:** `dinamik_enerji.py` spin-up turu ayrıştırıldı —
  ertesi yılın ilk 20 günü yalnızca ısınma amaçlı koşar, yıllık muhasebeye
  girmez (`say` bayrağı + `ay = min(12, …) if say else 12`). Ocak tepe yükü ve
  aylık dağılım artık analitik çözümle ± %2 içinde.
- **TS 825 senkronu:** `backend/app/routers/sekme1.py` içindeki U motoru, bölge ×
  bileşen tipi sınırlarını rapor motoruyla **aynı** `u_referans.TS825_LIMITLER`
  tablosundan alır (`_TR_HARF_TABLOSU` + `_ts825_bilesen_anahtari`); yanıt
  `bolge` ve `limit_tipi` alanlarını da taşır. Bileşen anahtarı önceliği
  döşeme/taban > çatı/tavan olarak düzeltildi ("bodrum tavanı" her iki anahtarı
  da içeriyordu).
- **Doğrulama:** `python -m unittest discover -s tests\web -p "test_*.py"` →
  **299/299 OK** (2.12.2026); yayın kapısı tek başına
  `python -m unittest tests.web.test_release_gate -v` → 19/19 OK.

## 2 Aralık 2026 — üretim imajı: çalışma zamanı dizinleri `mek` adına

- **Belirti:** Temiz bir klondan derlenen konteyner açılışta
  `PermissionError: [Errno 13] Permission denied: '/app/backend/logs'` ile
  ölüyordu (exit 3). Yerelde fark edilmiyordu, çünkü o dizinler makinede zaten
  vardı ve imaja kopyalanıyordu.
- **Neden:** `backend/config.py` içe aktarılırken `backend/logs`,
  `backend/projeler` ve `backend/data` alt dizinlerini yaratır. Bu dizinler
  git'te izlenmiyor; `Dockerfile` yalnızca `/app/data` dizinini `mek`
  kullanıcısına veriyordu, `/app/backend` ise root'a aitti (uid 10001 yazamaz).
- **Düzeltme:** `Dockerfile` artık üç çalışma zamanı dizinini açıkça oluşturup
  `mek:mek` sahipliğine veriyor; **kod ağacı root'a ait ve salt-okunur kalıyor**.
  `.dockerignore` de yerel artefaktları (`backend/logs`, `backend/projeler`,
  `backend/data/vectordb`, `backend/data/projects`, `backend/data/ai`,
  `backend/veritabani.db`) ve imaja girmesi gerekmeyen `tests/`, `deploy/`,
  `.github/` dizinlerini dışarıda bırakıyor.
- **Doğrulama:** `git archive HEAD` ile üretilen temiz bağlamdan (yalnızca
  izlenen dosyalar) imaj derlendi: konteyner `healthy`, `/healthz` **200**,
  `/readyz` **200** (`backups.encryption.active=true`), kimliksiz `/` **401**.

## 2 Aralık 2026 — yayın katmanı: Caddy TLS + kimlik sınırı

- **Neden:** Uygulamanın kendi oturum katmanı yok; üretimde
  `X-Harezmi-Gateway` + `X-Harezmi-User` başlıkları zorunlu. Bu başlıkları
  üretecek bir katman olmadığı için `docker compose up` tek başına herkese
  **401** döndürüyordu.
- **Yeni dosyalar:** `deploy/Caddyfile` (TLS, `basic_auth`, başlık enjeksiyonu,
  `/healthz|/readyz|/api/health` muafiyeti), `deploy/compose.proxy.yml`
  (uygulamanın loopback bağlantısını koruyan override) ve `deploy/README.md`
  (DNS, kapılar, cron, geri alma, sorun giderme).
- **Doğrulama:** Caddy yapılandırması `caddy validate` ile geçerli; kimliksiz
  `/` **401**, doğru basic auth ile **200**, upstream `X-Harezmi-User` ve
  `X-Harezmi-Gateway` alıyor, `Authorization` uygulamaya taşınmıyor,
  kimliksiz `/healthz` **200**. Bu sözleşme `deploy/README.md` §9'da kayıtlı.
- **Kritik eşleşme:** `HAREZMI_BASIC_AUTH` kullanıcı adı `MEK_ADMIN_USERS` ile
  birebir aynı olmalı; aksi halde giriş çalışır ama `/admin` 403 döner.

## 2 Aralık 2026 — CI kırmızısı: hakediş PDF motoru (bağımlılık + yazı tipi)

- **Belirti:** İlk CI koşusunda `tests/web/test_hakedis.py` ve
  `tests/web/test_expert_reports.py` düştü; yanıt `X-Report-Engine` başlığı
  `hakedis:emlak-konut` yerine `canli:kesif` dönüyordu. Aynı davranış üretim
  imajında da geçerliydi: kullanıcıya Emlak Konut formatlı hakediş PDF'i yerine
  genel rapor veriliyordu.
- **Neden 1 — masaüstü veritabanı bağımlılığı:** `core/hakedis/calculations.py`
  modül düzeyinde `core.hakedis.database` içe aktarıyordu. O modül `passlib`
  ister ve import anında `backend/hakedis_data.db` dosyasını oluşturur. Web
  imajında `passlib` yoktur ve `/app/backend` salt-okunurdur; import düşünce
  köprü sessizce genel rapora geçiyordu. Model importu artık yalnızca
  `hesapla_fiziki_ilerleme()` içinde yapılır.
- **Neden 2 — yazı tipi:** `core/hakedis/pdf_generator.py` fontları yalnızca
  `C:\Windows\Fonts\arial*.ttf` üzerinden kaydediyordu. Linux'ta hiç font
  kaydedilmediği için ReportLab `can't map family/bold/italic for arial-bold`
  hatası veriyordu. Font artık Arial → DejaVu Sans → macOS Arial sırasıyla
  çözülür ve `registerFontFamily` ile aile eşlemesi kurulur.
- **Altyapı:** `Dockerfile` ve CI, `fonts-dejavu-core` paketini kurar (imajda
  hiç font yoktu). `fonts-dejavu-core` olmadan Türkçe glifler eksik kalır.
- **Test:** `tests/web/test_hakedis.py::test_06...` passlib engellenmiş ve
  salt-okunur dizinde PDF motorunun yüklendiğini doğrular; paket **236/236 OK**
  (Linux konteynerinde de doğrulandı).

## 1 Aralık 2026 — şifreli yedekler (AES-256-GCM, fail-closed)

- **Neden:** Yedekler `bim_models.original` içindeki tam IFC/glTF dosyalarını,
  `projects.data` içindeki ses profillerini ve serbest metni taşır. Offsite
  disk/NAS'a düz metin çıkmasın diye yedekler tek dosyalık bir zarfla şifrelenir:
  `HZBAK1` başlığı + scrypt ile türetilmiş AES-256-GCM anahtarı; başlık AAD
  olduğu için yanlış parola ve kurcalanmış dosya sessizce geçmez.
- **Politika:** `HAREZMI_BACKUP_ENCRYPTION=off|preferred|required` (varsayılan
  `off`). `required` iken parola/kütüphane yoksa düz metin yedek **bırakılmaz**:
  yarım yedek silinir, `POST /api/web/admin/backups` **503** döner, `/readyz`
  `degraded`, preflight `error` verir. `preferred` düz metin bırakır ama durumu
  `skipped` olarak raporlar.
- **Parola:** `HAREZMI_BACKUP_PASSPHRASE` (en az 16 karakter; `REPLACE`,
  `CHANGE_ME` gibi örnek değerler reddedilir). Yedek dosyalarının yanında
  saklanmaz; kaybı yedeklerin açılamaması demektir.
- **Şifreleme sonrası:** diskte yalnızca `web_projects-*.sqlite3.enc` + `.sha256`
  kalır, offsite kopya da şifreli metindir. `--verify` ve `--restore` şifreli
  yedeği kendisi çözer (geçici düz metin iş bitince silinir);
  `--decrypt <dosya> --out <dosya>` yalnızca inceleme/kurtarma içindir.
- **Kapılar:** preflight `backup_encryption` kontrolü (`--strict` uyarıları hata
  sayar), `/readyz` ve `python -m backend.app.drill` aynı durumu raporlar; CI hem
  `required` senaryosunu hem "zorunlu ama parolasız" negatif senaryosunu çalıştırır.
- **Testler:** `tests/web/test_backup_crypto.py` — 15 test (zarf turu, yanlış
  parola, kurcalama, politika matrisi, düz metin sızıntısı, offsite, CLI).

## 1 Aralık 2026 — üretim erişim tatbikatı (fail-closed)

- **Yeni komut:** `python -m backend.app.drill` uygulamayı üretim modunda gerçek
  bir `uvicorn` süreci olarak başlatır ve kimlik kapısını yerinde sınar: gateway
  sırrı yok/yanlışsa **401**, oturum başlığı yoksa **401**, onaysız kullanıcı
  **403** `pilot_access_required`, pilot kullanıcı yönetici ucunda **403**,
  yönetici **200**, statik dosyalar da **401**, imzasız/sahte imzalı ödeme
  webhook'u **401**, geçerli imza bilinmeyen planda **422** (hak vermez);
  güvenlik başlıkları ve hız sınırı sayaçları yanıtta. 18 kontrol, ~4 saniye;
  `--json` makine tarafından okunur çıktı verir, çıkış kodu 0/1.
- **Çalışan kurulumu denetleme:** `--base-url https://buildmepai.com` verildiğinde
  süreç başlatmaz ve hiçbir şey yazmaz (sırlar ortamdan okunur). Bu mod yayın
  sonrası duman testi ve olay müdahalesi içindir.
- **CI:** `Yayın ön denetimi` işi `preflight --strict` sonrasında tatbikatı da
  çalıştırır ve `drill.json` içinde gerekli kontrol kimliklerini doğrular.
- **Testler:** `tests/web/test_drill.py` — 8 test (tek sunucu örneği üzerinde kapı
  sınırları, dış modda sır eksikliği, erişilemeyen sunucu, CLI JSON/çıkış kodu);
  toplam paket **236/236 OK**.


- **Metraj (DXF/IFC):** `POST /api/web/takeoff/dxf` ve
  `POST /api/web/takeoff/ifc` kaynak dosyadan miktar özeti çıkarır
  (`/sekme16` paneli, CSV dışa aktarma ve rapor). DXF birimi `$INSUNITS`'ten
  okunur; tanımsızsa birim uydurulmaz, kullanıcı açıkça seçer. LINE/ARC/CIRCLE/
  LWPOLYLINE ve dönüştürülebilen iç içe INSERT ölçülür; ölçülemeyen nesneler
  (`BLOCK_TRANSFORM`, `BULGED_AREA`, diğer türler) sessizce atlanmaz —
  `uyarilar`/`eksik_nesneler` altında raporlanır ve `tam_geometri=false` olur.
  IFC'te yalnızca açıkça seçilen ve SI birimine dönüştürülmüş miktarlar alınır;
  aynı elemanda net/brüt gibi iki aynı boyut toplanamaz. Sonuç taslaktır
  (`consume_quota=False`); rapor hakkı yalnızca mevcut rapor ucundan tüketilir ve
  çıktı "gerçek imalat, fiyat veya uygunluk onayı değildir" kapsam notunu taşır.
- **Doğrulanmış havuz dozu:** `havuz-dogrulanmis-doz` modülü ürün adı, analiz ve
  etiket referansı ile `doz_dogrulandi` onayı olmadan pozitif doz kabul etmez;
  pH farkından asit dozu türetmez. Kütle → ürün → hacim → pompa/stok zinciri
  adım adım döner. Cihaz modu (`calisma_modu='cihaz'`) bağlantı bekleyen yer
  tutucudur: sensör okumaz, komut göndermez (`etkin=false`,
  `gonderilen_komut=0`).
- **Kalıcı güvenlik kilidi:** eski pH reçetesi motoru
  (`havuz_motoru-havuz_kimyasal_hesapla`) artık moddan ve pilot listesinden
  bağımsız olarak herkese 403 `engineering_validation_pending` döner; havuz proje
  akışında `kimyasal` aşaması seçilirse aynı kilit uygulanır.
- **Proje aşamaları:** havuz/yangın proje uçları boş projeyi 422 ile reddeder ve
  içe aktarılan eski `*_sonuc` alanları temizlenir; devre dışı bırakılan aşamanın
  eski sonucu döndürülmez.
- **Birim/URI düzeltmeleri:** AHU ısı geri kazanım kapasitesinde ikinci kez
  uygulanan `/3600` kaldırıldı (kcal/h → W dönüşümü `KCALH_TO_W` içindedir);
  yedek doğrulama ve geri yükleme SQLite URI'si `Path.as_uri()` ile kuruldu, böylece
  boşluk/`#`/`%`/Türkçe karakter içeren yedek yolları da açılıyor.
- **Testler:** `tests/web/test_full_workflows.py` — 11 test; toplam paket
  **235/235 OK**.

## 1 Aralık 2026 — tarayıcı E2E doğrulaması

- **Playwright ilk kez yerelde çalıştırıldı:** `tests/e2e` Chromium 1.55 ile
  **2/2 geçti** (pano, modül arama, `/sekme17` asistan panosu, PDF/DXF dosya
  seçicileri, skip-link odağı). Sunucu `uvicorn` + `HAREZMI_MODE=local`.
- **Gerçek hata düzeltildi:** `/sekme7` gibi sayfalarda iki `id="workspace"`
  vardı (`<main>` ve iç yerleşim kabı); skip-link hedefi ve JS yerleşimi
  belirsizleşiyordu. İç kap `workspace-placeholder` sınıfına çevrildi;
  `test_accessibility.py` artık şablonlarda tek `id="workspace"` olduğunu doğrular.
- **E2E seçicileri daraltıldı:** `/sekme15` hem DXF hem karşılaştırma PDF'i
  sunduğu için `input[type=file][accept=".dxf,.dwg"]` kullanılır.
- **Yedekten geri yükleme tatbikatı:** `storage.restore_backup` ve
  `python -m backend.app.backup --restore <dosya>` eklendi. Yedek önce
  checksum + SQLite bütünlüğüyle doğrulanır, mevcut veritabanı
  `web_projects-pre-restore-*` olarak saklanır, kopya yeniden denetlenip atomik
  yerleştirilir; bozuk/eksik yedek canlı veriye dokunmaz. 4 yeni test:
  tur tamamlama + güvenlik kopyası, bozuk yedek reddi, eksik dosya, CLI çıkış kodları.
- **Doğrulama:** `unittest` **188/188 OK**; Playwright **2/2**; tasarım DOM
  **12/12**; yük dumanı 80 istek/0 hata. Uzak CI hâlâ `origin` tanımlanmasını bekler.

## 1 Aralık 2026 — yayın operasyon kılavuzu, lisans ve ön denetim

- **Yayın ön denetimi:** `python -m backend.app.preflight` ortam değişkenlerini
  (mod, gateway sırrı, yönetici/pilot listeleri, ödeme ve KVKK alanları, log ve
  hız sınırı), veritabanı bütünlüğünü ve yedek dizinlerinin yazılabilirliğini
  denetler. `--strict` uyarıları da hata sayar (yayın kapısı), `--json` makine
  tarafından okunur çıktı verir; kalıcı veri yazmaz. 11 yeni test:
  `tests/web/test_preflight.py` (offsite dizini yerelle aynı olamaz, takılı
  olmayan bağlama noktası hata sayılır, bozuk/eksik veritabanı ayrımı, örnek sır
  reddi, CLI çıkış kodları).
- **Lisans:** `LICENSE` eklendi — tescilli/ticari ("tüm hakları saklıdır").
  Kopyalama, dağıtım, değiştirme ve rekabet amaçlı kullanım yasak; üçüncü taraf
  bileşenler kendi lisanslarında kalır. Hukuki inceleme önerilir.
- **Operasyon kılavuzu:** `YAYIN_OPERASYON.md` — ortam ve sır üretimi, preflight
  kapısı, DNS/TLS/gateway tatbikatı, cron yedekleme + offsite bağlama, aylık
  geri yükleme tatbikatı kaydı, ödeme webhook sözleşmesi, KVKK işletimi, izleme
  alarmları, geri alma ve işaretlenebilir yayın kontrol listesi.
- **CI kapısı:** `.github/workflows/ci.yml` dördüncü iş olarak `preflight
  --strict` çalıştırır (fixture üretim ortamı); boş gateway sırrının ve takılı
  olmayan offsite dizinin hata verdiğini, preflight'ın bağlama noktasını
  oluşturmadığını da doğrular.
- **Doğrulama:** `unittest` **235/235 OK**; `preflight` yerel ortamda beklenen
  hataları (gateway sırrı ve KVKK adresi boş) raporluyor; Playwright 2/2.


## 30 Kasım 2026 — marka, alan adı ve ücretsiz erişim

- **Marka:** Eski çalışma adı arayüzden, raporlardan ve belgelerden tamamen kaldırıldı.
  Site adı **Harezmi MEP**; tarayıcı başlığı “Harezmi MEP · Mekanik · Elektrik · Tesisat”, yönetici
  paneli “Harezmi MEP · Yönetici Paneli”, üst çubuk rozeti “HAREZMİ MEP”. Rapor
  üstbilgileri, PDF meta verisi ve masaüstü yapılandırması da aynı adı kullanır.
- **Alan adı:** `buildmepai.com` (`www` köke yönlenir); TLS ters proxyde, oturum
  doğrulama gateway katmanında sonlandırılır (bkz. “Alan adı ve TLS”).
- **Resmî ama ücretsiz başlangıç:** `free` planı her zaman vardır (0 TL, varsayılan
  sekme başına ayda 3 rapor) ve panelden silinemez. Ücretli planlar isteğe bağlıdır;
  fiyat/limitler `/admin` → "Erişim ve planlar" kartından değiştirilir ve **anında**
  siteye yansır (yeniden dağıtım gerekmez). Vitrin ucu: `GET /api/web/plans`
  (pilot onayı istemez, gateway oturumu ister).
- **Erişim modu:** `pilot` (yalnızca onaylı kullanıcılar, varsayılan) veya `open`
  (oturum açan herkes ücretsiz planla girer). Panelden `PUT /api/web/admin/access`,
  ortam geri dönüşü `HAREZMI_ACCESS_MODE=open|pilot`.
- **Mutlak yönetici girişi:** `MEK_ADMIN_USERS` kimlikleri pilot onayı, modül listesi,
  rapor hakkı, AI/OCR kotası, hız sınırı ve kullanıcı kısıtlarından muaftır; tam
  katalog görür. Mühendislik güvenlik kilidi (havuz kimyasal motoru) herkes için
  geçerli kalır.
- **Kullanıcı kısıtlama:** `PUT /api/web/admin/users/{id}/restriction` →
  `limited` (yeni rapor 402, AI/OCR 429) veya `suspended` (tüm API 403
  `account_suspended`; hesap ve fiyat vitrini açık kalır). İsteğe bağlı bitiş
  tarihi, kendi hesabını/yöneticiyi koruma (422) ve `admin_audit` kaydı vardır.
- **Doğrulama:** `python -m unittest discover -s tests\web -p "test_*.py"` →
  **188/188 OK** (10 test `test_platform_access.py`, 5 test `test_branding.py`,
  4 test `test_backup_restore.py`, `test_accessibility.py` tek `id="workspace"`
  denetimi dahil); `compileall` temiz.
  Playwright 2/2, yük dumanı 80 istek/0 hata (83 rps), tasarım DOM testleri
  12/12 geçti. Ayrıntı: `YAYIN_DEGERLENDIRME.md` §8.3. Sürüm kontrolü §8.2'de kuruldu; LICENSE,
  alan adı satın alma/DNS, TLS + oturum gateway kurulumu, uzak CI ve ödeme adaptörü
  hâlâ sahibinin kararını bekliyor (alan adı `buildmepai.com` olarak belirlendi).

## 30 Kasım 2026 — toparlama

- **Sürüm kontrolü:** depo `main` dalında kuruldu, ilk commit atıldı (299 dosya, ~5,9 MB).
  Uzak depo (`origin`) henüz tanımlı değil; ekip paylaşımı için sıradaki adım odur.
  Windows'ta `core.autocrlf=true` kullanılıyor, depo kimliği yereldir.
- **Sürüm dışı bırakılanlar:** çalışma zamanı verisi (`/data/`, `*.sqlite3`, `*.db`),
  regresyonun ürettiği `tests/web/*_preview.png` dosyaları, `tests/web/tmp*/` geçici
  veritabanları, kod tarafından okunmayan `backend/data/ai/speaker_model/` (~85 MB) ve
  `backend/data/ai/*.npy` ses izi artığı (gerçek profiller proje verisinde `ses_profili`
  anahtarında tutulur, repoda değil).
- **Doğrulama:** `python -m unittest discover -s tests\web -p "test_*.py"` → **168/168 OK**;
  `python -m compileall -q backend tests` temiz. Çalışma ağacı 309 dosya, 221 Python
  dosyası, 60.930 Python satırı.
- **Temizlik:** dünkü koşudan kalan `tests/web/tmpeo50o4kd` geçici SQLite klasörü ve elle
  inceleme PNG'leri kaldırıldı; `proje_agaci.txt` yeniden üretildi (bayat
  `full_regression.log` / `revision_test_results.json` kayıtları gitti).
  `agac_olustur.py` artık çıktıyı önce dosyaya yazıyor ve stdout'u UTF-8'e sabitliyor;
  cp1254 konsolunda emoji yüzünden düşmüyor.
- **Açık kalan yayın kalemleri:** LICENSE seçimi, `buildmepai.com` için TLS
  sertifikası ve ters proxy kurulumu, offsite yedek deposu (NAS/rclone) kurulumu,
  ödeme sağlayıcı adaptörü. Ayrıntılı liste `YAYIN_DEGERLENDIRME.md` §8.2'de.


## 27 Kasım 2026 — yayın güvenilirliği

- Temiz kurulum yedeği başlangıç işlemi commit edildikten sonra alınır.
- Hesap/BIM/ajan/toplu hesap ve içe aktarma taslakları aylık rapor hakkı tüketmez. Başarıyla hazırlanan PDF/Excel/PPTX çıktısı için atomik rapor rezervasyonu yapılır. Konsolide çıktıda yer alan hesapların hakları birlikte denetlenir. Aynı rapor arşivden yeniden indirilebilir; sonuç silmek tüketimi geri açmaz.
- Menfez katalogları ContextVar ile işlem bağlamında ayrılır; ortak ürün sözlüğü değiştirilmez. Debi/NR koşullarını sağlamayan ürüne geri dönüş kaldırılmıştır.
- Eski havuz kimyasal reçete motoru üretimde bağımsız doğrulama bekler. Genel pilotun doğrulanmış ürün doz dönüşümü ayrı bir ön hesaptır.
- Yerel çalışma kopyasının taşınabilir kaynağı Sites deposundaki `python-service/` altında sürümlenir; kökteki Worker dosyaları public siteyi çalıştırır. Python servisi Sites Worker içinde çalışmaz. Sunucu hesabı, kalıcı veri alanı ve gateway kurulumu ayrıca gereklidir.
- Masaüstü tanıtımı public sitede `/masaustu` yolundadır. Bir kurulum paketi veya birleşik lisans vaadi verilmez.
- Testler Windows'taki mevcut Python ortamında çalıştırıldı. Docker bu makinede bulunmadığından Linux/container kurulumuna onay verilmedi. CI tanımı eklendi; uzak CI çalıştırması henüz doğrulanmadı.

## 29 Kasım 2026 — yayın sertleştirme

- **Güvenlik başlıkları ve TLS:** Tüm yanıtlar (429/5xx dahil) `X-Content-Type-Options`,
  `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` ve CSP alır. İstek
  `X-Forwarded-Proto: https` taşıyorsa `Strict-Transport-Security` eklenir; uç nokta
  daha sıkı bir değer verdiyse varsayılan onu ezmez. HSTS yalnızca TLS sonlandıran
  ters proxy arkasında ve `FORWARDED_ALLOW_IPS` doğru yapılandırıldığında çalışır.
- **Hız sınırı:** `/api/*` için süreç içi kayan pencere; kategoriye göre ayrı
  limitler (`RULES`) ve `Retry-After` başlıklı 429. Üretimde varsayılan açık;
  `HAREZMI_RATE_LIMIT=true|false`, `HAREZMI_RATE_LIMIT_PER_MINUTE`,
  `HAREZMI_RATE_LIMIT_WINDOW_SECONDS` ile ayarlanır. Çok işçili kurulumda her
  işçi kendi sayacını tutar; kesin dağıtık limit için Redis/DB katmanı gerekir.
- **Aylık AI/OCR kotası:** `ai`, `agent`, `ocr`, `vision`, `voice` türleri için
  `ai_usage` tablosunda kullanıcı/ay bazlı atomik tüketim; aşımda 429. Varsayılanlar
  500/300/100/100/50, `HAREZMI_<TÜR>_MONTHLY_LIMIT` ile değiştirilir; `0` sınırsız.
- **Yükleme doğrulaması:** Dosya uçları boyut sınırına ek olarak uzantı ve ilk
  bayt (magic byte) eşleşmesini denetler; içerik türü uyuşmazsa 422 döner.
- **Yedekleme ve offsite:** Yedek önce geçici dosyaya yazılıp atomik taşınır,
  yanına `*.sha256` bütünlük dosyası konur. `HAREZMI_BACKUP_OFFSITE_DIR` verilirse
  kopya geçici dosya üzerinden atomik alınır ve hedefte yeniden hesaplanan
  SHA-256 ile doğrulanır (uyuşmazlıkta önceki sağlam kopya korunur);
  `HAREZMI_BACKUP_KEEP_DAYS` ile hem yerel hem offsite eski yedekler budanır.
  `/readyz` veritabanı erişimini ve son yedeğin yaşını/offsite durumunu raporlar;
  yedek yoksa, 48 saatten eskiyse veya tanımlı offsite kopyası eksik/bayatsa
  `status=degraded` döner (DB yoksa 503). İçerik bütünlüğü için yönetici
  `GET /api/web/admin/backups?verify=true` kullanılır.
  Yönetici uçları: `GET/POST /api/web/admin/backups`.
- **Yedek şifreleme:** `HAREZMI_BACKUP_ENCRYPTION=required` iken yedek dosyası
  yazıldıktan hemen sonra AES-256-GCM ile şifrelenir (`*.sqlite3.enc`), düz metin
  ve sidecar'ı silinir; offsite'e de şifreli metin gider. Parola
  `HAREZMI_BACKUP_PASSPHRASE` (≥16 karakter) ortamdan okunur, dosyaya yazılmaz.
  Parola/kütüphane eksikse yedek **oluşturulmaz** (fail-closed); `preferred`
  politikasında düz metin kalır ve durum `skipped` olarak raporlanır. Ayrıntı ve
  parola saklama kuralları `YAYIN_OPERASYON.md` §5.1'dedir.
- **Yedekten geri yükleme:** `python -m backend.app.backup --verify <dosya>` ile
  checksum + SQLite bütünlüğü doğrulanır; argümansız `--verify` son yedekleri
  topluca denetler ve **bozuk/açılamayan yedek varsa çıkış kodu 1** döner (cron
  bu kodu alarm saymalıdır). `--restore <dosya>` canlı veritabanını
  değiştirir. Araç önce mevcut veritabanını `web_projects-pre-restore-*` olarak
  yedekler, kopyayı yeniden bütünlük kontrolünden geçirir, atomik olarak yerleştirir
  ve eski WAL/SHM artıklarını siler. Bozuk/eksik yedek canlı veriye dokunmadan
  reddedilir. Uygulama durdurulmuşken çalıştırın; tatbikat
  `tests/web/test_backup_restore.py` ile otomatikleştirildi. Cron, offsite bağlama
  ve aylık tatbikat kaydı `YAYIN_OPERASYON.md` §5–§6'dadır.
- **İmzalı ödeme webhook'u:** `POST /api/web/payments/webhook`;
  `X-Harezmi-Payment-Timestamp` + `X-Harezmi-Payment-Signature: sha256=HMAC(secret, timestamp + "." + raw_body)`.
  Zaman aşımı varsayılan 300 sn, TRY dışı ve bilinmeyen olay reddedilir. Tutar/plan
  `commercial.activate_verified_payment` içinde yeniden doğrulanır; aynı `event_id`
  ikinci kez abonelik üretmez. `HAREZMI_PAYMENT_SECRET` yoksa uç 503 döner.
- **KVKK:** `GET /api/web/privacy` sorumlu/iletişim/saklama özetini, `GET /api/web/quota`
  kota durumunu döndürür. `DELETE /api/web/account` iki aşamalı onay ister
  (`X-Harezmi-Confirm: DELETE-MY-DATA`) ve kullanıcının projelerini, ses profilini,
  kullanım/yetki kayıtlarını siler. Yasal muhasebe kaydı olarak yalnızca
  `payment_events` (olay kimliği + kullanıcı kimliği) tutulur. Ses profili için
  `HAREZMI_VOICE_CONSENT_REQUIRED` (üretimde varsayılan açık) ve
  `HAREZMI_VOICE_RETENTION_DAYS` uygulanır.
- **Gözlemlenebilirlik:** `HAREZMI_LOG_DIR` altında döndürmeli erişim/uygulama
  günlükleri (`HAREZMI_LOG_LEVEL`, `HAREZMI_LOG_MAX_BYTES`, `HAREZMI_LOG_BACKUP_COUNT`),
  istek kimliği (`X-Request-ID`) ve süreç içi metrikler. Yönetici `GET /api/web/admin/metrics`
  ve `/api/health` bu özeti döndürür. Gövde, parola veya dosya içeriği loglanmaz.
- **Dağıtım:** Docker konteyneri root olmayan `mek` kullanıcısıyla çalışır,
  `HEALTHCHECK` `/healthz` çağırır. `.github/workflows/ci.yml` Python regresyon,
  Node tasarım ve Playwright duman işlerini çalıştırır. TLS için ters proxy
  (Caddy/nginx) kullanın; uygulama sertifikayı kendisi sonlandırmaz.
- Yeni regresyon testleri: `tests/web/test_release_hardening.py` (14 test) başlık/HSTS,
  kimlik doğrulanmadan kullanıcı başlığına güvenmeyen hız sınırı, 429 + `Retry-After`,
  gizli ayrıntı sızdırmayan 500, magic byte, kota, yedek checksum/offsite/verify,
  offsite checksum uyuşmazlığı, aynı dizin reddi, yerel+offsite budama, eksik offsite uyarısı, imzalı
  webhook idempotency, hatalı imza/tutar, KVKK silme, `/privacy`, `/quota`, `/readyz`.

## Çalıştırma

Proje klasöründe:

```powershell
.\venv\Scripts\python.exe run_app.py
```

`run_app.py` aynı dizindeki `.env` dosyasını yükler (var olan ortam değişkenlerini
ezmez; `python-dotenv` bağımlılığı yoktur). Böylece `HAREZMI_MODE`,
`HAREZMI_BACKUP_ENCRYPTION` ve `HAREZMI_BACKUP_PASSPHRASE` gibi ayarlar yerel
çalıştırmada da geçerlidir. `.env` yoksa uygulama yine açılır (yerel mod).

Tarayıcı: http://127.0.0.1:8000/

Kurulum yeniden yapılacaksa `venv\Scripts\python.exe -m pip install -r requirements-web.txt` kullanın.

### Alan adı ve TLS

Yayın adresi **`https://buildmepai.com`** olarak seçildi; `www.buildmepai.com`
kalıcı yönlendirme ile aynı hosta bağlanır. Üretim iki katmanlıdır, yalnızca TLS
proxy'si yeterli değildir:

1. **Oturum/gateway katmanı:** Kullanıcı oturumunu doğrular ve uygulamaya giden her
   isteğe `X-Harezmi-Gateway: <HAREZMI_GATEWAY_SECRET>` ve
   `X-Harezmi-User: <platform kullanıcı kimliği>` başlıklarını ekler. Başlıklar eksikse
   veya sır eşleşmezse uygulama **401** döner (fail-closed). Bu nedenle uygulama portu
   doğrudan internete açılmaz.
2. **TLS ters proxy:** Sertifikayı sonlandırır, gateway'i ve arkasındaki uygulamayı
   yayınlar. Uygulama `HAREZMI_MODE=production` ve dolu `MEK_ADMIN_USERS` ile
   `127.0.0.1:8000` üzerinde dinler; `Strict-Transport-Security` başlığı proxy
   katmanında yönetilir.

Örnek Caddy (8080 oturum/gateway katmanı, 8000 uygulama):

```caddy
www.buildmepai.com {
    redir https://buildmepai.com{uri} permanent
}
buildmepai.com {
    encode zstd gzip
    reverse_proxy 127.0.0.1:8080
}
```

nginx kullanıyorsanız yükleme sınırını uygulamanın 25 MB sınırının üstünde tutun
(`client_max_body_size 32m;`), PDF/rapor uçları için `proxy_read_timeout 300s;`
verin ve `proxy_set_header X-Forwarded-Proto $scheme;` ile şema bilgisini koruyun.
`www.buildmepai.com` için DNS'te A/CNAME kaydı tanımlayın; sertifika iki adı da kapsamalıdır.

### Docker (pilot)

Yayın öncesi kapı: `python -m backend.app.preflight --strict` çıkış kodu `0`
olmalı, ardından `python -m backend.app.drill` fail-closed erişim tatbikatını
geçmelidir (18 kontrol); adım adım operasyon (ortam, DNS/TLS/gateway, cron
yedekleme, tatbikat, izleme, rollback) `YAYIN_OPERASYON.md` içindedir.

`compose.pilot.yml` imajı derler, `mek` adlı root olmayan kullanıcıyla çalıştırır
ve portu yalnızca `127.0.0.1:8000` üzerinde açar. Önce üretim ortam dosyasını
kopyalayıp en az `HAREZMI_GATEWAY_SECRET`, `MEK_PILOT_USERS`, `MEK_ADMIN_USERS`
ve istenirse `HAREZMI_PAYMENT_SECRET` değerlerini doldurun:

```powershell
Copy-Item .env.production.example .env.production
docker compose -f compose.pilot.yml up -d --build
docker compose -f compose.pilot.yml ps
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/healthz
```

`/app/data` adlandırılmış `mek_data` volume'ünde tutulur. Offsite yedek için
`HAREZMI_BACKUP_OFFSITE_DIR` tanımlayacaksanız bu yolu ayrı bir disk/volume olarak
`mek` servisine bağlayın; aynı dizini yerel yedek dizini olarak vermeyin. TLS'i
Caddy/nginx gibi bir ters proxy sonlandırmalıdır. Docker bu geliştirme makinesinde
kurulu olmadığı için imaj derlemesi burada denenmedi; CI ve hedef sunucuda
`docker compose ... build` sonucunu doğrulayın.

## Bu revizyonda düzeltilenler

- Isı kaybı: geometri, net alan, fuga, yön/kat/işletme zamları, ısı köprüsü, zemin, komşu, doğal ve mekanik havalandırma, satır bazlı ΔT ve ara hesaplar.
- Isı kazancı: 24 saatlik CTS/RTS; duvar, güneş ve iç yük serileri; üfleme, karışım entalpisi, duyulur/gizli serpantin hesabı ve psikrometrik noktalar.
- Kazan, radyatör, ısı pompası, eşanjör, radyatör bağlantısı, akümülasyon ve boyler: masaüstünün hesap blokları Qt bağımlılığından ayrılarak aktarıldı; gerçek işlem adımları korunur.
- Genleşme: sabit katsayı yerine masaüstü sıcaklık/antifriz tablosu ve interpolasyonu; ön su hacmi, basınç faktörü ve katalog seçimi.
- Isıtma borusu: akışkan özellikleri, debi, otomatik/manuel DN, Reynolds, Haaland, armatür ζ, cihaz kayıpları ve pompa basıncı. Seri güzergâh / paralel devre ayrımı yapılabilir.
- Mahal havalandırması: masaüstü mahal kataloğuna göre kişi + alan taze hava, egzoz ve duman hesabı.
- U hesabı doğrudan masaüstü `UValueCalculator` / `CondensationAnalyzer` motorlarına bağlandı. Katman dirençleri, toplam R, köprü katkısı ve Sd gösterilir. Glaser ekseni sayısal ısıl dirençtir.
- Sonuç ekranı dört görünüm içerir: Sonuç Tablosu, Hesap Aşamaları, Grafik ve Şemalar, Teknik Rapor.
- VRF borulama/kablolama ve AHU hücre çizimleri masaüstündeki çizim motorlarından üretilir. Psikrometrik noktalar, yük/kayıp grafikleri ve genleşme/baca/radyatör şemaları eklendi.
- Kanal bölümleri için dal bağlantı şeması ve kotları gösteren şematik 3B görünüm eklendi; bu görünüm ölçekli CAD uygulama çizimi değildir.
- Etkileşimli 3B kanal ağı (Three.js): kayıtlı X/Y/Z koordinatlarıyla döndürme/yakınlaştırma, hız–basınç–ses ölçütüne göre renklendirme, bölüm etiketleri, akış parçacığı animasyonu ve tıklanabilir bölüm ayrıntısı. Kanal düzenleyicisinde hesap öncesi “3B önizleme” aynı görüntüleyiciyi kullanır; basınç/ses alanları hesap sonrası dolar. Gövde kalınlığı okunabilirlik için görsel olarak abartılır; ölçü etiketlerdeki kesit değerleridir.
- Akış dinamiği panosu: sistem karakteristiği, yaklaşık fan karakteristiği ve eğri kesişimi; bölüm bazlı hız/debi dağılımı; kritik hat boyunca birikimli basınç kaybı. Fan eğrisi yaklaşık gösterimdir, üretici kataloğu yerine geçmez.
- 8760 saatlik enerji profilinde aylık ısıtma/soğutma bar grafiği ve aylık tablo birlikte sunulur.
- Grafikleri PNG, hesapları grafiklerle birlikte PDF olarak indirme; şemalarda yakınlaştırma. Kanal 3B sahnesi ve akış dinamiği verisi `/api/web/scene/{id}` uç noktasından üretilir; veri yalnızca kayıtlı hesaptan türetilir.
- U kütüphanesi → mahal hesabı; mahal yükleri → cihaz seçimi/AHU; boru basınç kaybı → sirkülasyon pompası veri bağlantıları.
- Masaüstü proje JSON'undan künye, mahaller, geometri, yapı katmanları ve U kütüphanesi eşlenir. Isı kaybı/kazancı ekranında proje mahali seçilerek girdiler yüklenebilir; özgün dosya da korunur.
- U ekranının JavaScript bağımlılıkları sabit sürümlerle yerel dosyaya alındı; CDN bağlantısı gerekmez.
- AHU görsel düzenleyicisi: hücre ekleme/silme, sürükleyerek sıralama, özellik düzenleme ve geri al/yinele.
- Kanal görsel düzenleyicisi: dal ekleme, düğümleri fare/klavye ile taşıma, X/Y/Z kotları, isteğe bağlı koordinattan uzunluk hesabı ve döngü denetimi.
- VRF görsel düzenleyicisi: blok/kat/mahal ağacı; kat ve mahal ekleme, mahal veya grubu başka üst gruba taşıma. Yeni “VRF kat / blok tasarımı” hesabı aynı hiyerarşiyi seçim, refnet, boru, şarj, kapasite, enerji, ses ve yağ dönüşü motorlarında kullanır.
- Tasarımlar hesap yapılmadan da projeye kaydedilebilir; JSON dışa aktarımında korunur. Eşzamanlı kayıtta revizyon çakışması denetlenir. Tasarım değiştiğinde eski hesap açıkça işaretlenir.
- EKB / TS 825: Proje Künyesi ve Enerji Simülasyonu sekmelerinde proje künyesi + U kütüphanesinden yıllık enerji ihtiyacı ve A–F sınıfı hesaplanır; sonuç projeye kaydedilir. Eksik U kategorileri varsayılanla hesaplanır ve arayüzde bildirilir.
- Menfez kataloğu: Excel/CSV ile firma ürünleri proje bazında yüklenir, `hava-menfez_sec` şemasındaki firma listesine eklenir ve hesap motoruna aktarılır. Kullanıcı kataloğu proje JSON'unda saklanır.
- Peyzaj hidroforu: `peyzaj_dogrulama` denetim kuralları (hat hızı, basınç sapması, infiltrasyon, eğim, geri akış, damla regülatörü, statik basınç, kot farkı, depo hacmi) hesap sonucuna `dogrulama` olarak eklenir.
- Hakediş: Excel içe aktarma (web şablonu ve masaüstü `Is_Kalemleri` ağacı), şablon indirme, dönem geçmişi ve proje bazlı iş kalemi kütüphanesi eklendi. Dönemler `hakedis_donemleri`, kütüphane `hakedis_kalem_kutuphanesi` olarak projede saklanır.
- Isı kaybı/kazancı hesapları başarılı olduğunda mahal girdileri proje mahal listesine (`isi_kaybi_girdisi` / `isi_kazanci_girdisi`) otomatik yazılır; kapalı/yeniden açılan oturumda mahal seçimi korunur.
- Yönetici paneli (`/admin`): modül bazlı pilot erişimi, kullanıcı onayı ve denetim kaydı. Üretimde `MEK_ADMIN_USERS` boşsa panel kapalıdır (fail-closed). Yerelde liste boşken yalnızca aynı makineden (`127.0.0.1`/`::1`) girilir; uzak istemciler 403 alır ve panel yanıtları `Cache-Control: no-store`, `X-Frame-Options: DENY` başlıklarıyla döner. `user_roles` tablosundaki `admin` etiketi tek başına panel açmaz; yetki daima `MEK_ADMIN_USERS` listesinden gelir. Aynı kural `project/backup` yedeği ve tüm `/api/web/admin/*` uçları için geçerlidir. Yerel modda loopback izni `request.client.host` üzerinden verilir; sunucuyu ters proxy veya tünel (ngrok vb.) arkasına alırsanız bu izin yanlış pozitif üretir, yani yerel modu internete açmayın: üretimde `HAREZMI_MODE=production` + dolu `MEK_ADMIN_USERS` kullanın.
- Abonelik yönetimi: `/api/web/account` plan, aylık sekme kotası ve kullanımı döndürür. `/admin` panelinden yalnızca yönetici elle plan atar veya kaldırır (`PUT`/`DELETE /api/web/admin/users/{id}/subscription`); işlem denetim kaydına yazılır. Elle atama `paid_members` ve `payment_events` kaydı üretmez, yani ödeme kanıtı yerine geçmez. Sağlayıcı entegrasyonu `POST /api/web/payments/webhook` üzerinden imza, zaman damgası, para birimi ve tutar doğrulamasından sonra `commercial.activate_verified_payment` çağırır; `HAREZMI_PAYMENT_SECRET` tanımlı değilse ödeme ucu kapalıdır (503). Aynı `event_id` idempotenttir.
- Hesap ajanı: modül/araç seçen, projede kayıtlı tasarım veya doğrulanmış örnekle hesabı çalıştırıp sonucu kaydeden `/api/web/assistant/agent` uç noktası ve arayüz paneli. Ollama yoksa kural tabanlı planlayıcı çalışır.

## Proje yaşam döngüsü tamamlamaları

- PDF denetimi artık yalnızca sayfa sayısı/metin göstermez: U değeri ve mahal
  tablolarını çıkarır, TS 825 / ASHRAE limitleriyle karşılaştırır ve seçilen
  bileşen/mahalleri proje U kütüphanesine ve mahal listesine aktarır
  (`/api/web/inspect/pdf`, `/api/web/inspect/pdf/import`).
- DXF denetimi katman/nesne/metin çıkarımının yanında disiplin bazlı çapraz
  kontrol, uyarı/bilgi notu, SVG çizim önizlemesi ve denetim özetini projeye
  kaydetme sunar (`/api/web/inspect/dxf`, `/api/web/inspect/dxf/import`).
- Raporlama sekmesinde konsolide PDF, Excel, PPTX sunum, BOM JSON/Excel ve tüm
  mahallerin uzman PDF'lerini birleştiren çıktılar vardır
  (`/api/web/report/project*`).
- Proje künyesinde ada/parsel, blok, bina genişliği, mekanik sistem, EKB hedef
  sınıfı, GES, su kazanımı ve atık yönetimi alanları; şehir seçiminde otomatik
  Td/yaz tasarım sıcaklığı; bina tipine göre mahal şablonu üretimi vardır.
- Tüm mahallerde toplu ısı kaybı/kazancı hesabı, mahal özet tablosu ve mahal
  listesi Excel içe/dışa aktarımı eklendi
  (`/api/web/calculate/batch`, `/api/web/project/rooms/*`).
- Hakediş tarafında proje ayarları (taraflar, sözleşme, kesinti oranları,
  fiyat farkı katsayıları), dönem gerçekleşmesi (miktar veya kümülatif yüzde),
  fiziki ilerleme, vergi/kesinti özeti ve tek dosyalık tam proje Excel paketi
  eklendi (`/api/web/hakedis/ayarlar`, `/api/web/hakedis/gerceklesme`,
  `/api/web/hakedis/full-excel`).
- Yönetici panelinde kullanıcı bazlı modül yetkileri, rol ataması ve kullanıcı
  onayı/yetki silme vardır; pilot modda `catalog` ve hesap uçları bu listeyi
  uygular.
- Asistana proje içi hibrit anahtar kelime + hash vektör araması (RAG benzeri bağlam), PDF/Excel/
  CSV/JSON dosya metni çıkarımı, görsel analizi (yerel Ollama `llava`) ve
  tarayıcı destekli sesli giriş/yanıt okuma eklendi.
- Proje kopyalama/silme, yönetici SQLite yedeği, son 100 proje sürümünü geri
  yükleme ve tek hesap kaydını silme eklendi. Varsayılan veritabanında günde en
  fazla bir otomatik yedek `data/backups/` altında tutulur; `POST /api/web/admin/backups`
  ile isteğe bağlı yedek alınır, `GET /api/web/admin/backups` checksum/offsite
  durumunu ve `?verify=true` ile son 5 yedeğin bütünlük doğrulamasını sunar. Web
  projesi ayrıca masaüstü JSON biçimine çevrilebilir (`/api/web/export/desktop`).

## Son parity turu

- Taranmış PDF/görsel OCR: `/api/web/inspect/pdf` ve `/api/web/assistant/file`
  metin katmanı zayıfsa PyMuPDF + RapidOCR kullanır; `ocr` alanında sayfa,
  güven skoru ve hata notları döner. Yetenek durumu
  `/api/web/system/capabilities` ile sorgulanır.
- DWG köprüsü: `.dwg` dosyaları ODA File Converter veya LibreDWG varsa otomatik
  DXF'e çevrilip denetlenir. Araç yolu `HAREZMI_ODA_CONVERTER` ile verilir;
  yoksa 422 ve kurulum yönergesi döner.
- 8760 saatlik enerji profili: `enerji-saatlik` modülü aylık enerji, pik ısıtma/
  soğutma saatleri, ortalama günlük elektrik profili ve ham saatlik serileri
  üretir. Enerji sekmesi ve proje panosunda grafik/tablo olarak gösterilir;
  ham profil `/api/web/export/energy-hourly/{id}` ile CSV indirilebilir.
- Hakediş pursantaj ağacı: masaüstü `Üst ID`/`Yol` hiyerarşisi korunur; grup
  bazlı sözleşme, bu dönem, kümülatif, gerçekleşme ve ağırlık yüzdeleri
  hesaplanır; tam Excel paketine `Pursantaj` sayfası eklenir.
- Proje kopyalama artık BIM/IFC modellerini ve `result_context` köken
  bağlantılarını da kopyalar. Proje silme BIM kayıtlarını temizler.
- Ses profili: 1–3 WAV kaydıyla proje bazlı MFCC kosinüs doğrulaması
  (`/api/web/assistant/voice/enroll|verify|status`). Bu hafif bir yerel
  doğrulamadır; biyometrik güvenlik ürünü değildir.
- Ajan yeni araçlar: `pursantaj`, `enerji_saatlik`, `bim_listesi`.
- Modül seçicide arama ve favoriler; tablo/odak erişilebilirliği; skip-link,
  `aria-current`, görünür klavye odağı ve `aria-label` iyileştirmeleri.
- Tarayıcı E2E (`tests/e2e`) ve ASGI yük duman testi (`tests/load`) eklendi;
  bunlar normal unittest sayımı dışında isteğe bağlı çalışır.
- Havalandırma paritesi: masaüstü sığınak taze hava/duman/WC, otopark CO seyreltme
  ve merdiven/asansör basınçlandırma hesap blokları `*_detayli` motorlarına
  aktarıldı. Filtre referans basıncı (`FILTRE_KAYIP`), duman ve WC debisi ayrımı,
  kaçak + piston debisi, kapı açma kuvveti ve CO konsantrasyon kontrolü sonuç
  sözlüğünde döner. Şema seçenekleri (`filtre`, `sistem_tipi`), rapor şablonu
  eşlemesi ve ajan anahtar kelimeleri `hava-siginak_*`, `hava-otopark_*`,
  `hava-basinclandirma_*` anahtarları için eklendi.
- Yardımcı hesap motoru (`YardimciHesapMotoru`) web kaydına bağlandı: fan
  akustik/NC, Darcy-Weisbach kanal sürtünmesi, Hazen-Williams su borusu kaybı,
  NFPA 13 sprinkler uzak alan hidroliği ve ASHRAE 62.1 Rp/Ra taze hava modülleri
  `hava-*`, `sihhi-su_boru_kaybi` ve `yangin-sprinkler_uzak_alan` anahtarlarıyla
  hesaplanıp raporlanır.



## Modül belgeleri ("Hakkında" çekmecesi)

- Üst çubuktaki ℹ düğmesi ve hesap panelindeki "ℹ Yöntem ve formüller" düğmesi
  sağdan açılan çekmeceyi besler; içerik katmanlı veriden birleştirilir:
  `backend/app/module_docs_data.py` içindeki `AILELER` (sekme düzeyi yöntem,
  formül, standart, kaynak), `MODUL_EK` (modüle özel ek formüller ve notlar) ve
  `ARACLAR` (hesap modülü olmayan künye/rapor/denetim sekmeleri). Belge üretimi
  hesap çalıştırmaz, proje verisi okumaz.
- Uçlar: `GET /api/web/docs` sekme dizinini ve katman denetimini (`errors` boşsa
  veri tutarlı) döndürür; `GET /api/web/docs/{tab}?module=` birleşik belgeyi verir.
  Bilinmeyen sekme, bilinmeyen modül veya sekme-modül uyuşmazlığı 404 döner.
- Liste alanları (`formuller`, `standartlar`, `kaynaklar`, `kullanim`, `ipuclari`,
  `notlar`) doğal anahtarla tekrarsız birleşir; ilk dolu `baslik`/`yontem` korunur,
  başlık yoksa sekme adı kullanılır. Çekmecedeki modül seçici aynı sekmedeki diğer
  modüllerin belgesine geçiş sağlar.
- Front-end: `static/js/module_docs.js` (çekmece, Esc ile kapatma, odak yönetimi,
  `mek:module` olayı), `templates/base.html` işaretlemesi ve
  `static/css/workspace.css` stilleri. `module_docs_data.py` katmanlarında ek
  yazımı olmayan modüller sekme (aile) belgesiyle görüntülenir.
- **Uygunluk kaydı:** Aynı veriden türetilen `UYGUNLIK_KAYDI.md`, standart
  kataloğunun durumunu (kodda uygulanır / kısmi / yalnızca referans / kapsam
  dışı), sekme bazlı formül-standart kapsamını ve hesap motorlarının doğrulama
  ölçütlerini tek yerde toplar. Belge `python backend/core/uygunluk_kaydi.py`
  ile üretilir; `tests/web/test_release_gate.py` belgenin kaynakla aynı olduğunu
  denetler, yani belge ile kod arasında sessiz kayma olamaz.

## Bilinen kapsam sınırları

- Ana sekmeler ve mevcut hesap motorları webde açılır; bu, masaüstündeki bütün ekran davranışlarının birebir karşılığı olduğuna dair onay değildir.
- Tam CAD/BIM nesne düzenleme ve DWG çizimi üzerinde montaj yoktur. DWG, ODA File Converter veya LibreDWG `dwg2dxf` kuruluysa sunucuda otomatik DXF'e çevrilir (`HAREZMI_ODA_CONVERTER`); araç yoksa açıklayıcı hata döner. DXF tarafında çıkarım, önizleme ve denetim vardır; genel amaçlı CAD editörü değildir.
- Taranmış PDF'ler için isteğe bağlı yerel OCR vardır: PyMuPDF rasterleştirme + RapidOCR/ONNX. OCR yalnızca metin katmanı zayıf olduğunda devreye girer; düşük çözünürlük, eğik tarama ve Türkçe ondalık ayırıcı hataları için sonuçlar aktarım öncesi doğrulanmalıdır.
- Sesli giriş/okuma tarayıcının Web Speech API desteğine bağlıdır. Proje bazlı hafif ses izi (MFCC + kosinüs) doğrulaması vardır; bu biyometrik güvenlik sertifikası değildir ve kritik işlemlerde parola/onay yerine geçmez. Görsel analizi yerel Ollama `llava` modeli gerektirir.
- 8760 saatlik enerji profili; sinüzoidal dış sıcaklık, doluluk/güneş programı ve tasarım yükü oranına dayanan yaklaşık bir mühendislik modelidir. EnergyPlus/TRNSYS dinamik bina simülasyonu değildir; pik saat ve aylık dağılım için kullanılır.
- Saatlik 5R1C enerji motoru (`enerji-saatlik_5r1c`) tek bölgeli zarf modelidir: sabit senaryo, sabit iç kazanç ve tek hava düğümü varsayar; 20 günlük ısınma turu muhasebe dışıdır. Çok bölgeli ısı-kütle dengesi, sistem/otomasyon verimi ve havalandırma ısı geri kazanımı ayrıntısı için ISO 52016-1 tam uygulaması değildir (kapsam `UYGUNLIK_KAYDI.md` §3–§4'te kayıtlıdır).
- Hakediş pursantaj ağacı, `grup_yolu`/masaüstü `Üst ID` bilgisinden üretilir. Grup satırları özet ve ilerleme amaçlıdır; sözleşme hiyerarşisinin hukuki/idari doğrulaması ayrıca yapılmalıdır.
- Proje kopyalama BIM modellerini ve BIM köken bağlantılarını kopyalar; IFC dosyalarının büyük olması kopyalama süresini ve disk kullanımını artırabilir.
- BOM, motor sonuçlarındaki ürün/seçim alanlarından türetilir; üretici fiyatı, stok veya marka-malzeme kataloğu değildir. Kesin satın alma listesi için kalemleri doğrulayın.
- Her motor yapılandırılmış formül günlüğü üretmez; bu modüllerde motorun teknik raporu ve ara sonuçları gösterilir. Olmayan üretici performans eğrisi çizilmez.
- Eski kayıtlar yeni grafik verilerini içermezse hesabı yeniden çalıştırın.
- VRF motorunun katalog/CR ve boru limiti uyarıları korunur; hesap üretmesi tasarımın uygun olduğu anlamına gelmez.
- Yerel AI ekranı kurulu ve çalışır Ollama servisi/modeli gerektirir.
- Sayısal kontroller seçilmiş girdiler içindir; bütün mühendislik uç durumları için tam masaüstü-web eşitliği henüz kanıtlanmış değildir.

## Regresyon testleri

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-test-web.txt
.\venv\Scripts\python.exe -m unittest discover -s tests\web -p "test_*.py"
```

Testler geçici, ayrı SQLite veritabanı kullanır; gerçek proje kayıtlarını değiştirmez. Sayfa, hesap API'si, grafik/şema PNG, 3B sahne ve akış dinamiği, PDF, proje izolasyonu, fiziksel birim, U motoru, PDF/DXF çıkarımı ve projeye aktarım, konsolide PDF/Excel/PPTX/BOM, toplu mahal hesabı, hakediş gerçekleşmesi, kullanıcı yetkileri, asistan arama/dosya uçları, OCR, DWG köprüsü, 8760 profil, pursantaj ağacı, BIM kopyası, havalandırma/yardımcı hesap paritesi, ses izi, modül belgeleri (Hakkında çekmecesi ve `/api/web/docs`), kanonik hesap motorları (PMV/PPD, lümen yöntemi, paralel kanal dalı, saatlik 5R1C, TS 825 bölge sınırları), motor bağımsızlığı, uygunluk kaydı yayın kapısı (motor → uzman PDF zinciri dâhil), ödeme adaptörleri (generic/Stripe imza + olay eşlemesi), rclone offsite yedeği, KVKK veri işleme envanteri, üçüncü taraf lisans envanteri, yayın katmanı sözleşmesi (Caddy/compose/env örneği), kaynaklı DXF/IFC metrajı, doğrulanmış havuz dozu, yayın ön denetimi, fail-closed
erişim tatbikatı (`drill`) ve erişilebilirlik sözleşmesini kapsar. Güncel tam paket
**355 testtir** (2.12.2026 doğrulaması: 355/355 OK; yayın kapısı tek başına 33/33).

Görsel editör durum testleri (Node.js):

```powershell
node --test tests\web\test_design_state.cjs
```

DOM etkileşim testleri için `tests/web/package.json` içindeki geliştirme bağımlılıkları kurulup `node --test tests/web/test_design_dom.cjs` çalıştırılabilir. DOM testleri tarayıcıdaki piksel düzeni ve gerçek fare sürükleme doğrulamasının yerini tutmaz.

Tarayıcı E2E ve hafif yük testi (isteğe bağlı, normal 168 test sayımına dahil değildir):

```powershell
cd tests\e2e
npm install
npx playwright install chromium
# Ayrı terminalde sunucu: .\venv\Scripts\python.exe run_app.py
npx playwright test

cd ..\..
.\venv\Scripts\python.exe tests\load\smoke_load.py
```

Playwright testleri gerçek Chromium, E2E klasörü ve çalışan sunucu ister. Yük
testi ASGI içinde 80 istek/10 eşzamanlı işçi çalıştırır; üretim kapasite testi
değildir.

