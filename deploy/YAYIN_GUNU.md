# Yayın günü — hızlı yol (yaklaşık 30-40 dakika)

Ayrıntılı runbook: [deploy/README.md](README.md) · Operasyon ve geri alma:
[YAYIN_OPERASYON.md](../YAYIN_OPERASYON.md) · Kapı tanımları:
[tests/web/test_release_gate.py](../tests/web/test_release_gate.py)

## 0) Ön koşullar (bir kez)

- VPS: Ubuntu 24.04, 2 vCPU / 4 GB RAM / 40 GB disk.
- Docker Engine + `docker compose` eklentisi.
- Güvenlik duvarı: yalnızca `22, 80, 443`.
- DNS: `A buildmepai.com → <VPS IPv4>` (kök alan adı, `app.` ön eki yok). Yayından
  **önce** TTL'i 300'e düşürün; kayıt yayıldıktan sonra sertifika alınabilir.
  Doğrulama: `dig +short buildmepai.com`

## 1) Kodu ve sırları sunucuya taşı

```bash
sudo mkdir -p /opt/harezmi-web && sudo chown "$USER" /opt/harezmi-web
git clone https://github.com/mkurtulusyildirim-ops/harezmi-web.git /opt/harezmi-web
cd /opt/harezmi-web
```

`.env.production` **repoda tutulmaz** (sırlar içerir). Kendi makinenizden kopyalayın:

```bash
scp .env.production kullanici@SUNUCU:/opt/harezmi-web/.env.production
ssh kullanici@SUNUCU 'chmod 600 /opt/harezmi-web/.env.production'
```

Dosyada yayın için dolu olması gerekenler: `HAREZMI_GATEWAY_SECRET`,
`HAREZMI_BACKUP_PASSPHRASE`, `MEK_ADMIN_USERS`, `HAREZMI_DOMAIN`,
`HAREZMI_ACME_EMAIL`, `HAREZMI_BASIC_AUTH`.

`HAREZMI_ACME_EMAIL` **gerçekten okunan** bir kutu olmalı (ör. `admin@buildmepai.com`);
sertifika yenileme sorunlarında Let's Encrypt uyarısı yalnızca oraya gider.

## 2) Test kullanıcıları (her testçiye ayrı hesap)

İzolasyon basic-auth kullanıcı adına bağlıdır: `project_owners` tablosu projeyi
kullanıcıya yazar, kullanıcılar birbirinin projesini görmez. **Bu yüzden ortak
hesap kullanmayın.**

```bash
python3 -m deploy.kullanici_ekle --liste          # mevcut hesaplar
python3 -m deploy.kullanici_ekle test1            # parola üretir + yuvayı yazar
python3 -m deploy.kullanici_ekle test2
```

Yönetici parolası bilinmiyorsa (hash üretilmiş ama parola kaydedilmemişse) sıfırlayın:

```bash
python3 -m deploy.kullanici_ekle --sil admin
python3 -m deploy.kullanici_ekle admin --parola '<bildiğiniz-guclu-parola>' --uygula
```

Dosyada düz metin parola **saklanmaz** (yalnız bcrypt özeti); üretilen parolayı
testçiye iletin ve parola yöneticisine kaydedin.

Betik bcrypt özetini üretir (önce `bcrypt` modülü, yoksa
`docker run --rm -i caddy:2.10-alpine caddy hash-password`) ve Compose'un
`$` yorumlamasını önlemek için `$$` kaçışını kendisi uygular.

Hesapları etkinleştirmek için Caddy'yi yeniden oluşturun:

```bash
python3 -m deploy.kullanici_ekle test1 --uygula   # ekler ve caddy'yi yeniler
# veya sonradan:
docker compose --env-file .env.production -f compose.pilot.yml \
  -f deploy/compose.proxy.yml up -d caddy
```

## 3) Kapılar (trafik açmadan)

```bash
./deploy/yayina_al.sh --kapilar
```

Sırayla: ortam denetimi → hesap/kaçış denetimi → `compose config` → imaj
derleme → `preflight` (yapılandırma) → `drill` (18 erişim kontrolü).
Herhangi biri kırmızıysa **yayına çıkmayın**; çıktı hangi değişkenin sorunlu
olduğunu söyler.

## 4) Yayına al

```bash
./deploy/yayina_al.sh                # kapılar + up -d --build + duman testi
sudo ./deploy/yayina_al.sh --cron    # ek olarak günlük yedek cron'u kurar
```

Betik HTTPS'i 5 dakikaya kadar bekler; sonra kimliksiz `/` isteğinin **401**
döndüğünü doğrular (yayın korumasız kalmadı mı?).

## 5) İlk 10 dakika kontrol listesi

- [ ] `https://buildmepai.com` tarayıcıda kullanıcı/parola soruyor (401).
- [ ] Yönetici hesabıyla giriş → ana sayfa açılıyor.
- [ ] `/admin` paneli açılıyor (basic-auth adı = `MEK_ADMIN_USERS`).
- [ ] Yeni proje + IFC yükleme + rapor üretimi çalışıyor.
- [ ] `test1` hesabıyla giriş → yöneticinin projesini **görmüyor** (izolasyon).
- [ ] `curl -fsS https://buildmepai.com/readyz` → `status: ok`,
      `backups.encryption.active: true`.
- [ ] `docker compose ... logs caddy | grep -i error` → sertifika hatası yok.

## 6) Yedek ve geri yükleme

```bash
# Elle yedek + durum
docker compose --env-file .env.production -f compose.pilot.yml \
  exec -T mek python -m backend.app.backup --create
docker compose --env-file .env.production -f compose.pilot.yml \
  exec -T mek python -m backend.app.backup --status
```

- `--cron` kurulduysa: `/etc/cron.d/harezmi-yedek` (03:15 yedek, pazar 03:45
  doğrulama). Cron çıktısını izleyin: `/var/log/harezmi-yedek.log`.
- Offsite kopya şart: ayrı disk/NAS bağlayıp `HAREZMI_BACKUP_OFFSITE_DIR` verin.
- `HAREZMI_BACKUP_PASSPHRASE` kaybolursa yedekler **açılamaz**.

## 7) Sorun giderme (en sık 5 durum)

| Belirti | Neden / çözüm |
|---|---|
| Herkes **401** | (a) `X-Harezmi-Gateway` sırrı iki tarafta farklı, (b) basic-auth hash'i `.env.production` içinde tek `$` ile yazılmış (Compose siler). `./deploy/yayina_al.sh --kapilar` bunu yakalar. |
| Giriş var ama **403** `pilot_access_required` | `HAREZMI_ACCESS_MODE=pilot` ve kullanıcı onaylı değil. Test için `open`, ya da `MEK_PILOT_USERS`'a ekleyin. |
| `/admin` **403** | Basic-auth kullanıcı adı `MEK_ADMIN_USERS` ile birebir aynı değil. |
| Sertifika alınamıyor | DNS bu sunucuya bakmıyor: `dig +short buildmepai.com` → VPS IP'si olmalı (TTL 300'e düşürüp bekleyin) veya 80/443 kapalı; `docker compose ... logs caddy`. |
| `/readyz` **degraded** | `HAREZMI_BACKUP_ENCRYPTION=required` iken parola/kütüphane eksik; yedek üretilmez (fail-closed). |

## 8) Geri alma

```bash
git checkout <önceki-sha>
docker compose --env-file .env.production -f compose.pilot.yml build
docker compose --env-file .env.production \
  -f compose.pilot.yml -f deploy/compose.proxy.yml up -d
```

Veri `mek_data` volume'ünde durur; imaj değişimi veriyi silmez.
