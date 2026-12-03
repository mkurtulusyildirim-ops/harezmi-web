#!/usr/bin/env bash
# Harezmi MEK — tek komutla yayına alma (sunucuda, depo kökünde çalıştırın).
#
#   ./deploy/yayina_al.sh              # kapılar + derle + başlat + duman testi
#   ./deploy/yayina_al.sh --kapilar    # yalnızca kapılar (trafik açmadan denetim)
#   ./deploy/yayina_al.sh --cron       # yayına al + günlük yedek cron'unu kur
#
# Kapılar sırayla: ortam dosyası denetimi → hesap/kaçış denetimi → compose
# doğrulama → imaj derleme → preflight (yapılandırma) → drill (erişim tatbikatı,
# 18 kontrol) → başlatma → HTTPS sağlık beklemesi → duman testi (kimliksiz istek
# 401 dönmeli).
set -euo pipefail

KOK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$KOK"

ENV_DOSYASI=".env.production"
DC=(docker compose --env-file "$ENV_DOSYASI" -f compose.pilot.yml -f deploy/compose.proxy.yml)
YUVA_ADLARI=(HAREZMI_BASIC_AUTH HAREZMI_BASIC_AUTH_2 HAREZMI_BASIC_AUTH_3 \
             HAREZMI_BASIC_AUTH_4 HAREZMI_BASIC_AUTH_5 HAREZMI_BASIC_AUTH_6)
CRON_KUR=0
SADECE_KAPILAR=0

for arg in "$@"; do
  case "$arg" in
    --cron) CRON_KUR=1 ;;
    --kapilar) SADECE_KAPILAR=1 ;;
    -h|--help) sed -n '2,11p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "Bilinmeyen seçenek: $arg" >&2; exit 2 ;;
  esac
done

bilgi() { printf '\n== %s\n' "$*"; }
uyari() { printf 'UYARI: %s\n' "$*" >&2; }
hata() { printf '\nHATA: %s\n' "$*" >&2; exit 1; }

env_deger() {
  local anahtar="$1" satir
  satir="$(grep -m1 -E "^${anahtar}=" "$ENV_DOSYASI" || true)"
  printf '%s' "${satir#*=}"
}

bilgi "1/7 Ortam denetimi"
command -v docker >/dev/null || hata "docker bulunamadı (Docker Engine kurulu mu?)."
docker compose version >/dev/null 2>&1 || hata "docker compose eklentisi yok."
[[ -f "$ENV_DOSYASI" ]] || hata "$ENV_DOSYASI yok. Önce: cp .env.production.example $ENV_DOSYASI"
chmod 600 "$ENV_DOSYASI" 2>/dev/null || uyari "$ENV_DOSYASI izinleri değiştirilemedi."
command -v curl >/dev/null || uyari "curl yok; duman testi atlanacak (apt install -y curl)."

[[ "$(env_deger HAREZMI_MODE)" == "production" ]] || hata "HAREZMI_MODE=production olmalı."
SIR="$(env_deger HAREZMI_GATEWAY_SECRET)"
[[ "${#SIR}" -ge 32 ]] || hata "HAREZMI_GATEWAY_SECRET en az 32 karakter olmalı."
PAROLA="$(env_deger HAREZMI_BACKUP_PASSPHRASE)"
[[ "${#PAROLA}" -ge 16 ]] || hata "HAREZMI_BACKUP_PASSPHRASE en az 16 karakter olmalı."
[[ -n "$(env_deger HAREZMI_BACKUP_ENCRYPTION)" ]] || hata "HAREZMI_BACKUP_ENCRYPTION boş."
[[ -n "$(env_deger MEK_ADMIN_USERS)" ]] || hata "MEK_ADMIN_USERS boş (/admin kapalı kalır)."
ALAN="$(env_deger HAREZMI_DOMAIN)"
[[ -n "$ALAN" ]] || hata "HAREZMI_DOMAIN boş."
if getent hosts "$ALAN" >/dev/null 2>&1; then
  COZUM="$(getent hosts "$ALAN" | awk '{print $1}' | head -n1)"
  bilgi "   DNS: $ALAN → $COZUM"
  YEREL_IPLER="$(hostname -I 2>/dev/null || true)"
  if [[ -n "$YEREL_IPLER" ]] && ! printf '%s\n' $YEREL_IPLER | grep -qx "$COZUM"; then
    uyari "$ALAN $COZUM adresine bakıyor; bu sunucunun IP'lerinden biri değil. Kök alan adı hâlâ tanıtım sayfasına (ör. GitHub Pages) bakıyor olabilir; TLS sertifikası alınamaz."
  fi
else
  uyari "$ALAN çözümlenemiyor; TLS sertifikası alınamaz (A kaydını VPS IP'sine verin)."
fi

bilgi "2/7 Hesap ve kaçış denetimi (bcrypt: her \$ yerine \$\$)"
YONETICI_LISTESI="$(env_deger MEK_ADMIN_USERS)"
HESAP_SAYISI=0
YONETICI_ESLESTI=0
for yuva in "${YUVA_ADLARI[@]}"; do
  deger="$(env_deger "$yuva")"
  [[ -z "$deger" ]] && continue
  HESAP_SAYISI=$((HESAP_SAYISI + 1))
  hesap="${deger%% *}"
  [[ "$deger" == *' '?* ]] || hata "$yuva biçimi hatalı; beklenen: \"kullanici hash\"."
  if [[ "${deger//\$\$/}" == *'$'* ]]; then
    hata "$yuva içinde tek '\$' var. Compose bunu değişken sanıp siler ve giriş 401 döner. Her '\$' yerine '\$\$' yazın; hesabı elle düzenlemek yerine: python -m deploy.kullanici_ekle <kullanici>"
  fi
  [[ "$deger" == *' $$2'* ]] || hata "$yuva bcrypt özeti içermiyor (\"\$\$2a\$\$\" beklenir). Hesabı yeniden ekleyin: python -m deploy.kullanici_ekle <kullanici>"
  if [[ ",$YONETICI_LISTESI," == *",$hesap,"* ]]; then
    YONETICI_ESLESTI=1
    bilgi "   $yuva → $hesap (yönetici)"
  else
    bilgi "   $yuva → $hesap"
  fi
done
[[ "$HESAP_SAYISI" -ge 1 ]] || hata "Hiç basic-auth hesabı yok; kimse giriş yapamaz."
[[ "$YONETICI_ESLESTI" == "1" ]] || hata "Tanımlı hesapların hiçbiri MEK_ADMIN_USERS ($YONETICI_LISTESI) içinde değil; /admin paneline kimse giremez. Adları birebir eşleyin."

bilgi "3/7 Compose doğrulama"
"${DC[@]}" config --quiet || hata "compose yapılandırması geçersiz."

bilgi "4/7 İmaj derleme"
"${DC[@]}" build

bilgi "5/7 Yapılandırma kapısı (preflight)"
"${DC[@]}" run --rm --no-deps mek python -m backend.app.preflight \
  || hata "preflight HATA verdi; ayrıntı için yukarıdaki çıktıya bakın."

bilgi "6/7 Erişim tatbikatı (drill, 18 kontrol)"
"${DC[@]}" run --rm --no-deps mek python -m backend.app.drill \
  || hata "drill başarısız; kimlik/izolasyon davranışı beklendiği gibi değil."

if [[ "$SADECE_KAPILAR" == "1" ]]; then
  bilgi "Kapılar temiz. Trafiği açmak için: ./deploy/yayina_al.sh"
  exit 0
fi

bilgi "7/7 Başlatma ve duman testi"
"${DC[@]}" up -d --build
printf 'HTTPS hazır olması bekleniyor: https://%s\n' "$ALAN"
HAZIR_OLDU=0
for deneme in $(seq 1 60); do
  if command -v curl >/dev/null && curl -fsS --max-time 10 "https://$ALAN/healthz" >/dev/null 2>&1; then
    bilgi "   healthz OK (deneme $deneme)"
    HAZIR_OLDU=1
    break
  fi
  sleep 5
done
[[ "$HAZIR_OLDU" == "1" ]] || hata "5 dakikada HTTPS yanıtı yok. 'docker compose logs --tail=80 caddy' çıktısına bakın (DNS/TLS)."

if command -v curl >/dev/null; then
  kod() { curl -s -o /dev/null -w '%{http_code}' --max-time 10 "$1"; }
  KIMLIKSIZ="$(kod "https://$ALAN/")"
  HAZIR_KOD="$(kod "https://$ALAN/readyz")"
  [[ "$KIMLIKSIZ" == "401" ]] || hata "Kimliksiz / isteği $KIMLIKSIZ döndü; 401 olmalı (yayın korumasız kalmış olabilir)."
  [[ "$HAZIR_KOD" == "200" ]] || uyari "/readyz $HAZIR_KOD döndü; 'docker compose logs mek' ve HAREZMI_BACKUP_* değerlerine bakın."
  bilgi "   Kimliksiz / → 401 ✓ · /readyz → $HAZIR_KOD ✓"
fi

if [[ "$CRON_KUR" == "1" ]]; then
  [[ "$(id -u)" == "0" ]] || hata "--cron için root gerekir: sudo ./deploy/yayina_al.sh --cron"
  YEDEK_KOMUT="cd $KOK && ${DC[*]}"
  cat > /etc/cron.d/harezmi-yedek <<CRON
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
# Her gün 03:15 şifreli yedek; her pazar 03:45 bütünlük doğrulaması (bozuksa çıkış 1).
15 3 * * * root $YEDEK_KOMUT exec -T mek python -m backend.app.backup --create >> /var/log/harezmi-yedek.log 2>&1
45 3 * * 0 root $YEDEK_KOMUT exec -T mek python -m backend.app.backup --verify >> /var/log/harezmi-yedek.log 2>&1
CRON
  chmod 644 /etc/cron.d/harezmi-yedek
  bilgi "Yedek cron'u kuruldu: /etc/cron.d/harezmi-yedek"
fi

cat <<OZET

Yayın açık: https://$ALAN
Giriş hesapları:   python -m deploy.kullanici_ekle --liste
Yeni test hesabı:  python -m deploy.kullanici_ekle <kullanici> --uygula
Günlükler:         docker compose --env-file $ENV_DOSYASI -f compose.pilot.yml -f deploy/compose.proxy.yml logs -f --tail=100
Yedek durumu:      docker compose --env-file $ENV_DOSYASI -f compose.pilot.yml exec -T mek python -m backend.app.backup --status
OZET
