# Harezmi MEP · Yayın Öncesi Değerlendirme (25.11.2026)

Kapsam: web uygulaması (`harezmi_web`), masaüstü uygulaması (`Harezmi MEP Mekanik · Elektrik · Tesisat Programı`),
ulusal/uluslararası emsaller ve görsel/etkileşim beklentileri.

Ölçülen durum (bu makinede doğrulandı):

| Gösterge | Değer | Kaynak |
|---|---|---|
| Hesap modülü | 102 | `GET /api/web/catalog` |
| Sekme | 20 | `GET /api/web/docs` |
| API uç noktası | 73 | `web_router.py` route sayımı |
| Dokümante standart | 87 benzersiz kod | `module_docs_data.py` |
| Regresyon testi | 168 test, 168 OK | `unittest discover -s tests\web` |
| Arayüz dili | tr / en / de (kısmi) | `mek_i18n.js` |
| Masaüstü hesap ekranı | ~105 (119 UI dosyası) | `ui/` |

**Özet karar (25.11.2026):** Hesap çekirdeği yayına yakın (A−). Deneyim katmanı (görsel efekt, mikro etkileşim, tema)
ve operasyon/ticari katman (sürüm kontrolü, CI, ödeme, TLS, KVKK, gözlemlenebilirlik) yayına hazır değil (C/D).
Masaüstü paritesi kısmi (B−): 4 hesap/iş akışı web'de yok, görsel kimlik ayrışmış.

> **Güncel durum (29.11.2026):** §8.1 sertleştirme turunda CI, güvenlik başlıkları/HSTS,
> imzalı ödeme webhook'u, offsite yedek doğrulaması, KVKK uçları ve gözlemlenebilirlik
> kapatıldı. Bu bölümdeki 25.11 bulguları tarihsel kayıttır; güncel açık liste §8.1
> sonundadır. Sürüm kontrolü (`.git`) 30.11.2026 toparlama turunda kuruldu (bkz. §8.2).

---

## 1. Ulusal ve uluslararası uygulamalara göre

### 1.1 Güçlü olduğumuz yerler
- **Standart kapsamı geniş:** TS 825, TS EN 12831-1, TS EN ISO 6946/13788/10211/13370/10077-1,
  TS EN 16798-1/-3, TS EN 12828/12897/1264/442, TS EN 13053/1886, VDI 6022/2078, DIN 1946-4/-6,
  ASHRAE 62.1/55/90.1/15, NFPA 13/14/20, TS EN 12845/12101-6, TS EN 806/12056/1717, ISO 5801/3744,
  ASME B31.1, TS EN 13480-3, ISO 19650-1/-2, ISO 21500/21502/21508, ISO 16739-1 (IFC 4.3), ISO 17412-1.
  Bu genişlik, HAP + MagiCAD + hakediş paketini tek üründe birleştiren nadir bir konumdur.
- **Hesap şeffaflığı:** 20/20 sekmede yöntem, formül, standart, kaynak, kullanım adımı, ipucu ve hesap notu dolu;
  "Hakkında" çekmecesi + adım adım rehber (spotlight) emsallerin çoğunda yok.
- **BIM köprüsü:** IFC okuma/yazma, katman→U kütüphanesi eşlemesi, model sürüm kimliği (SHA-256) ve
  GlobalId köken kaydı — ISO 19650 bilgi yönetimi mantığına yaklaşan nadir bir uygulama.
- **Hakediş:** pursantaj ağacı, dönem geçmişi, fiyat farkı katsayıları, tam Excel paketi — yerel mevzuat
  (YİGŞ/KİK) pratiğine emsallerden daha yakın.

### 1.2 Ulusal uygulamalara göre eksikler
| # | Eksik | Neden önemli | Öncelik |
|---|---|---|---|
| U1 | **BEP-TR uyumlu çıktı yok** (XML/şablon, resmî EKB raporu) | Enerji kimlik belgesi süreçleri BEP-TR üzerinden yürür; A–G hesabı var, resmî formatta devir yok | Yüksek |
| U2 | **Birim fiyat / rayiç veritabanı yok** (ÇŞB, KİK, piyasa) | Metraj ve keşif var; teklif/hakediş tutarı kullanıcı girdisine kalıyor | Yüksek |
| U3 | **TS 2164 hesap modülü yok** (masaüstünde `core/engines/ts2164_motoru.py` var) | Doğalgaz projelendirmede standart tablolarına dayalı çap/boru seçimi beklenir | Orta |
| U4 | **Şartname üretimi yok** (yalnızca `sartname_motoru-kontrol`) | Masaüstünde `sartname_motoru.py` var; ihale dosyası için üretim gerekir | Orta |
| U5 | **Isı merkezi (substation) modülü yok** | Merkezî ısıtma projelerinde ana ekipman seçimi eksik kalır | Orta |
| U6 | **Kurum şablonlu pafta/rapor biçimi yok** | ISO 7200 başlık bloğu var; belediye/TSE sunum şablonları yok | Düşük |

### 1.3 Uluslararası uygulamalara göre eksikler
| # | Eksik | Emsal | Öncelik |
|---|---|---|---|
| I1 | **Dinamik bina simülasyonu yok** (8760 saatlik profil yaklaşık model; README'de açık) | EnergyPlus, IES VE, IDA ICE, DesignBuilder | Yüksek (konumlandırma) |
| I2 | **CAD/DWG düzenleme ve montaj yok** (DXF denetim + DWG→DXF köprüsü var) | AutoCAD, MagiCAD, Revit | Orta (bilinçli sınır) |
| I3 | **IDS doğrulama, BCF konu takibi, CDE iş akışı yok** | Solibri, BIMcollab, ACC | Orta |
| I4 | **Üretici katalog motorları sınırlı** (fan/pompa/AHU eğrileri yaklaşık) | HAP, MagiCAD | Orta |
| I5 | **Yaşam döngüsü/karbon (EN 15978, LCA) yok** | One Click LCA, EC3 | Orta |
| I6 | **LEED/BREEAM/EDGE kredi raporlaması yok** | IES/HAP rapor setleri | Düşük |
| I7 | **Oda akustiği (NC/RC, reverberasyon) yok** (fan NC var) | Insul, dBmaestro | Düşük |
| I8 | **Batch/CLI/webhook entegrasyonu yok** | HAP/IES batch | Düşük |

---

## 2. Masaüstü uygulamasıyla kıyas

Eşleşen (web'de var): U hesabı/yoğuşma, ısı kaybı/kazancı, havalandırma (sığınak/otopark/basınçlandırma/
duman/psikrometri), klima santrali + AHU hücre, ısıtma (kazan, radyatör, genleşme, ısı pompası, boru,
doğalgaz, akümülasyon, boyler, eşanjör, denge, baca, yerden ısıtma, sirkülasyon pompası, borulama, serpantin),
soğutma (chiller, kule, soğuk hava deposu, hidronik dengeleme, BMS, VRF alt motorları), havuz (13 hesap +
doğrulanmış ürün dozu; pH reçetesi motoru kalıcı güvenlik kilidinde),
sıhhi (8+2), yangın (11+1), buhar (5), hakediş, **DXF/IFC kaynaklı metraj özeti**, raporlama,
PDF/DXF denetimi, enerji, AI asistanı.

Web'de olmayan / farklı olan:

| # | Masaüstü | Web durumu | Etki |
|---|---|---|---|
| D1 | `ui/isitma/substation.py` (ısı merkezi) | Modül yok | Merkezî sistem projelerinde boşluk |
| D2 | `core/engines/ts2164_motoru.py` | Standart dokümanda var, hesap modülü yok | Doğalgaz projelendirme paritesi |
| D3 | `core/engines/sartname_motoru.py` (üretim) | Yalnızca "kontrol" modülü | İhale/şartname dosyası üretilemez |
| D4 | `ui/three_d/vrv_3d.py` | Yalnızca kanal 3B + BIM 3B | VRF tasarımında görsel doğrulama yok |
| D5 | `app/styles.py` + `futoristik_dashboard.py` (koyu neon, GlassCard) | Açık klasik kurumsal tema | **Görsel kimlik uyuşmuyor** |
| D6 | `ui/mahal_cetveli.py` (ayrı cetvel ekranı) | Künye içinde + `/api/web/project/rooms` | İşlev var, ekran yok |
| D7 | `app/login.py`, `app/splash.py` | Yok (kimlik doğrulama üst katmanda) | Yayında site katmanı şart |
| D8 | Masaüstü PDF marka/pafta stilleri | Web PDF'leri ReportLab ile yeniden üretiliyor | Görsel süreklilik test edilmedi |


---

## 3. Görsel efekt ve etkileşim (en net eksik)

Ölçüm (`static/css/workspace.css`): `@keyframes` **0**, `animation` **0**, `transition` **3**
(yalnızca skip-link ve rehber spotlight), `backdrop-filter` **0**, `prefers-reduced-motion` **0**,
`prefers-color-scheme` **0**, gradient **2**, `box-shadow` 12.

| # | Eksik | Beklenti | Öncelik |
|---|---|---|---|
| G1 | **Koyu/fütüristik tema yok** — web açık (`--bg:#f3f6f7`, teal), masaüstü koyu (`#0b0f19`, neon `#38bdf8`, GlassCard) | Aynı ürünün iki yüzü gibi görünmeli | Yüksek |
| G2 | **Geçiş/animasyon yok** — sekme geçişi, panel açılışı, çekmece, sonuç kartı hepsi anlık | "Fütüristik dashboard" hissi | Yüksek |
| G3 | **Mikro etkileşim yok** — buton hover/press, KPI sayaç, kart yükselmesi, grafik giriş animasyonu | Emsallerin standardı | Orta |
| G4 | **İskelet (skeleton) yükleme yok** — "Çalışma alanı hazırlanıyor…" düz metin | Algılanan performans | Orta |
| G5 | **Cam/parıltı katmanı yok** (`backdrop-filter`, glow, gradient başlık) | Masaüstü GlassCard karşılığı | Orta |
| G6 | **Rehber spotlight dışında animasyon yok**; `prefers-reduced-motion` desteği yok | Erişilebilirlik | Orta |
| G7 | **Chart.js 205 KB her sekmede** (grafik olmayanlarda da) | Performans/LCP | Orta |
| G8 | **`workspace.html` 6 satır** — arayüzün tamamı 85 KB `workspace.js` içinde string üretiliyor | Bakım, tema değişimi zorluğu | Orta |
| G9 | **`lang="tr"` sabit başlangıç, RTL yok**, teknik alanlar/PDF Türkçe | EN/DE deneyimi | Orta |
| G10 | **Mobilde 3B sahneler ve tasarım editörleri test edilmedi** | Tablet saha kullanımı | Düşük |

Olumlu: skip-link, `aria-current`, `aria-live` toast, `role="dialog"` çekmece, görünür klavye odağı,
`focus-visible` 3 px kontur, tablo kaydırma, yazdırma stilleri, 19 `@media` kırılımı — erişilebilirlik
temeli emsallerin üzerinde.

---

## 4. Yayın bloklayıcıları (P0 — kapanmadan yayına çıkmayın)

| # | Bulgu | Kanıt | Risk |
|---|---|---|---|
| P0-1 | **Sürüm kontrolü yok** | `git rev-parse` → *not a git repository* | Geri dönüş yok, ekip çalışması imkânsız |
| P0-2 | **CI/CD ve otomatik test hattı yok** | `.github` yok; 144 test elle çalışıyor | Regresyon sessizce yayına gider |
| P0-3 | **Ödeme sağlayıcı entegrasyonu yok** | `commercial.py`: planlar (99/199/399 TL), kota, `paid_members` cohort ve idempotent `activate_verified_payment` hazır; çağıran/webhook yok, `payments_enabled: False` | Abonelik satışa kapalı; panelden yalnızca yönetici elle atayabilir |
| P0-4 | **Kimlik doğrulama bu repoda değil** | `X-Harezmi-Gateway` + `X-Harezmi-User`, `HAREZMI_MODE=production` | Site katmanı olmadan 401; fail-closed tatbikatı gerekli |
| P0-5 | **TLS / reverse proxy tanımsız** | `compose.pilot.yml` 127.0.0.1:8000; HTTPS/HSTS/proxy header yok | Trafik şifresiz |
| P0-6 | **Yükleme boyutu ve hız sınırı yok** | `UploadFile` var, boyut/MIME/rate limit yok; OCR/IFC senkron | Tek kullanıcı sunucuyu kilitler |
| P0-7 | **KVKK/GDPR: ses kaydı ve konuşmacı modeli** | `voice_auth.py`, `backend/data/ai/speaker_model` (85 MB) | Biyometrik nitelikli veri; rıza/saklama/silme belgelenmeli |
| P0-8 | **Yedekleme/DR yalnızca yerel** | `data/backups/` + SQLite; offsite yok, tatbikat yok | Veri kaybı |
| P0-9 | **Gözlemlenebilirlik minimal** | `healthz` + dosya log; metrik, hata izleme, log rotasyonu yok | Arıza tespiti saatler alır |
| P0-10 | **Lisans/ticari çerçeve yok** | Proje LICENSE yok (yalnızca `static/js/three/LICENSE`) | Hukuki risk |
| P0-11 | **README test sayısı eski** | README "128 test", güncel **131** | Doküman güvenilirliği |


---

## 5. P1 / P2 iyileştirmeler

**P1 (yayın + 1 ay):**
1. Görsel kimlik paketi: koyu tema (veya açık/koyu geçişli), cam kart, neon vurgu, geçişler, skeleton,
   KPI sayaç animasyonu, `prefers-reduced-motion` desteği.
2. Onboarding: ilk açılışta 3 adımlı proje kurulumu (künye → mahal şablonu → ilk hesap); rehber altyapısı hazır.
3. BEP-TR uyumlu EKB çıktısı ve birim fiyat kataloğu (U1/U2).
4. Rate limit + yükleme limiti + MIME doğrulama; AI/OCR uçlarına kota.
5. Yedekleme job'u + geri yükleme testi; log rotasyonu; hata izleme.
6. Chart.js'i yalnızca grafik sekmelerinde yükle; `workspace.js`'i tema/form/sonuç olarak böl.
7. Ödeme sağlayıcı webhook'u (imza + tutar doğrulaması) ekle; `activate_verified_payment` yalnızca doğrulanmış olaydan çağrılsın ve `payments_enabled` açılsın.

**P2 (yayın + 3 ay):**
8. Masaüstü paritesi: substation, TS 2164, şartname üretimi, VRF 3B (D1–D4).
9. IDS/BCF/CDE ince katman (I3); LCA/karbon (I5).
10. Postgres + kuyruk (ağır IFC/OCR işleri), çok kullanıcılı eşzamanlılık testi.
11. EN/DE çeviri kapsamını teknik alanlara ve PDF şablonlarına genişlet; RTL altyapısı.

---

## 6. Öneri: 3 haftalık yayın planı

| Hafta | İş | Çıktı |
|---|---|---|
| 1 | P0-1/2/11: git + CI + README; TLS/reverse proxy; yükleme/rate limit; KVKK metni ve saklama politikası | Yayın altyapısı + hukuki çerçeve |
| 1–2 | Görsel kimlik paketi (G1–G5) + `prefers-reduced-motion` + Chart.js koşullu yükleme | Masaüstüyle uyumlu animasyonlu arayüz |
| 2 | BEP-TR çıktısı, birim fiyat kataloğu (U1/U2) | Ulusal mevzuat uyumu |
| 3 | Yedekleme/DR tatbikatı, gözlemlenebilirlik, pilot saha testi (3–5 proje), performans ölçümü | Yayın kararı |

Kabul ölçütleri: 168 test yeşil, Lighthouse performans ≥ 85 / erişilebilirlik ≥ 95,
p95 API < 400 ms, 10 eşzamanlı kullanıcıda yükleme hatası yok, geri yükleme tatbikatı başarılı.

---

## 7. Net cevap

**Evet, eksik kaldı.** Hesap motoru ve dokümantasyon yayına yakın; ancak
(1) görsel efekt/etkileşim katmanı bugün neredeyse yok (0 animasyon, açık tema ≠ masaüstü koyu tema),
(2) masaüstünde olup web'de olmayan 4 hesap/iş akışı var,
(3) ulusal mevzuat (BEP-TR, birim fiyat) ve uluslararası emsal (dinamik simülasyon, IDS/BCF, LCA) boşlukları var,
(4) yayın altyapısı (git, CI, TLS, ödeme, yedek, KVKK, gözlem) tamamlanmadan üretime çıkmak riskli.

**Bu turda kapatılanlar:**
- `/admin` ve tüm `/api/web/admin/*` uçları artık yalnızca `MEK_ADMIN_USERS` listesindeki kimliklere açık.
  Liste boşken üretimde fail-closed, yerelde yalnızca aynı makine (`127.0.0.1`/`::1`) girebilir; uzak istemci 403 alır.
  Panel yanıtları `Cache-Control: no-store`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` ile döner.
  `user_roles` tablosundaki `admin` etiketi tek başına yetki vermez. `project/backup` yedeği de aynı kurala bağlandı.
- Yönetici panelindeki kullanıcı satırı artık `innerHTML` yerine DOM API ile kuruluyor; kullanıcı kimliği üzerinden
  XSS ile yönetici oturumu ele geçirme yolu kapandı.
- Abonelik altyapısı korunarak yalnızca yöneticiye açık elle plan atama/kaldırma eklendi
  (`PUT`/`DELETE /api/web/admin/users/{id}/subscription`); işlem denetim kaydına yazılır, `paid_members`/`payment_events`
  kaydı üretmez, geçersiz plan ve geçmiş tarih 422 döner.
- O aşamada yeni testler: 8 erişim + 5 abonelik testi; toplam **144 test yeşil**. README ve `.env.production.example` güncellendi.

---

## 8. Güncel doğrulama — 29.11.2026

Bu bölüm, yukarıdaki değerlendirme tarihinden sonra yapılan doğrulamayı kaydeder; önceki bulguları silmez.

**Doğrulanan sayılar**

- `unittest discover -s tests\web`: **168 test, 168 OK**. Node tasarım durumu testleri: 12/12 OK.
- `/api/web/catalog`: **102 modül**, **0 yükleme hatası**, 20 sekme, `tr/en/de` dil listesi.
- `web_router`: **73** web ucu. `registry.ERRORS` boş.

**Bu tarihte kapanmış / kısmen kapanmış maddeler**

- **U5 / D1 (ısı merkezi):** `harici_borulama_hesapla` ve `harici_serpantin_hesapla` katalogda; örnek istek 200 dönüyor. Motor/API düzeyinde kapandı; ayrı ekran ve modüle özel doküman yok.
- **D6 (mahal cetveli):** Proje panelinde mahal oluşturma, özet, Excel içe/dışa aktarma ve PDF çıktısı var.
- **P0-6 (yükleme limiti):** Dosya uçlarında 6/10/20/25 MB sınırları eklendi. MIME içerik doğrulaması, hız sınırı ve AI/OCR kotası hâlâ yok.
- **U1 (EKB):** `/api/web/ekb` yaklaşık TS 825 sınıfı üretiyor; resmî BEP-TR belgesi/XML çıktısı değil.

**Hâlâ açık olan yayın engelleri**

> Bu liste 29.11.2026 anlık görüntüsüdür; sonraki turlar (§8.1–§8.4) maddeleri
> tek tek kapatır. Güncel durum için §8.4 sonrası özetlere bakın.

- Git deposu ve `.github` CI hattı yok. `.gitignore` bu turda eklendi; CI hâlâ yok.
- TLS/reverse proxy, HSTS ve güvenlik başlıkları; Docker konteyneri root kullanıcıyla çalışıyor.
- Ödeme sağlayıcı webhook'u yok (`payments_enabled=False`; `activate_verified_payment` çağıranı yok).
- KVKK/GDPR: ses izi/biyometrik veri için rıza, saklama ve silme politikası yok.
- Yedekleme yalnızca yerel ve günlük; offsite kopya ve geri yükleme tatbikatı yok.
- Metrik, hata izleme ve merkezî log rotasyonu yok; `backend/utils/logger.py` web uygulamasında kullanılmıyor.
- Görsel kimlik: koyu tema, animasyon, skeleton, onboarding ve `prefers-reduced-motion` yok.
- VRF 3B, resmî BEP-TR çıktısı, birim fiyat kataloğu, TS 2164 gaz tablo hesabı, tam şartname üretimi, dinamik simülasyon, IDS/BCF/CDE ve LCA yok.
- LICENSE dosyası yok.

### 8.1 Sertleştirme turu — 29.11.2026 akşamı

Bu alt bölüm, 8. maddedeki açık listesinin hangi kalemlerinin kapandığını kaydeder.
Önceki satırlar tarihsel kayıt olarak korunur.

**Doğrulanan**

- `python -m unittest discover -s tests/web -p "test_*.py"`: **168 test, 168 OK**.
  Yeni `test_release_hardening.py`: 14/14 OK. Node tasarım testleri: **12/12 OK** (`npm test`).
- ASGI yük duman testi: 80 istek, 0 hata, p95 ~81–86 ms (yerel makine; koşuya göre değişir).
- `python -m compileall -q backend tests`: temiz.
- Docker imajı ve GitHub Actions bu makinede **çalıştırılmadı**; Docker daemon yok.
  CI iş akışı eklendi ancak uzak koşu sonucu bekleniyor. `python:3.14-slim-trixie`
  Docker Hub'da `active`; doğrudan pinlerin tamamı ve çözülen
  `onnxruntime`/`opencv-python`/`pydantic-core`/`Pillow` için linux x86_64 cp314
  tekerlekleri `pip download --platform manylinux…` ile indirildi; kaynak derleme
  beklenmiyor. Gerçek imaj derlemesi yine de yapılmadı.

**Kapananlar**

- **CI:** `.github/workflows/ci.yml` — Python regresyon + yük dumanı, Node tasarım DOM,
  Playwright duman (sunucu `/healthz` beklenerek başlatılır).
- **Güvenlik başlıkları/TLS:** Tüm yanıtlara başlık ve CSP; `X-Forwarded-Proto: https`
  arkasında HSTS. TLS sonlandırma hâlâ ters proxy sorumluluğunda.
- **Hız sınırı + kota:** Kategori bazlı 429/`Retry-After` ve aylık AI/OCR kotası.
- **Yükleme doğrulaması:** Boyut sınırına ek magic-byte/uzantı denetimi.
- **Ödeme:** İmzalı, zaman damgası kontrollü, tutar/plan doğrulamalı ve `event_id`
  idempotent webhook. `HAREZMI_PAYMENT_SECRET` yoksa fail-closed (503).
- **Yedek/offsite:** Atomik yedek, SHA-256 sidecar, `POST /api/web/admin/backups`,
  `?verify=true` bütünlük kontrolü, geçici dosya üzerinden atomik ve hedefte
  checksum doğrulanan offsite kopya, yaş bazlı budama. Offsite dizini yerel dizinle
  aynıysa açık yapılandırma hatası döner. `/readyz` son yedeğin yaşını, yerel
  dosyanın boş olmamasını ve offsite sidecar özetinin yerel özetle eşleşmesini
  raporlar; eksik/boş/bayat kopya veya tanımlı offsite kopyası yoksa
  `status=degraded` döner.
- **KVKK:** `/api/web/privacy`, `/api/web/quota`, iki aşamalı hesap silme; ses profili
  rıza/saklama anahtarları. `payment_events` yasal kayıt olarak korunur.
- **Gözlemlenebilirlik:** Döndürmeli dosya günlüğü, istek kimliği, süreç içi metrikler,
  yönetici `/metrics` ve zenginleştirilmiş `/api/health`.
- **Konteyner:** `python:3.14-slim-trixie` tabanı (libglib t64 paket adı sabitlendi),
  root olmayan `mek` kullanıcısı, `HEALTHCHECK`, `no-new-privileges`,
  `FORWARDED_ALLOW_IPS` ile loopback proxy varsayımı.

**Hâlâ açık / dış bağımlı**

- Gerçek TLS sertifikası, alan adı, ters proxy yapılandırması ve sızma testi.
- Yedekten fiilen geri yükleme tatbikatı — **§8.4'te kapatıldı** (restore aracı +
  otomatik test); offsite depo kurulumu açık.
- Dağıtık hız sınırı (çok işçi/Redis), merkezî log toplama ve alarm/on-call.
- Ödeme sağlayıcısı adaptörü ve canlı sağlayıcı sözleşmesi; webhook sözleşmesi hazır,
  sağlayıcıya özgü dönüştürücü yok.
- LICENSE, görsel kimlik/animasyon, BEP-TR resmî çıktı, birim fiyat kataloğu ve
  masaüstü parite kalemleri (önceki bölümlerdeki liste geçerli).

### 8.2 Toparlama turu — 30.11.2026

**Doğrulanan**

- `python -m unittest discover -s tests/web -p "test_*.py"`: **168 test, 168 OK**.
- `python -m compileall -q backend tests`: temiz.
- Çalışma ağacı: **309 dosya, 221 Python dosyası, 60.930 Python satırı** (45 klasör;
  `proje_agaci.txt` yeniden üretildi).

**Kapananlar**

- **P0-1 (sürüm kontrolü):** `git init -b main` ile depo kuruldu ve ilk commit atıldı
  (`0d16a05`, 299 dosya, ~5,9 MB). Windows için `core.autocrlf=true`; depo kimliği yerel
  olarak tanımlandı (`kurtulus.yildirim <kurtulus.yildirim@users.noreply.github.com>`).
  Uzak depo (origin) henüz tanımlı değil, ekip paylaşımı için sıradaki adım odur.
- **Sürüm dışı bırakılanlar (`.gitignore` sıkılaştırıldı):** çalışma zamanı verisi
  (`/data/`, `*.sqlite3`, `*.db`), regresyonun ürettiği `tests/web/*_preview.png`
  dosyaları, `tests/web/tmp*/` geçici veritabanları, kod tarafından **okunmayan**
  `backend/data/ai/speaker_model/` (~85 MB) ve `backend/data/ai/*.npy` ses izi artığı
  (gerçek profiller proje verisinde `ses_profili` anahtarında tutulur).
- **Çalışma ağacı temizliği:** dünkü koşudan kalan `tests/web/tmpeo50o4kd`
  (884 KB SQLite) ve elle inceleme PNG'leri kaldırıldı; `proje_agaci.txt` güncellendi
  (bayat `full_regression.log` / `revision_test_results.json` kayıtları artık yok).
- **`agac_olustur.py`:** çıktı önce dosyaya yazılıyor ve stdout UTF-8'e sabitleniyor;
  betik cp1254 konsolunda emoji/Türkçe karakter yüzünden düşüp dosyayı yazamıyordu.

**Hâlâ açık (bu turda kapatılmadı)**

- LICENSE dosyası: lisans seçimi hukuki/ticari bir karar olduğu için sahibine
  bırakıldı — **§8.5'te tescilli lisans taslağı eklendi** (hukuki inceleme önerilir).
- Gerçek TLS sertifikası, alan adı ve ters proxy yapılandırması; Docker imajının hedef
  sunucuda derlenmesi ve CI'ın uzak koşusu.
- Yedekten fiilen geri yükleme tatbikatı — **§8.4'te kapatıldı**; offsite depo
  kurulumu açık.
- Ödeme sağlayıcısı adaptörü (webhook sözleşmesi hazır, sağlayıcı dönüştürücüsü yok).
- Görsel kimlik/animasyon paketi, resmî BEP-TR çıktısı, birim fiyat kataloğu ve
  masaüstü parite kalemleri (önceki bölümlerdeki listeler geçerli).

> Not: Depoda CRLF/LF karışıklığı var (bazı dosyalar CRLF, bazıları LF). Windows'ta
> `core.autocrlf=true` bunu gizler; ekip/CI ortamında `.gitattributes` ile tek biçime
> sabitlemek ayrı bir normalizasyon commit'i gerektirir.

### 8.3 Ücretsiz/ekonomik erişim ve mutlak yönetici — 30.11.2026

**Doğrulanan**

- `python -m unittest discover -s tests\web -p "test_*.py"`: **178 test, 178 OK**
  (10 yeni test: `tests/web/test_platform_access.py`).
- `python -m compileall -q backend tests`: temiz.

**Kapananlar**

- **Herkese açık ücretsiz erişim:** `admin.access_mode` iki değer alır.
  `open` → oturum açan herkes ücretsiz planla girer (resmî/halka açık site);
  `pilot` → yalnızca onaylı kullanıcılar girer (varsayılan, fail-closed).
  Panelden `PUT /api/web/admin/access` ile değiştirilir, **yeniden başlatma
  gerekmez**; ortam geri dönüşü `HAREZMI_ACCESS_MODE=open|pilot`.
- **Ücretsiz plan tabanı:** `free` planı her zaman vardır, fiyatı 0 TL'dir ve
  panelden silinemez; varsayılan hak sekme başına ayda 3 rapordur. Yönetici
  `PUT /api/web/admin/plans` ile ücretsiz hakkı artırabilir (ör. 10) veya
  ücretli planları (varsayılan 99/199/399 TL) ucuzlatabilir. Katalog her
  istekte SQLite'tan okunur; fiyat/limit değişikliği anında hesap durumuna,
  rapor kotasına, ödeme doğrulamasına ve `GET /api/web/plans` vitrinine yansır.
- **Plan vitrini onay istemez:** `GET /api/web/plans` pilot onayı ve askı
  durumundan muaftır; fiyat listesi site ziyaretçisine gösterilebilir
  (gateway oturumu yine gereklidir).
- **Mutlak yönetici girişi:** `MEK_ADMIN_USERS` listesindeki kimlikler
  (a) pilot onayı, (b) modül listesi (tam katalog), (c) rapor hakkı,
  (d) AI/OCR kotası, (e) hız sınırı ve (f) kullanıcı kısıtlarından muaftır.
  Mühendislik güvenlik kilidi (`SAFETY_HOLDS`, havuz kimyasal motoru) yönetici
  için de geçerlidir; bu bir yetki değil doğrulama kısıdıdır.
- **Kullanıcı kısıtlama:** `PUT /api/web/admin/users/{id}/restriction`.
  `limited` → yeni rapor (402 `account_limited`) ve AI/OCR (429) kapalı,
  mevcut projeler görüntülenebilir; `suspended` → `/api/web/account` ve
  `/api/web/plans` dışındaki tüm API 403 `account_suspended`. İsteğe bağlı
  `until` tarihiyle otomatik biter; boşsa yönetici kaldırana kadar sürer.
  Kendi hesabı ve diğer yönetici kimlikleri kısıtlanamaz (422). Kaldırma:
  `DELETE .../restriction`. Her işlem `admin_audit` tablosuna yazılır.
- **Panel:** `/admin` içinde yeni "Erişim ve planlar" kartı (mod seçimi, plan
  adı/fiyat/limit editörü), kullanıcı satırında kısıt durumu ve "Kısıtla /
  Kısıtı kaldır" düğmesi. Plan atama modalı fiyatları artık katalogdan okur.
- **Hesap şeridi:** üst çubukta plan adı, dönem ve "her sekmede ayda N rapor"
  yazar; kısıt varsa kırmızı etiket görünür (`limit_per_tab=null` → sınırsız).

**Yeni/Değişen uçlar**

| Uç | Yetki | İşlev |
|---|---|---|
| `GET /api/web/plans` | oturum | Plan adı, fiyat, limit, erişim modu |
| `PUT /api/web/admin/access` | yönetici | `open` / `pilot` |
| `PUT /api/web/admin/plans` | yönetici | Ücretsiz + ücretli plan kataloğu |
| `PUT/DELETE /api/web/admin/users/{id}/restriction` | yönetici | Kısıtla / kaldır |

**Hâlâ açık**

- Yönetici girişinin mutlaklığı uygulama katmanındadır; üretimde
  `HAREZMI_GATEWAY_SECRET` ve `MEK_ADMIN_USERS` doğru tanımlanmazsa istek
  kimlik doğrulanmadan reddedilir (401/403). Bu bir yapılandırma adımıdır.
- Ücretsiz planın varsayılan 3 rapor hakkı bir ürün kararıdır; ekonomik erişim
  için panelden yükseltilmesi önerilir (kod değişikliği gerekmez).
- Ödeme sağlayıcısı adaptörü, TLS/alan adı ve uzak CI §8.2'deki gibi açıktır;
  geri yükleme tatbikatı §8.4'te kapatıldı.

---

### 8.4 Yedekten geri yükleme tatbikatı — 1.12.2026

- **Araç:** `storage.restore_backup(path)` ve
  `python -m backend.app.backup --restore <dosya>`.
- **Güvenlik sırası:** (1) yedeğin SHA-256 sidecar'ı ve `PRAGMA integrity_check`
  doğrulanır; (2) mevcut veritabanı `web_projects-pre-restore-*.sqlite3` olarak
  yedeklenir (WAL checkpoint sonrası, checksum sidecar'lı); (3) yedek geçici
  dosyaya kopyalanıp yeniden `integrity_check`'ten geçirilir; (4) `os.replace`
  ile atomik yerleştirilir; (5) eski `-wal`/`-shm` artıkları silinir. Kilitli
  dosyada anlaşılır hata verilir ve canlı veri değişmez.
- **Testler:** `tests/web/test_backup_restore.py` — tur tamamlama + güvenlik
  kopyası, bozulmuş yedek reddi (canlı veri korunur), eksik dosya reddi, CLI
  çıkış kodları. Toplam paket **188/188 OK**.
- **Kalan dış iş:** offsite yedek deposunun (NAS/rclone) kurulumu ve periyodik
  tatbikat takvimi; araç ve otomatik test hazır.

---

### 8.5 Yayın operasyon kılavuzu, ön denetim ve lisans — 1.12.2026

- **Ön denetim aracı:** `python -m backend.app.preflight` (`--strict`, `--json`).
  Ortam değişkenleri (mod, gateway sırrı, yönetici/pilot listeleri, ödeme ve KVKK
  alanları, log/hız sınırı), veritabanı bütünlüğü ve yedek dizinlerinin
  yazılabilirliği denetlenir. Offsite dizini yerel yedek diziniyle aynıysa,
  gateway sırrı örnek/kısa ise veya yönetici listesi boşsa çıkış kodu `1` olur.
  Araç kalıcı veri yazmaz; veritabanını salt-okunur açar.
- **Operasyon kılavuzu:** `YAYIN_OPERASYON.md` — ortam/sır üretimi, preflight
  kapısı, DNS/TLS/gateway adımları ve fail-closed tatbikatı, cron yedekleme +
  offsite bind mount, aylık geri yükleme tatbikatı kayıt tablosu, ödeme webhook
  sözleşmesi (`X-Harezmi-Payment-*`), KVKK işletimi, izleme alarmları, rollback
  ve işaretlenebilir yayın kontrol listesi.
- **Lisans:** `LICENSE` — tescilli/ticari, "tüm hakları saklıdır"; kopyalama,
  dağıtım ve rekabet amaçlı kullanım yasak, üçüncü taraf bileşenler kendi
  lisanslarında. Hukuki inceleme önerilir; sahibi farklı bir lisans (ör. MIT veya
  ticari çift lisans) isterse dosya tek başına değiştirilebilir.
- **Testler:** `tests/web/test_preflight.py` — 11 test (geçerli üretim ortamı,
  eksik gateway/yönetici, örnek sır, düşük çeşitlilik uyarısı, offsite = yerel
  hatası, takılı olmayan bağlama noktası hatası, offsite eksik uyarısı,
  bozuk/eksik veritabanı ayrımı, varsayılan KVKK adresi, CLI çıkış kodları +
  `--json`, `--strict`). Toplam paket **210/210 OK**;
  `compileall`, Playwright 2/2 ve tasarım DOM 12/12 değişmedi.
- **Kaynaklı metraj (DXF/IFC):** `POST /api/web/takeoff/dxf|ifc` miktar özetini
  taslak olarak kaydeder (`consume_quota=False`); birim okunamazsa tahmin
  edilmez, ölçülemeyen geometri `uyarilar`/`eksik_nesneler` ile raporlanır
  (`tam_geometri=false`). IFC'te yalnızca seçilmiş, SI birimli miktarlar alınır.
  Bu çıktı imalat/fiyat/uygunluk onayı değildir; kapsam notu yanıtta taşınır.
- **Doğrulanmış havuz dozu:** `havuz-dogrulanmis-doz` ürün/analiz/etiket
  referansı ve `doz_dogrulandi` olmadan pozitif doz kabul etmez, pH farkından asit
  dozu türetmez; cihaz modu sensör okumaz ve komut göndermez. Eski pH reçetesi
  motoru (`havuz_motoru-havuz_kimyasal_hesapla`) moddan bağımsız **kalıcı** 403
  `engineering_validation_pending` döndürür; proje akışındaki `kimyasal` aşaması
  da aynı kilide tabidir.
- **Testler (iş akışı):** `tests/web/test_full_workflows.py` — 11 test (proje
  aşamaları ve boş proje reddi, kimyasal kilit, AHU/VRF aşamaları, IGK birimi,
  doğrulanmış doz kütle/yoğunluk zinciri, DXF uzunluk/alan/blok/birim, IFC açık
  birim ve yinelenen boyut, taslak + rapor, boşluk/Unicode yedek yolu).
- **Kalan dış iş:** DNS/TLS/gateway dağıtımı, offsite yedek deposu, ödeme
  sağlayıcı adaptörü ve `kvkk@` kutusu — hepsi `YAYIN_OPERASYON.md` §0 ve §13'te
  listelidir. Uzak depo (`origin`) 2.12.2026'da tanımlandı; ilk CI koşusu
  `fc71771` ile tetiklendi, sonucu GitHub Actions'ta izlenecek.

### 8.6 Uygunluk kaydı ve yayın kapısı — 2.12.2026

- **Uygunluk kaydı:** `UYGUNLIK_KAYDI.md` (üretici: `backend/core/uygunluk_kaydi.py`).
  Belge altı bölümden oluşur: durum tanımları, 97 kayıtlık standart kataloğu
  (21 kodda uygulanır · 30 kısmi · 42 yalnızca referans · 4 kapsam dışı · 0
  belirsiz), 21 sekmenin formül/standart kapsamı, beş hesap motorunun ilgili
  standartları + doğrulama testi + doğrulama ölçütü, kapsam dışı yetenekler ve
  kanonik doğrulama komutları. Belge elle düzenlenmez; kaynaktan üretilir.
- **Neden otomatik:** Modül belgeleri ile standart kataloğu arasındaki uyum daha
  önce yalnızca `module_docs.dogrula()` ile denetleniyordu; bu, "katalogda
  olmayan standart iddiası"nı yakalıyor ama *belgelenmiş yayın kaydının*
  eskimesini yakalamıyordu. Artık belge içeriği kodun türevi olduğu için
  ikisi arasında sessiz kayma imkânsız.
- **Yayın kapısı:** `tests/web/test_release_gate.py` — 19 test, beş sınıf:
  `BelgeKaynagiTestleri` (belge = üretici çıktısı, deterministik üretim, katalog
  tablosunun tam eşleşmesi, kapsam dışı listesi, kanonik komut, mojibake yok),
  `MotorUygunlukTestleri` (motor kaynak dosyası + test sınıfı + modül/sekme
  bağlantısı + standart sınıflandırması + 21 sekmenin belgede olması),
  `StandartSiniflandirmaTestleri` (`dogrula()` boş, hiçbir yerde `belirsiz`
  yok, katalog kodları benzersiz) ve `KapsamUcuVeRaporKunyesiTestleri`
  (`/api/web/kapsam` ucu ile PDF rapor künyesinin aynı katalogdan beslenmesi,
  kapsam dışı standartların künyeye yazılmaması) ve `MotorRaporZinciriTestleri`
  (uygunluk kaydındaki her motor modülünün `REPORT_KEYS` → `pdf_registry`
  zinciriyle bir uzman PDF üreticisine bağlı olması; üreticinin gerçekten
  `%PDF` yazması). Bu sınıf, dört yeni motorun rapor bağı kurulmadan
  yayına çıkmasını engeller.
- **Yeni motorların belgesi:** `core/reporting/hesap_motoru_raporlari.py` konfor,
  aydınlatma, paralel kanal dalı ve saatlik 5R1C için uzman rapor üretir; her
  rapor metodoloji/formül tablosunu, girdi-sonuç tablolarını ve uygunluk
  kaydındaki doğrulama ölçütünü (test sınıfı adıyla) taşır. Daha önce bu dört
  modül yalnızca `canli:` genel dökümüyle raporlanıyordu.
- **Kapının yakaladığı gerçek hata:** `standart_katalogu.py` içinde çift
  kodlanmış üç kopya kayıt vardı (`BEP Yönetmeliği`, `TS EN 806-1–5`,
  `TS EN 12056-1–5`); katalog 100 satır görünüyordu, gerçekte 97 benzersiz kod
  vardı. Kopyalar kaldırıldı, mojibake taraması kalıcı teste bağlandı.
- **Enerji motoru:** `dinamik_enerji.py` spin-up turu düzeltildi (20 günlük
  ısınma turu muhasebe dışı, `ay = min(12, …) if say else 12`); `tests/web/
  test_calculation_engines.py::DinamikEnerjiTestleri` aylık dağılımı 1..12
  üzerinden ve yıllık ısıtma enerjisini analitik çözümle ± %2 içinde doğrular.
- **TS 825 senkronu:** `routers/sekme1.py` U motoru bölge/bileşen sınırını rapor
  motoruyla aynı tablodan okur; `Ts825UyumTestleri` dört sınır durumunu
  (anahtar eşleşmesi, aynı kaynak, İstanbul çatı > duvar sıkılığı, taban
  limiti) denetler.
- **Testler:** tam paket `python -m unittest discover -s tests\web -p "test_*.py"`
  → **299/299 OK**; `python -m unittest tests.web.test_release_gate -v` → 19/19
  OK; `module_docs.dogrula()` boş liste. Yerel CI eşdeğerleri de temiz:
  `compileall backend tests` hatasız, tasarım DOM **12/12**, yük dumanı
  80 istek / 0 hata (209 rps, p95 118 ms). GitHub Actions `c5f3fc5` (run #9)
  koşusu da yeşil: Python regresyon, yayın ön denetimi, tasarım DOM ve
  Playwright duman işlerinin dördü de geçti.

### 8.7 Dış işlerin kod tarafı: ödeme adaptörü, offsite, KVKK, lisans — 2.12.2026

Yayın değerlendirmesindeki açık kalemlerden dördü **kod tarafında** kapatıldı;
kalan kısım hesap/satın alma ve hukuki karar.

- **P0-3 (ödeme):** `backend/app/payment_adapters.py` eklendi. `generic`
  adaptörü mevcut HMAC sözleşmesini korur; `stripe` adaptörü
  `Stripe-Signature: t=..,v1=..` imzasını doğrular ve
  `checkout.session.completed` / `invoice.paid` / `invoice.payment_succeeded`
  / `payment_intent.succeeded` olaylarını iç olaylara çevirir. Webhook ucu
  sağlayıcıyı `X-Harezmi-Payment-Provider` başlığından (yoksa
  `Stripe-Signature` varlığından) seçer; bilinmeyen sağlayıcı `422`, imza
  hatası `401`, sır yoksa `503` döner. `GET /api/web/payments/status` adaptör
  kataloğunu listeler. Adaptörü test edilmemiş sağlayıcı yayına çıkamaz
  (`OdemeAdaptoruKapsamiTestleri`).
- **Offsite yedek:** `backend/app/backup_offsite.py` + `backup --sync-offsite`.
  Kopyalama `rclone copy --checksum --immutable` (yalnızca `web_projects-*`),
  doğrulama `rclone check --one-way`; hata `status=error` + çıkış kodu `1`.
  Preflight uzak hedef tanımlıysa biçimi ve rclone ikili dosyasını denetler,
  tanımlı değilse bilgi satırı yazar. Testler sahte runner kullanır → CI'da
  rclone kurulumu gerekmez.
- **KVKK:** `GET /api/web/privacy/envanter` yedi kayıtlık işleme envanterini
  (amaç, dayanak, saklama, imha, işleyen dosya) döndürür; süreler ortamdan
  okunur. `test_privacy_inventory.py` kaynak dosyaların varlığını da doğrular,
  yani envanter "kaynağı olmayan bir söz" hâline gelemez. `kvkk@` kutusunun
  açılması hâlâ operasyonel iştir.
- **Lisans (LICENSE incelemesi girdisi):** `NOTICE.md` + `lisanslar.py`
  (`--check`). Envanter iki gerçek bulguyu ortaya çıkardı: `pymupdf`
  **AGPL-3.0** (tescilli lisansla uyum için Artifex ticari lisansı veya
  alternatif gerekli) ve `ifcopenshell` **LGPL-3.0** (değiştirilmeden, ayrı
  süreçte kullanım). Gerekçeler ve kapatma planları kod içinde
  (`KABUL_EDILEN_SAPMALAR`) ve `NOTICE.md` §3'te yazılı; gate testi kaydın
  gerekçesiz silinmesini engeller. Bu, hukuki incelemenin başlangıç girdisidir;
  karar hukuk/ürün sahibindedir.
- **Yayın katmanı:** `YayinKatmaniTestleri` (7 test) Caddyfile/compose/env
  örneğindeki güvenlik sözleşmesini kilitler: HSTS + `-Server`,
  `X-Harezmi-Gateway`/`X-Harezmi-User` enjeksiyonu, `header_up -Authorization`,
  uygulamanın yalnızca `127.0.0.1:8000`'de kalması, proxy'nin yalnızca 80/443
  açması, `${HAREZMI_GATEWAY_SECRET:?}` zorunluluğu, `.env` sırlarının depoya
  girmemesi. Sunucuya kurulum yine sizin tarafınızda; ama talimat sessizce
  bozulamaz.
- **Playwright e2e:** üçüncü senaryo eklendi (konfor motoru): form Türkçe
  etiketlerle açılıyor (ham `hava_sicakligi_c` görünmüyor), hesap sonrası uzman
  PDF düğmesi etkinleşiyor ve indirilen dosya `%PDF` + 2 KB'dan büyük.
- **Testler:** tam paket **355/355 OK** (298 sn); yayın kapısı **33/33**
  (8 sınıf); `lisanslar --check` çıkış kodu `0`; e2e yerelde **3/3**. GitHub
  Actions run #11 (`0214640`) dört işle yeşil: Python regresyon, yayın ön
  denetimi, tasarım DOM ve Playwright dumanı.

