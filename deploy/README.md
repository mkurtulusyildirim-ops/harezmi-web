# Yayına alma runbook'u (TLS + kimlik sınırı)

Bu dizin, uygulamayı internete açmak için gereken **tek eksik parçayı** tamamlar:
TLS sonlandırma ve kimlik doğrulama. Uygulamanın kendi oturum katmanı yoktur;
üretim modunda `X-Harezmi-Gateway` + `X-Harezmi-User` başlıklarını zorunlu tutar
(`backend/app/commercial.py`). Bu başlıkları **ters proxy** üretir.

```
İnternet ──443──▶ Caddy (TLS, basic_auth, başlık enjeksiyonu)
                        │  X-Harezmi-Gateway, X-Harezmi-User
                        ▼
                  mek:8000 (uvicorn, yalnızca iç ağ / 127.0.0.1)
                        │
                        ▼
                  mek_data (SQLite + şifreli yedekler, named volume)
```

> **Not:** GitHub Pages bu uygulamayı çalıştıramaz (statik hosting). Tanıtım
> sayfası GitHub Pages'te kalabilir; uygulama bir VPS'te çalışmalıdır.

## 1. Sunucu

- Ubuntu 24.04 (veya benzeri), 2 vCPU / 4 GB RAM / 40 GB disk (IFC/glTF
  yüklemeleri büyürse disk artırın).
- Docker Engine + Compose eklentisi.
- Güvenlik duvarı: `22, 80, 443` açık; başka port açmayın (uygulama zaten
  yalnızca `127.0.0.1:8000`'i dinler).

## 2. DNS

Alan adı kayıt sağlayıcınızda:

| Kayıt | Ad | Değer |
|---|---|---|
| A | `app.harezmi.com.tr` | VPS'in IPv4 adresi |
| A | `harezmi.com.tr` | Tanıtım sayfası nerede ise (ör. GitHub Pages) |

**Önemli:** Şu an `harezmi.com.tr` GitHub Pages IP'lerine
(`185.199.108.153`, `185.199.109.153`) bakıyor. Uygulamayı kök alan adında
yayınlayacaksanız bu kayıtları da VPS'e çevirin; alt alan adı kullanacaksanız
kök kaydı tanıtım sayfasında bırakın.

## 3. Uygulamayı hazırla

```bash
git clone https://github.com/mkurtulusyildirim-ops/harezmi-web.git
cd harezmi-web
cp .env.production.example .env.production
```

`.env.production` içinde doldurulması **zorunlu** alanlar:

```dotenv
HAREZMI_GATEWAY_SECRET=<64 hex>       # python -c "import secrets;print(secrets.token_hex(32))"
HAREZMI_BACKUP_ENCRYPTION=required
HAREZMI_BACKUP_PASSPHRASE=<en az 16 karakter; parola yöneticisinde saklayın>
MEK_ADMIN_USERS=<temel kimlik doğrulama kullanıcı adı>
HAREZMI_DOMAIN=app.harezmi.com.tr
HAREZMI_ACME_EMAIL=<izlenen e-posta>
HAREZMI_BASIC_AUTH=<kullanıcı adı> <bcrypt hash>
```

Basic auth parolasının hash'i (parola komut geçmişine yazılmasın diye `read`):

```bash
read -rsp 'Panel parolası: ' PANEL_PAROLA; echo
HASH=$(docker run --rm caddy:2 caddy hash-password --plaintext "$PANEL_PAROLA")
echo "HAREZMI_BASIC_AUTH=<kullanıcı> $HASH"   # çıktıyı .env.production'a yazın
unset PANEL_PAROLA
```

**Kritik:** `HAREZMI_BASIC_AUTH` kullanıcı adı ile `MEK_ADMIN_USERS` **birebir
aynı** olmalı; aksi halde giriş yapılır ama `/admin` 403 döner (fail-closed).

Erişim modeli (panelden de değiştirilebilir):

- `pilot` (varsayılan): yalnızca `MEK_PILOT_USERS` veya panelden onaylananlar.
  Tek kullanıcıyla başlıyorsanız bu modda kalın.
- `open`: kimliği doğrulanmış herkes ücretsiz planla girer. Halka açık lansman
  öncesi bilinçli bir karar olmalı.

## 4. Kapılar (trafik açmadan önce)

```bash
docker compose --env-file .env.production -f compose.pilot.yml build
docker compose --env-file .env.production -f compose.pilot.yml run --rm mek \
  python -m backend.app.preflight --strict
docker compose --env-file .env.production -f compose.pilot.yml run --rm mek \
  python -m backend.app.drill --json
```

`preflight --strict` çıkış kodu **0** olmalı (uyarılar kabul, hatalar değil).
`drill` 18 kontrolün tamamında geçmeli.


## 5. Başlat

```bash
docker compose --env-file .env.production \
  -f compose.pilot.yml -f deploy/compose.proxy.yml up -d --build
docker compose --env-file .env.production \
  -f compose.pilot.yml -f deploy/compose.proxy.yml ps
```

Doğrulama:

```bash
curl -fsS https://app.harezmi.com.tr/healthz     # {"status":"ok",...}
curl -fsS https://app.harezmi.com.tr/readyz      # backups.encryption.active=true
curl -s -o /dev/null -w '%{http_code}\n' https://app.harezmi.com.tr/   # 401
curl -s -u "$KULLANICI:$PANEL_PAROLA" -o /dev/null -w '%{http_code}\n' \
     https://app.harezmi.com.tr/                 # 200
```

`/healthz`, `/readyz` ve `/api/health` bilerek kimliksizdir (izleme içindir).

## 6. Yedekleme (cron)

```cron
# Her gün 03:15 — şifreli yedek (politika required; parola yoksa hata verir)
15 3 * * * cd /opt/harezmi-web && docker compose --env-file .env.production -f compose.pilot.yml exec -T mek python -m backend.app.backup --create >> /var/log/harezmi-backup.log 2>&1

# Her pazar 03:45 — tüm yedekleri doğrula; bozuk yedek çıkış kodu 1 üretir
45 3 * * 0 cd /opt/harezmi-web && docker compose --env-file .env.production -f compose.pilot.yml exec -T mek python -m backend.app.backup --verify >> /var/log/harezmi-backup.log 2>&1
```

- Cron çıkış kodunu e-posta/uyarı sistemine bağlayın; `--verify` bozuk yedekte
  **1** döner.
- Offsite kopya için ayrı disk/NAS bağlayıp `HAREZMI_BACKUP_OFFSITE_DIR` verin.
  Aynı diske kopya felaket senaryosunu karşılamaz.
- `HAREZMI_BACKUP_PASSPHRASE` kaybolursa yedekler **açılamaz**; parola
  yöneticisinde ve kapalı zarfta ayrıca saklayın.
- Geri yükleme tatbikatı: `docker compose ... run --rm mek python -m
  backend.app.backup --decrypt /app/data/backups/<dosya>.enc --out /tmp/x.sqlite3`
  ardından `PRAGMA integrity_check` + kayıt sayısı karşılaştırması.

## 7. Güncelleme ve geri alma

```bash
git pull --ff-only
docker compose --env-file .env.production -f compose.pilot.yml build
docker compose --env-file .env.production \
  -f compose.pilot.yml -f deploy/compose.proxy.yml up -d
```

Geri alma: `git checkout <önceki-sha>` + aynı `build`/`up -d` komutları. Veri
`mek_data` volume'ünde durur; imaj değişimi veriyi silmez.

## 8. Sorun giderme

| Belirti | Neden / çözüm |
|---|---|
| Herkes **401** | İstek Caddy'den geçmiyor ya da `X-Harezmi-Gateway` eşleşmiyor: `.env.production` içindeki sır ile uygulamanın gördüğü sır aynı olmalı. |
| Giriş var, sayfa **403** `pilot_access_required` | `pilot` modundasınız ve kullanıcı onaylı değil; `MEK_PILOT_USERS`'a ekleyin veya erişim modunu değiştirin. |
| `/admin` **403** | `MEK_ADMIN_USERS` basic auth kullanıcı adıyla birebir aynı değil. |
| `/readyz` **degraded**, `backup_encryption` hatası | `HAREZMI_BACKUP_ENCRYPTION=required` iken parola eksik/geçersiz; yedek üretilmez (fail-closed). |
| Hakediş PDF'i genel rapora düşüyor | İmajda `fonts-dejavu-core` yok (Dockerfile kurar) veya günlükteki `Hakediş PDF motoru başarısız` uyarısına bakın. |
| Sertifika alınamıyor | DNS VPS'e bakmıyor veya 80/443 kapalı; `docker compose logs caddy` çıktısına bakın. |

## 9. Doğrulanan sözleşme (bu depoda test edildi)

- `deploy/Caddyfile` `caddy validate` ile geçerlidir.
- Kimliksiz `/` → **401**; doğru basic auth → **200**; upstream `X-Harezmi-User`
  ve `X-Harezmi-Gateway` başlıklarını alır; `Authorization` başlığı uygulamaya
  taşınmaz.
- Kimliksiz `/healthz` → **200** (izleme).
- Uygulama kimliksiz isteği reddeder (401) ve onaysız kullanıcıyı 403 ile
  durdurur; bu davranış `python -m backend.app.drill` ile de doğrulanır.
