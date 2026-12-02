# Harezmi MEK · Yayın Operasyon Kılavuzu

Bu kılavuzun amacı, uygulamayı `https://harezmi.com.tr` adresinde güvenli biçimde
yayına almak ve yayın sonrası yedekleme/geri yükleme, izleme ve geri alma
adımlarını tek bir yerde toplamak. Komutlar Ubuntu/Debian tabanlı bir sunucu ve
Docker Compose varsayar; Windows'ta yalnızca sözdizimi (`Copy-Item`,
`Invoke-WebRequest`) değişir.

Sunucuda kök dizin olarak `/srv/harezmi` kullanılır. Kendi yolunuzu kullanıyorsanız
komutlardaki yolu güncelleyin.

## 0. Yayın öncesi zorunlu kararlar

| # | Karar | Durum |
|---|---|---|
| 1 | Lisans türü | `LICENSE` eklendi (tescilli/ticari). Hukuki inceleme önerilir. |
| 2 | Uzak depo (`origin`) | Tanımlı: `github.com/mkurtulusyildirim-ops/harezmi-web`; ilk push `2.12.2026`. CI yeşil: `fc71771`, `58a576f` (run #8) ve `c5f3fc5` (run #9) koşuları başarılı. |
| 3 | Alan adı + DNS | `harezmi.com.tr` (A/AAAA), `harezmi.com` yönlendirme. |
| 4 | TLS sonlandırma | Caddy/nginx; sertifika iki adı da kapsar. |
| 5 | Oturum/gateway katmanı | `X-Harezmi-Gateway` + `X-Harezmi-User` başlıklarını üreten katman. |
| 6 | KVKK kutusu | `kvkk@harezmi.com.tr` gerçekten izlenen bir kutu olmalı. |
| 7 | Ödeme sağlayıcısı | Sağlayıcı adaptörü + webhook imzası. |
| 8 | Offsite yedek hedefi | Ayrı disk, NAS veya rclone ile senkronize nesne deposu. |

## 1. Ortam dosyası

```bash
cd /srv/harezmi
cp .env.production.example .env.production
# Sırları üretin (aynı değer site/gateway katmanına da girilir):
openssl rand -hex 32   # HAREZMI_GATEWAY_SECRET
openssl rand -hex 32   # HAREZMI_PAYMENT_SECRET (ödeme satılacaksa)
chmod 600 .env.production
```

``.env.production`` içinde mutlaka doldurulacaklar:

- `HAREZMI_MODE=production`
- `HAREZMI_GATEWAY_SECRET` (en az 32 rastgele karakter)
- `MEK_ADMIN_USERS` (platform kullanıcı kimliği; e-posta değil)
- `MEK_PILOT_USERS` **veya** panelden `access_mode=open`
- `HAREZMI_PRIVACY_CONTACT`, `HAREZMI_PRIVACY_CONTROLLER`, `HAREZMI_PRIVACY_VERSION`
- `HAREZMI_BACKUP_OFFSITE_DIR` (yerel yedek dizininden farklı olmalı)

Sırları kabuk geçmişine yazmamak için üretimi başka bir makinede yapıp dosyaya
elle taşıyabilirsiniz.

## 2. Yayın kapısı: ön denetim

```bash
docker compose -f compose.pilot.yml run --rm mek python -m backend.app.preflight
```

Kurallar:

- `HATA` varsa **yayına çıkmayın**; çıkış kodu `1` olur.
- `UYARI` beklenen durumlar olabilir (ör. ödeme kapalı). Yayın kapısını sıkı
  tutmak için `--strict` kullanın: uyarı da hata sayılır.
- Denetim kalıcı veri yazmaz; veritabanını salt-okunur açar, yedek dizinlerine
  geçici bir dosya yazıp siler.

CI veya yayın betiğinde:

```bash
python -m backend.app.preflight --strict --json > preflight.json
```

## 3. DNS ve TLS

1. DNS: `harezmi.com.tr` ve `www.harezmi.com.tr` için A/AAAA kaydı; `harezmi.com`
   için aynı hedefe yönlendirme (CNAME veya A).
2. Gateway katmanı `127.0.0.1:8080`, uygulama `127.0.0.1:8000` üzerinde dinler;
   8000 numaralı port **internete açılmaz**.
   > Site/gateway katmanı henüz yoksa `deploy/` dizini aynı işi yapar:
   > `deploy/Caddyfile` TLS'i sonlandırır, `basic_auth` ile kimliği doğrular ve
   > uygulamanın beklediği `X-Harezmi-Gateway` + `X-Harezmi-User` başlıklarını
   > enjekte eder (`deploy/README.md`; doğrulanmış 401/200 sözleşmesi §9).
3. Caddy örneği (README_WEB.md “Alan adı ve TLS” bölümünde tam metin):

```caddy
harezmi.com {
    redir https://harezmi.com.tr{uri} permanent
}
harezmi.com.tr, www.harezmi.com.tr {
    encode zstd gzip
    reverse_proxy 127.0.0.1:8080
}
```

4. nginx kullanıyorsanız `client_max_body_size 32m;`, `proxy_read_timeout 300s;`
   ve `proxy_set_header X-Forwarded-Proto $scheme;` ayarlarını unutmayın.
5. `Strict-Transport-Security` başlığını proxy katmanında verin; uygulama HSTS
   yazmaz.

## 4. İlk kurulum ve doğrulama

```bash
docker compose -f compose.pilot.yml up -d --build
docker compose -f compose.pilot.yml ps
curl -fsS http://127.0.0.1:8000/healthz
curl -fsS http://127.0.0.1:8000/readyz
```

Beklenen: `healthz` → `status: ok`; `readyz` → `status: ok` ve `backups.status: ok`.
`readyz` `degraded` dönerse son yedek 48 saatten eski, bozuk veya offsite kopyası
eksik demektir; §5'i uygulayın.

Gateway tatbikatı (fail-closed kanıtı):

```bash
# Başlıksız istek 401 dönmeli:
curl -s -o /dev/null -w '%{http_code}\n' https://harezmi.com.tr/api/web/catalog
# Gateway başlıklarıyla 200/403 dönmeli (kullanıcı yetkisine göre):
curl -s -o /dev/null -w '%{http_code}\n' \
  -H "X-Harezmi-Gateway: $HAREZMI_GATEWAY_SECRET" -H 'X-Harezmi-User: platform-admin' \
  https://harezmi.com.tr/api/web/catalog
```

Bu iki komutun çıktısını yayın kaydına ekleyin. Tam tatbikat tek komutla
çalışır ve yukarıdaki adımların hepsini (ayrıca pilot/yönetici sınırlarını,
statik dosyaları ve ödeme imzasını) kapsar:

```bash
# Uygulamanın içinden, üretim ortam değişkenleriyle (fikstür kimlikler üretir):
python -m backend.app.drill --json > drill.json
# Çalışan kuruluma karşı (süreç başlatmaz, hiçbir şey yazmaz):
python -m backend.app.drill --base-url https://harezmi.com.tr --json > drill.json
```

Çıkış kodu `0` değilse `drill.json` içindeki `HATA` satırları yayına engeldir.

## 5. Yedekleme

Uygulama her açılışta günde en fazla bir otomatik yedek alır (`web_projects-YYYY-MM-DD.sqlite3`
+ `.sha256`). Güvenilir günlük yedek için zamanlanmış görev şarttır:

```cron
# /etc/cron.d/harezmi-backup
15 3 * * * root cd /srv/harezmi && docker compose -f compose.pilot.yml exec -T mek \
  python -m backend.app.backup --create >> /var/log/harezmi-backup.log 2>&1
45 3 * * 0 root cd /srv/harezmi && docker compose -f compose.pilot.yml exec -T mek \
  python -m backend.app.backup --verify >> /var/log/harezmi-backup.log 2>&1
```

`--verify` çıkış kodu `0` değilse alarm üretin: şifreli yedek parolasız
açılamıyorsa, checksum uyuşmuyorsa veya SQLite bütünlüğü bozuksa araç
`status=error` ile `1` döner. Argümansız kullanım son yedekleri topluca denetler.

Offsite kopya: `compose.pilot.yml` yalnızca `mek_data` volume'ünü tanımlar. Ayrı
bir disk/NAS hedefi için servise bind mount ekleyin ve `.env.production` içinde
yolu verin:

```yaml
    volumes:
      - mek_data:/app/data
      - /mnt/offsite/harezmi-backups:/mnt/offsite/harezmi-backups
```

```dotenv
HAREZMI_BACKUP_OFFSITE_DIR=/mnt/offsite/harezmi-backups
```

Bağlama noktası **önceden var olmalıdır**: preflight takılı olmayan bir yolu hata
sayar ve dizini kendisi oluşturmaz (aksi halde yedek sessizce yerel diske yazılır).

rclone kullanıyorsanız hedefi yerel bir dizine bağlayıp (`rclone mount`) yolu aynı
şekilde verin; yedek yazıldıktan sonra ayrı bir cron ile uzak depoya senkronlayın.
`HAREZMI_BACKUP_OFFSITE_DIR` yerel yedek diziniyle **aynı olamaz**; preflight bunu
hata olarak raporlar.

### 5.1 Yedek şifreleme (önerilen: `required`)

Yedekler müşteri IFC/glTF modellerini (`bim_models.original`), ses profillerini ve
serbest metni taşır. Offsite hedefi bağlamadan önce şifrelemeyi açın:

```dotenv
HAREZMI_BACKUP_ENCRYPTION=required
HAREZMI_BACKUP_PASSPHRASE=<en az 16 karakter, rastgele>
```

- Parolayı `.env.production` dışında bir parola yöneticisinde de saklayın; kaybı
  yedeklerin açılamaması demektir, geri alma yolu yoktur.
- `required` iken parola veya `cryptography` eksikse yedek **üretilmez**: preflight
  `error` verir (`--strict` kapıyı kapatır), `/readyz` `degraded` döner, yönetici
  elle yedek isteği `503` alır. Düz metin yedek sessizce offsite'e çıkmaz.
- Şifreli yedek adı `web_projects-*.sqlite3.enc` olur; `.sha256` sidecar'ı şifreli
  metni doğrular. `--verify` ve `--restore` parolayı ortamdan okur, dosyayı kendisi
  çözer ve geçici düz metni iş bitince siler.
- Yalnızca inceleme için düz metin kopya gerekirse:

  ```bash
  docker compose -f compose.pilot.yml exec -T mek \
    python -m backend.app.backup --decrypt /app/data/backups/web_projects-....sqlite3.enc --out /tmp/yedek.sqlite3
  ```

  Bu dosyayı iş bitince silin; offsite'e kopyalamayın.
- Parola değişirse eski yedekler eski parolayla açılır. Rotasyondan önce yeni
  parolayla tam bir yedek alıp `--verify` ile doğrulayın; eski dosyalar
  `HAREZMI_BACKUP_KEEP_DAYS` dolunca budanır.
- `cryptography` paketi `requirements-web.txt` içindedir; konteyner imajını
  güncellemeden şifrelemeyi açmayın.
- Şifreleme yedeği belleğe alır (mevcut checksum adımı da öyle). Yüzlerce MB'lık
  IFC veritabanlarında yedek anında bellek kullanımı artar; cron saatini buna
  göre seçin ve konteyner bellek sınırını izleyin.

Durum ve doğrulama:

```bash
docker compose -f compose.pilot.yml exec -T mek python -m backend.app.backup --status
docker compose -f compose.pilot.yml exec -T mek python -m backend.app.backup --verify
```

`/readyz` yedeği otomatik denetler: son yedek 48 saatten eski, bozuk veya offsite
kopyası eksikse `degraded` döner.

## 6. Aylık geri yükleme tatbikatı

Amaç: yedeğin gerçekten açılabildiğini ve geri dönüş yolunun çalıştığını kanıtlamak.
Üretimde bakım penceresi açın (kullanıcı trafiği düşükken).

1. Son yedeği seçin ve doğrulayın:
   ```bash
   docker compose -f compose.pilot.yml exec -T mek python -m backend.app.backup --status
   docker compose -f compose.pilot.yml exec -T mek python -m backend.app.backup \
     --verify /app/data/backups/web_projects-YYYY-MM-DD.sqlite3
   ```
2. Servisi durdurun (yazma trafiği kapansın):
   ```bash
   docker compose -f compose.pilot.yml stop mek
   ```
3. Geri yükleyin. Araç önce mevcut veritabanını `web_projects-pre-restore-*.sqlite3`
   olarak saklar, kopyayı yeniden doğrular ve atomik olarak değiştirir:
   ```bash
   docker compose -f compose.pilot.yml run --rm mek python -m backend.app.backup \
     --restore /app/data/backups/web_projects-YYYY-MM-DD.sqlite3
   ```
4. Servisi başlatıp doğrulayın:
   ```bash
   docker compose -f compose.pilot.yml start mek
   curl -fsS http://127.0.0.1:8000/readyz
   ```
   `projects` sayısını yedekteki sayıyla karşılaştırın.
5. Tatbikat kaydı (yayın günlüğüne ekleyin):

   | Tarih | Yedek dosyası | Süre | Proje sayısı | Güvenlik kopyası | Sonuç |
   |---|---|---|---|---|---|
   |  |  |  |  |  |  |

Bozuk yedek seçilirse araç canlı veriye dokunmadan `ValueError`/JSON hatası verir
ve çıkış kodu `1` olur; bu davranış `tests/web/test_backup_restore.py` ile
otomatikleştirilmiştir.

## 7. Ödeme webhook'u

Sağlayıcı adaptörü, sağlayıcının imzasını doğrulayıp aşağıdaki sözleşmeye
dönüştürmelidir (uygulama tarafı hazır):

- `POST /api/web/payments/webhook`
- `X-Harezmi-Payment-Timestamp: <unix saniye>` ve
  `X-Harezmi-Payment-Signature: sha256=HMAC_SHA256(HAREZMI_PAYMENT_SECRET, timestamp + "." + raw_body)`
- Zaman toleransı: `HAREZMI_PAYMENT_TOLERANCE_SECONDS` (varsayılan 300 sn)
- Gövde (JSON): `event_id` (≥8 karakter), `event_type` (`subscription.paid`,
  `subscription.renewed` veya `payment.succeeded`), `user_id`, `plan`,
  `expires` (ISO tarih), `amount_kurus` (>0, yalnızca TRY), `provider`
- Aynı `event_id` ikinci kez abonelik/kota üretmez (idempotent); tutar ve plan
  doğrulaması `commercial.activate_verified_payment` içinde yeniden yapılır.

`HAREZMI_PAYMENT_SECRET` boş/`REPLACE_` ile başlıyorsa webhook `503` döner ve
abonelik satışı kapalı kalır. Devreye alırken: sırrı `.env.production` ve
sağlayıcı panelinde aynı yapın, `preflight` çıktısında `payment_secret` satırının
`TAMAM` olduğunu görün, sağlayıcının test modunda bir olay gönderip
`payment_events` tablosuna tek satır düştüğünü doğrulayın.

## 8. KVKK işletimi

- `kvkk@harezmi.com.tr` kutusunu açın ve izleyin; `HAREZMI_PRIVACY_CONTACT`
  değerini gerçek kutuya bağlayın (preflight varsayılan değeri uyarı olarak işaretler).
- `GET /api/web/privacy` sorumlu, saklama süreleri ve haklar özetini döndürür;
  sürüm değiştiğinde `HAREZMI_PRIVACY_VERSION` güncellenir.
- Silme talebi: `DELETE /api/web/account` + `X-Harezmi-Confirm: DELETE-MY-DATA`.
  Kullanıcının projeleri, ses profili, kota/yetki kayıtları silinir; yalnızca
  yasal muhasebe kaydı `payment_events` (olay + kullanıcı kimliği) tutulur.
- Ses profili: `HAREZMI_VOICE_CONSENT_REQUIRED=true` (varsayılan) ve
  `HAREZMI_VOICE_RETENTION_DAYS=180`. Bu veri biyometrik sertifika değildir;
  pazarlama metinlerinde “kimlik doğrulama” olarak sunulmamalıdır.
- Yönetici panelinden kullanıcı bazlı purge: `/admin` → kullanıcı işlemleri
  (`storage.purge_user_data`).

## 9. İzleme ve günlükler

- Dış izleme (uptime servisi veya başka bir makine):
  - `GET /healthz` her 60 saniyede bir; 3 ardışık hatada alarm.
  - `GET /readyz` her 5 dakikada bir; `status != ok` ise alarm (veritabanı veya
    yedek sorunu).
  - `/healthz` gateway gerektirmez; `/api/health` süreç içi metrikleri döndürür.
- Günlükler: `HAREZMI_LOG_DIR` (varsayılan `data/logs`) altında döndürmeli
  erişim/uygulama günlükleri. Boyut/sayı: `HAREZMI_LOG_MAX_BYTES`,
  `HAREZMI_LOG_BACKUP_COUNT`. Her istek `X-Request-ID` ile izlenebilir.
- Yönetici metrikleri: `GET /api/web/admin/metrics` (istek sayısı, hata oranı,
  gecikme özeti). Disk kullanımı ve yedek günlüğü (`/var/log/harezmi-backup.log`)
  için de alarm kurun.
- Günlüklerde gövde, parola veya dosya içeriği tutulmaz; KVKK açısından ham
  istek gövdesi loglayan ara katman eklemeyin.

## 10. Geri alma (rollback) ve olay müdahalesi

1. **Sürüm geri alma:** önceki sürüm etiketini/commit'ini çıkarıp yeniden derleyin.
   ```bash
   cd /srv/harezmi && git fetch --all && git checkout <onceki-etiket>
   docker compose -f compose.pilot.yml up -d --build
   curl -fsS http://127.0.0.1:8000/healthz
   ```
2. **Veri geri alma:** yeni sürüm şemayı bozduysa §6 adımlarını uygulayın;
   geri yükleme öncesi güvenlik kopyası otomatik alınır.
3. **Gateway/sır hatası:** uygulama fail-closed davranır; 401 artışında önce
   gateway katmanının `X-Harezmi-Gateway` başlığını gönderdiğini doğrulayın.
   Sır rotasyonu yapılacaksa `.env.production` ve site katmanı **aynı anda**
   güncellenmelidir; aksi halde tüm istekler 401 döner.
4. **Olay kaydı:** tarih/saat, etkilenen sürüm, belirti, ilk müdahale, kök neden,
   kalıcı düzeltme. Tekrarlayan olaylar için test ekleyin (`tests/web`).

## 11. Sürekli entegrasyon

`.github/workflows/ci.yml` dört iş çalıştırır: Python testleri (`unittest`),
**yayın ön denetimi** (fixture üretim ortamıyla `preflight --strict`, ardından
`drill --json` ile fail-closed erişim tatbikatı; boş gateway sırrının ve takılı
olmayan offsite dizinin hata verdiğini doğrular), tasarım/DOM denetimi ve
Playwright tarayıcı testleri. Uzak depo tanımlıdır; yeni bir klonda:

```bash
git remote -v                     # origin tanımlı mı?
git push -u origin main           # değilse: git remote add origin <URL>
```

CI yeşil olmadan yayına almayın; yerelde aynı kapılar:

```bash
python -m compileall -q backend tests
python -m backend.app.preflight --strict   # üretim ortam değişkenleriyle
python -m backend.app.drill                # fail-closed erişim tatbikatı
python -m unittest discover -s tests/web -p 'test_*.py'   # 293 test
python -m unittest tests.web.test_release_gate -v         # 14 test (uygunluk kapısı)
npx playwright test --config tests/e2e/playwright.config.js
```

## 12. Yayın kontrol listesi

Yayından önce sırayla işaretleyin:

- [ ] `LICENSE` gözden geçirildi (tescilli lisans; hukuki danışma önerilir).
- [ ] `.env.production` dolu, `chmod 600`, sırlar rastgele ve yalnızca iki katmanda.
- [ ] `python -m backend.app.preflight --strict` çıkış kodu `0`.
- [ ] DNS `harezmi.com.tr` + `www` + `harezmi.com` yönlendirmesi çözülüyor.
- [ ] TLS sertifikası geçerli; HTTP → HTTPS yönlendirmesi ve HSTS açık.
- [ ] Port 8000 internete kapalı; yalnızca loopback ve gateway erişiyor.
- [ ] Başlıksız istek `401`, gateway başlıklı istek `200`; `python -m backend.app.drill
  --base-url https://harezmi.com.tr` çıkış kodu `0` (tatbikat çıktısı kayıtlı).
- [ ] `/healthz` ve `/readyz` `ok`; dış izleme alarmları kurulu.
- [ ] Günlük yedek cron'u kurulu; `--verify` haftalık; offsite kopya doğrulandı.
- [ ] `HAREZMI_BACKUP_ENCRYPTION=required` + `HAREZMI_BACKUP_PASSPHRASE` (≥16
  karakter) ayarlandı; üretilen yedek `*.sqlite3.enc` ve `--verify` temiz (§5.1).
- [ ] Aylık geri yükleme tatbikatı takvime eklendi ve bir kez çalıştırıldı.
- [ ] `/admin` yalnızca `MEK_ADMIN_USERS` kimlikleriyle açılıyor; yönetici
  olmayan kullanıcı `403` alıyor.
- [ ] Ücretsiz plan (`free`, 0 TL) panelde mevcut ve silinemiyor.
- [ ] KVKK kutusu izleniyor; `privacy` uçları doğru sorumlu/iletişim döndürüyor.
- [ ] Ödeme satılacaksa webhook test olayı işlendi; satılmıyorsa
  `payments_enabled=false` beklenen durum olarak kayda geçti.
- [ ] `UYGUNLIK_KAYDI.md` kaynakla senkron (`python backend/core/uygunluk_kaydi.py`);
  `python -m unittest tests.web.test_release_gate -v` **19/19 OK** — katalogda
  `belirsiz` standart yok, her motorun doğrulama testi ve uzman PDF üreticisi var.
- [ ] CI yeşil (Python + DOM + Playwright).

## 13. Bilinen açık kalemler

| Kalem | Durum |
|---|---|
| Uzak depo / CI ilk çalıştırma | `origin` tanımlı ve CI yeşil: `fc71771` + `58a576f` (run #8) + `c5f3fc5` (run #9) başarılı — Python regresyon (299 test + yük dumanı), yayın ön denetimi, tasarım DOM ve Playwright duman işleri geçti |
| Alan adı satın alma ve DNS | Sizin işlemleriniz |
| TLS + gateway dağıtımı | Sunucu erişimi gerekiyor |
| Offsite yedek deposu (NAS/rclone) | Kurulum ve aylık doğrulama |
| Ödeme sağlayıcı adaptörü | Sağlayıcı seçimi + webhook dönüştürücüsü |
| `kvkk@harezmi.com.tr` kutusu | Açılacak ve izlenecek |
| LICENSE hukuki incelemesi | Tescilli lisans taslağı hazır |


