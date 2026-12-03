"""Yayın katmanı için basic-auth hesabı ekler, listeler veya kaldırır.

Caddy, hesapları ``deploy/Caddyfile`` içindeki ``{$HAREZMI_BASIC_AUTH*}``
değişkenlerinden okur; değerler ``.env.production`` dosyasında durur. Bu betik
parolayı üretir, bcrypt özetini çıkarır ve doğru yuvaya yazar.

Kullanım (depo kökünde)::

    python -m deploy.kullanici_ekle <kullanici>          # hesap ekle
    python -m deploy.kullanici_ekle --liste              # hesapları listele
    python -m deploy.kullanici_ekle --sil <kullanici>    # hesabı kaldır

Önemli: Compose env dosyasındaki değerleri ``${VAR}`` gibi yorumlar. bcrypt
özetleri ``$2a$14$...`` biçiminde olduğu için her ``$`` karakteri ``$$`` olarak
yazılmalıdır; aksi halde Compose ``$k`` gibi parçaları siler ve giriş hep
401 döner. Bu betik kaçışı kendisi uygular.
"""
from __future__ import annotations

import argparse
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJE_KOK = Path(__file__).resolve().parents[1]
VARSAYILAN_ENV = PROJE_KOK / ".env.production"
YUVA_ADLARI = ("HAREZMI_BASIC_AUTH",) + tuple(
    f"HAREZMI_BASIC_AUTH_{sira}" for sira in range(2, 7)
)
KULLANICI_DESENI = re.compile(r"^[a-z0-9][a-z0-9._-]{1,31}$")
CADDY_IMGE = "caddy:2.10-alpine"
UYGULA_KOMUTU = (
    "docker", "compose", "--env-file", ".env.production",
    "-f", "compose.pilot.yml", "-f", "deploy/compose.proxy.yml",
    "up", "-d", "caddy",
)


class HesapHatasi(RuntimeError):
    """Kullanıcıya gösterilecek, beklenen hata."""


def parola_uret(uzunluk: int = 20) -> str:
    """Komut geçmişinde/panoda sorun çıkarmayan güçlü parola."""
    return secrets.token_urlsafe(uzunluk)[:uzunluk]


def _caddy_binary(ipucu: str | None) -> str | None:
    for aday in (ipucu, os.environ.get("HAREZMI_CADDY_BIN"), "caddy"):
        if aday and shutil.which(aday):
            return shutil.which(aday)
    return None


def bcrypt_ozeti(parola: str, caddy_yolu: str | None = None) -> str:
    """bcrypt özeti üretir: önce Python modülü, sonra caddy ikilisi/imajı."""
    try:  # pragma: no cover - kurulu değilse yedek yollar denenir
        import bcrypt  # type: ignore

        return bcrypt.hashpw(parola.encode("utf-8"), bcrypt.gensalt(rounds=14)).decode("ascii")
    except Exception:
        pass

    ikili = _caddy_binary(caddy_yolu)
    komut = [ikili, "hash-password"] if ikili else [
        "docker", "run", "--rm", "-i", CADDY_IMGE, "caddy", "hash-password",
    ]
    try:
        sonuc = subprocess.run(
            komut, input=parola + "\n", capture_output=True, text=True, timeout=180,
        )
    except FileNotFoundError as hata:
        raise HesapHatasi(
            "bcrypt üretilemedi: ne 'bcrypt' modülü ne de caddy ikilisi/Docker "
            "bulundu. 'pip install bcrypt' kurun veya Docker'ı açın."
        ) from hata
    ozet = (sonuc.stdout or "").strip().splitlines()
    if sonuc.returncode != 0 or not ozet:
        raise HesapHatasi(
            "bcrypt üretilemedi (caddy hash-password): "
            + ((sonuc.stderr or "").strip() or f"çıkış kodu {sonuc.returncode}")
        )
    return ozet[-1].strip()


def env_oku(yol: Path) -> list[str]:
    if not yol.exists():
        raise HesapHatasi(
            f"{yol} bulunamadı. Önce: cp .env.production.example .env.production"
        )
    return yol.read_text(encoding="utf-8").splitlines()


def env_yaz(yol: Path, satirlar: list[str]) -> None:
    """Dosyayı atomik ve 600 izinleriyle yazar (sırlar dünyaya okunmaz)."""
    metin = "\n".join(satirlar).rstrip("\n") + "\n"
    tanitici, gecici = tempfile.mkstemp(dir=str(yol.parent), prefix=".env.", suffix=".tmp")
    try:
        with os.fdopen(tanitici, "w", encoding="utf-8", newline="\n") as dosya:
            dosya.write(metin)
        if os.name == "posix":
            os.chmod(gecici, 0o600)
        os.replace(gecici, yol)
    except BaseException:
        Path(gecici).unlink(missing_ok=True)
        raise


def _deger(satir: str) -> str:
    return satir.split("=", 1)[1].strip() if "=" in satir else ""


def hesaplar(satirlar: list[str]) -> list[tuple[str, str]]:
    """[(yuva, kullanici), ...] — yalnızca etkin (yorum olmayan) satırlar."""
    bulunan: list[tuple[str, str]] = []
    for satir in satirlar:
        temiz = satir.strip()
        if temiz.startswith("#") or "=" not in temiz:
            continue
        ad, deger = temiz.split("=", 1)
        if ad.strip() in YUVA_ADLARI and deger.strip():
            bulunan.append((ad.strip(), deger.strip().split()[0]))
    return bulunan


def _yuvayi_bul(satirlar: list[str]) -> str:
    for yuva in YUVA_ADLARI:
        if not any(
            satir.strip().startswith(f"{yuva}=") and _deger(satir.strip())
            for satir in satirlar
        ):
            return yuva
    raise HesapHatasi(
        f"Boş yuva kalmadı ({len(YUVA_ADLARI)} hesap). Kullanılmayan bir hesabı "
        "'--sil' ile kaldırın veya deploy/Caddyfile içine yeni yuva ekleyin."
    )


def _satiri_yaz(satirlar: list[str], yuva: str, deger: str) -> None:
    """Yuva satırını yerinde günceller; hiç yoksa sona ekler."""
    for sira, satir in enumerate(satirlar):
        temiz = satir.strip()
        if temiz.startswith(f"{yuva}=") or temiz.startswith(f"# {yuva}="):
            satirlar[sira] = f"{yuva}={deger}" if deger else f"# {yuva}="
            return
    satirlar.append(f"{yuva}={deger}")


def hesap_ekle(env_yolu: Path, kullanici: str, parola: str | None,
               caddy_yolu: str | None) -> tuple[str, str]:
    if not KULLANICI_DESENI.match(kullanici):
        raise HesapHatasi(
            "Kullanıcı adı 2-32 karakter olmalı; yalnızca küçük harf, rakam ve "
            ". _ - kullanılabilir (boşluk ve büyük harf yok)."
        )
    satirlar = env_oku(env_yolu)
    if any(ad == kullanici for _, ad in hesaplar(satirlar)):
        raise HesapHatasi(
            f"'{kullanici}' hesabı zaten var. Parolayı yenilemek için önce "
            f"'python -m deploy.kullanici_ekle --sil {kullanici}' çalıştırın."
        )
    parola = parola or parola_uret()
    yuva = _yuvayi_bul(satirlar)
    ozet = bcrypt_ozeti(parola, caddy_yolu)
    # Compose env dosyasındaki $ karakterlerini yorumlar: $$ olarak kaçır.
    _satiri_yaz(satirlar, yuva, f"{kullanici} {ozet.replace('$', '$$')}")
    env_yaz(env_yolu, satirlar)
    return yuva, parola


def hesap_sil(env_yolu: Path, kullanici: str) -> str:
    satirlar = env_oku(env_yolu)
    for yuva, ad in hesaplar(satirlar):
        if ad == kullanici:
            _satiri_yaz(satirlar, yuva, "")
            env_yaz(env_yolu, satirlar)
            return yuva
    raise HesapHatasi(f"'{kullanici}' hesabı bulunamadı.")


def hesap_listele(env_yolu: Path, adminler: set[str]) -> None:
    kayitlar = hesaplar(env_oku(env_yolu))
    if not kayitlar:
        print("Tanımlı hesap yok: yayında kimse giriş yapamaz.")
        return
    print(f"{env_yolu.name} içindeki hesaplar ({len(kayitlar)}/{len(YUVA_ADLARI)} yuva):")
    for yuva, ad in kayitlar:
        rol = "yönetici" if ad in adminler else "kullanıcı"
        print(f"  {yuva:<26} {ad:<20} {rol}")


def _adminler(env_yolu: Path) -> set[str]:
    try:
        satirlar = env_yolu.read_text(encoding="utf-8").splitlines()
    except OSError:
        return set()
    for satir in satirlar:
        temiz = satir.strip()
        if temiz.startswith("MEK_ADMIN_USERS="):
            return {ad.strip() for ad in _deger(temiz).split(",") if ad.strip()}
    return set()


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(
        description="Harezmi MEK yayın hesaplarını (Caddy basic auth) yönetir.",
    )
    ayristirici.add_argument("kullanici", nargs="?", help="Eklenecek kullanıcı adı")
    ayristirici.add_argument("--env-file", default=str(VARSAYILAN_ENV),
                             help="Ortam dosyası (varsayılan: .env.production)")
    ayristirici.add_argument("--parola", help="Parola (verilmezse güçlü parola üretilir)")
    ayristirici.add_argument("--caddy", help="caddy ikilisinin yolu (bcrypt için)")
    ayristirici.add_argument("--liste", action="store_true", help="Hesapları listele")
    ayristirici.add_argument("--sil", metavar="KULLANICI", help="Hesabı kaldır")
    ayristirici.add_argument("--uygula", action="store_true",
                             help="Caddy konteynerini yeni hesaplarla yeniden başlat")
    args = ayristirici.parse_args(argv)
    env_yolu = Path(args.env_file).resolve()

    try:
        if args.liste:
            hesap_listele(env_yolu, _adminler(env_yolu))
            return 0
        if args.sil:
            yuva = hesap_sil(env_yolu, args.sil)
            print(f"'{args.sil}' hesabı kaldırıldı ({yuva} boşaltıldı).")
        else:
            if not args.kullanici:
                ayristirici.print_help()
                return 2
            yuva, parola = hesap_ekle(env_yolu, args.kullanici, args.parola, args.caddy)
            print(f"Hesap eklendi: {args.kullanici}  (yuva: {yuva})")
            print(f"Parola: {parola}")
            print("Parola yalnızca şimdi görünür; parola yöneticisine kaydedin.")
            if args.kullanici not in _adminler(env_yolu):
                print("Not: hesap MEK_ADMIN_USERS içinde değil, /admin kapalı kalır.")
    except HesapHatasi as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1

    komut = " ".join(UYGULA_KOMUTU)
    if args.uygula:
        print(f"Uygulanıyor: {komut}")
        return subprocess.call(list(UYGULA_KOMUTU), cwd=str(PROJE_KOK))
    print(f"Etkinleştirmek için: {komut}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
