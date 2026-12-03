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

> **Hızlı yol:** Yayın günü adım adım ilerlemek için
> [YAYIN_GUNU.md](YAYIN_GUNU.md) ve `./deploy/yayina_al.sh` betiğini kullanın.
> Bu dosya ayrıntılı runbook'tur.

## 1. Sunucu

- Ubuntu 24.04 (veya benzeri), 2 vCPU / 4 GB RAM / 40 GB disk (IFC/glTF
  yüklemeleri büyürse disk artırın).
- Docker Engine + Compose eklentisi.
- Güvenlik duvarı: `22, 80, 443` açık; başka port açmayın (uygulama zaten
  yalnızca `127.0.0.1:8000`'i dinler).

## 2. DNS

Uygulama **kök alan adında** yayınlanır (`HAREZMI_DOMAIN=harezmi.com.tr`; `app.`
gibi bir ön ek yok). Alan adı kayıt sağlayıcınızda:

| Kayıt | Ad | Değer |
|---|---|---|
| A | `harezmi.com.tr` | VPS'in IPv4 adresi |
| CNAME | `www` | Tanıtım sayfasının adresi (ör. GitHub Pages) — isteğe bağlı |

**Dikkat:** `harezmi.com.tr` şu an GitHub Pages IP'lerine
(`185.199.108.153`, `185.199.109.153`) bakıyorsa tanıtım sayfası kökte duruyor
demektir. Kök A kaydını VPS'e çevirdiğinizde tanıtım sayfasını `www`'ye taşıyın
(GitHub Pages'te `www` için CNAME kullanın). Aynı adres hem tanıtım sayfası hem
uygulama olamaz.

`www.harezmi.com.tr`'yi de uygulamaya yönlendirmek isterseniz Caddyfile'daki site
adresine ekleyin — sertifika o ad için de alınır:

```caddy
{$HAREZMI_DOMAIN:harezmi.com.tr}, www.{$HAREZMI_DOMAIN:harezmi.com.tr} {
```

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
HAREZMI_DOMAIN=harezmi.com.tr
HAREZMI_ACME_EMAIL=<izlenen e-posta>
HAREZMI_BASIC_AUTH=<kullanıcı adı> $$2a$$14$$<bcrypt hash>
```

Hesap eklemek için betiği kullanın (parola üretir, hash'i üretir, `$$` kaçışını
uygular, boş yuvaya yazar):

```bash
python3 -m deploy.kullanici_ekle <kullanici>       # --liste / --sil de var
python3 -m deploy.kullanici_ekle <kullanici> --uygula   # + caddy'yi yeniler
```

**Neden `$$`?** Compose ortam dosyasındaki değerleri `${VAR}` gibi yorumlar;
bcrypt özetindeki `$k` parçası boş değişken sanılıp silinir ve giriş hep 401
döner. Her `$` karakteri `$$` olarak yazılır; Compose bunu tek `$`'a indirir.
`./deploy/yayina_al.sh --kapilar` bu hatayı yayına çıkmadan yakalar.

Elle hash gerekirse (parola komut geçmişine yazılmasın diye `read`):

```bash
read -rsp 'Panel parolası: ' PANEL_PAROLA; echo
HASH=$(printf '%s\n' "$PANEL_PAROLA" | docker run --rm -i caddy:2 caddy hash-password)
echo "HAREZMI_BASIC_AUTH=<kullanıcı> ${HASH//\$/\$\$}"   # çıktıyı .env.production'a yazın
unset PANEL_PAROLA
```

En fazla 6 hesap yuvası vardır (`HAREZMI_BASIC_AUTH`, `..._2` … `..._6`).
Her test kullanıcısına **ayrı** hesap açın: proje izolasyonu basic-auth
kullanıcı adına bağlıdır.

**Kritik:** `HAREZMI_BASIC_AUTH` kullanıcı adı ile `MEK_ADMIN_USERS` **birebir
aynı** olmalı; aksi halde giriş yapılır ama `/admin` 403 döner (fail-closed).

Erişim modeli (panelden de değiştirilebilir):

- `pilot` (varsayılan): yalnızca `MEK_PILOT_USERS` veya panelden onaylananlar.
  Tek kullanıcıyla başlıyorsanız bu modda kalın.
- `open`: kimliği doğrulanmış herkes ücretsiz planla girer. Halka açık lansman
  öncesi bilinçli bir karar olmalı.

## 4. Kapılar (trafik açmadan önce)

Tek komut (önerilen):

```bash
./deploy/yayina_al.sh --kapilar
```

Elle koşacaksanız:

```bash
docker compose --env-file .env.production -f compose.pilot.yml build
docker compose --env-file .env.production -f compose.pilot.yml run --rm mek \
  python -m backend.app.preflight
docker compose --env-file .env.production -f compose.pilot.yml run --rm mek \
  python -m backend.app.drill --json
```

`preflight` çıkış kodu **0** olmalı: HATA varsa 1 döner. `--strict` uyarıları
da hata sayar; yayın günü **kullanılmaz** (ör. izlenen bir KVKK adresi
uyarısı yüzünden kapı kapanmasın), uyarılar gözden geçirilir.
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
curl -fsS https://harezmi.com.tr/healthz     # {"status":"ok",...}
curl -fsS https://harezmi.com.tr/readyz      # backups.encryption.active=true
curl -s -o /dev/null -w '%{http_code}\n' https://harezmi.com.tr/   # 401
curl -s -u "$KULLANICI:$PANEL_PAROLA" -o /dev/null -w '%{http_code}\n' \
     https://harezmi.com.tr/                 # 200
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

- `deploy/Caddyfile`, Caddy **2.11.9** (`caddy validate` + `caddy adapt`) ile
  geçerlidir; ortam değişkenleri gerçek değerlerle ikame edilerek doğrulandı ve
  birden çok hesap (admin + test kullanıcısı) tek `basic_auth` bloğunda
  çözümlendi.
- `kullanici_ekle.py` ile üretilen bcrypt özeti gerçek bir Caddy örneğinde
  sınandı: kimliksiz → **401**, doğru parola → **200**, yanlış parola → **401**.
- Compose, `env_file` değerlerini de `${VAR}`/`$VAR` gibi yorumlar: tek `$`
  karakteri yendiği için (`$k` → boş) giriş hep 401 döner; bu yüzden her `$`
  yerine `$$` yazılır ve Compose bunu konteynere **tek** `$` olarak verir.
  `docker compose config` çıktısında `$$` görünmesi normaldir (Compose çıktıyı
  yeniden kaçırır); kontrol, tek `$`'lı bir değerin `$$`'a dönüşmesidir.
  `yayina_al.sh` kaçırılmamış `$` varsa yayına izin vermez.
- Kimliksiz `/` → **401**; doğru basic auth → **200**; upstream `X-Harezmi-User`
  ve `X-Harezmi-Gateway` başlıklarını alır; `Authorization` başlığı uygulamaya
  taşınmaz.
- Kimliksiz `/healthz` → **200** (izleme).
- Uygulama kimliksiz isteği reddeder (401) ve onaysız kullanıcıyı 403 ile
  durdurur; bu davranış `python -m backend.app.drill` ile de doğrulanır.

