"""KVKK veri işleme envanteri.

``/api/web/privacy`` aydınlatma özetini verir; bu modül aynı gerçeğin
**denetlenebilir** dökümünü üretir: hangi veri, hangi amaçla, hangi hukuki
dayanakla, ne kadar süre saklanır, nasıl imha edilir ve hangi kod yolu
işler. Saklama süreleri ortam değişkenlerinden okunur; böylece envanter
``.env.production`` ile çelişmez.

Girdiler koddaki gerçek davranışa bağlıdır:

* ``storage.purge_user_data`` -> kullanıcı silme (``DELETE /api/web/account``)
* ``storage.create_backup`` / ``HAREZMI_BACKUP_KEEP_DAYS`` -> yedek saklama
* ``web_router`` ses profili -> ``HAREZMI_VOICE_RETENTION_DAYS``
* ``commercial.activate_verified_payment`` -> ödeme olay kimliği (idempotency)
"""
from __future__ import annotations

import os
from collections.abc import Mapping

SAKLA_KULLANICI = 'Kullanıcı silene kadar (DELETE /api/web/account)'
SAKLA_MUHASEBE = '10 yıl (vergi/muhasebe mevzuatı; mali müşavir teyidi gerekir)'
AKTARIM_YOK = 'Yurt içi barındırma; üçüncü taraflara aktarım yapılmaz'


def _sayi(kaynak: Mapping[str, str], ad: str, varsayilan: int, alt: int = 1) -> int:
    try:
        return max(alt, int(kaynak.get(ad, varsayilan)))
    except (TypeError, ValueError):
        return varsayilan


def _metin(kaynak: Mapping[str, str], ad: str, varsayilan: str) -> str:
    return (kaynak.get(ad) or '').strip() or varsayilan


def ayarlar(env: Mapping[str, str] | None = None) -> dict:
    kaynak = os.environ if env is None else env
    return {
        'version': _metin(kaynak, 'HAREZMI_PRIVACY_VERSION', '2026-11-29'),
        'controller': _metin(kaynak, 'HAREZMI_PRIVACY_CONTROLLER', 'Harezmi MEK'),
        'contact': _metin(kaynak, 'HAREZMI_PRIVACY_CONTACT', 'kvkk@harezmi.com.tr'),
        'voice_days': _sayi(kaynak, 'HAREZMI_VOICE_RETENTION_DAYS', 180),
        'backup_days': _sayi(kaynak, 'HAREZMI_BACKUP_KEEP_DAYS', 30),
        'log_files': _sayi(kaynak, 'HAREZMI_LOG_BACKUP_COUNT', 7),
        'encryption': (_metin(kaynak, 'HAREZMI_BACKUP_ENCRYPTION', 'off')).lower(),
    }


def envanter(env: Mapping[str, str] | None = None) -> dict:
    """Veri işleme envanterini (kayıt listesi + özet) döndürür."""
    a = ayarlar(env)
    yedek_sifre = ('AES-256-GCM şifreli' if a['encryption'] == 'required'
                   else 'şifreleme kapalı (offsite hedefi bağlanmadan önce required yapın)')
    kayitlar = [
        {
            'kategori': 'hesap kimliği',
            'veri': 'Gateway kullanıcı kimliği (X-Harezmi-User), erişim onayı, rol etiketi',
            'amac': 'Oturum sahibini tanımak, pilot/yönetici erişimini sınırlamak',
            'dayanak': 'KVKK m.5/2-c (sözleşmenin ifası) ve m.5/2-f (meşru menfaat)',
            'saklama': SAKLA_KULLANICI,
            'imha': 'Kullanıcı silme talebiyle silinir; erişim kayıtları rotasyonla düşer',
            'kaynak': 'backend/app/commercial.py, backend/app/admin.py',
            'aktarim': AKTARIM_YOK,
        },
        {
            'kategori': 'proje/hesap verileri',
            'veri': 'Proje künyesi, mahal listeleri, tasarım girdileri, hesaplanmış sonuçlar',
            'amac': 'Mühendislik hesabının yürütülmesi, revizyon ve rapor üretimi',
            'dayanak': 'KVKK m.5/2-c (sözleşmenin ifası)',
            'saklama': SAKLA_KULLANICI,
            'imha': 'purge_user_data projeleri, sonuçları ve revizyonları siler',
            'kaynak': 'backend/app/storage.py, backend/app/web_router.py',
            'aktarim': AKTARIM_YOK,
        },
        {
            'kategori': 'yedekler',
            'veri': 'Yukarıdaki verilerin SQLite kopyası (+ müşteri IFC/glTF modelleri)',
            'amac': 'Veri kaybı ve geri yükleme tatbikatı',
            'dayanak': 'KVKK m.5/2-f (meşru menfaat: veri güvenliği)',
            'saklama': f"{a['backup_days']} gün (HAREZMI_BACKUP_KEEP_DAYS) · {yedek_sifre}",
            'imha': 'Tutma süresi dolan yedekler otomatik silinir (prune)',
            'kaynak': 'backend/app/storage.py, backend/app/backup.py',
            'aktarim': 'Offsite kopya yurt içi bağlı disk/NAS veya şifreli rclone hedefi',
        },
        {
            'kategori': 'kullanım ve rapor hakları',
            'veri': 'Dönem bazlı rapor hakkı sayaçları, plan ve kota bilgisi',
            'amac': 'Abonelik hakkının kötüye kullanımını önlemek, fatura dönemi sayımı',
            'dayanak': 'KVKK m.5/2-c (sözleşmenin ifası)',
            'saklama': 'Dönem (ay) + cari plan dönemi',
            'imha': 'Kullanıcı silme talebiyle birlikte silinir',
            'kaynak': 'backend/app/commercial.py',
            'aktarim': AKTARIM_YOK,
        },
        {
            'kategori': 'ödeme olay kimliği',
            'veri': 'event_id, user_id, abonelik bitiş tarihi, tutar (kuruş)',
            'amac': 'Ödeme idempotency denetimi ve muhasebe kaydı',
            'dayanak': 'KVKK m.5/2-a (kanunda öngörülmüş olması) · m.5/2-c',
            'saklama': SAKLA_MUHASEBE,
            'imha': 'Yasal saklama süresi sonunda silinir; kullanıcı silme talebi ödeme kaydını silmez',
            'kaynak': 'backend/app/payments.py, backend/app/payment_adapters.py',
            'aktarim': 'Ödeme sağlayıcısı (yalnızca olay verisi)',
        },
        {
            'kategori': 'isteğe bağlı ses profili',
            'veri': 'Hafif ses izi (biyometrik sertifika değildir)',
            'amac': 'Asistan uçlarında konuşmacı doğrulama',
            'dayanak': 'KVKK m.5/1 (açık rıza); üretimde onay zorunlu',
            'saklama': f"{a['voice_days']} gün (HAREZMI_VOICE_RETENTION_DAYS)",
            'imha': 'DELETE /api/web/assistant/voice veya süre sonu temizliği',
            'kaynak': 'backend/app/web_router.py, backend/app/voice_auth.py',
            'aktarim': AKTARIM_YOK,
        },
        {
            'kategori': 'işlem günlükleri',
            'veri': 'HTTP durum kodları, süre, modül adı (istek gövdesi ve dosya içeriği tutulmaz)',
            'amac': 'Hata ayıklama ve güvenlik izleme',
            'dayanak': 'KVKK m.5/2-f (meşru menfaat)',
            'saklama': f"{a['log_files']} dosya rotasyonu (HAREZMI_LOG_BACKUP_COUNT)",
            'imha': 'Rotasyon sınırını aşan günlük dosyaları silinir',
            'kaynak': 'backend/app/observability.py',
            'aktarim': AKTARIM_YOK,
        },
    ]
    return {
        'version': a['version'],
        'controller': a['controller'],
        'contact': a['contact'],
        'kayitlar': kayitlar,
        'ozet': {'kategori': len(kayitlar),
                 'acik_riza_gereken': sum(1 for k in kayitlar if 'açık rıza' in k['dayanak']),
                 'aktarim_var': sum(1 for k in kayitlar if k['aktarim'] != AKTARIM_YOK)},
        'basvuru': (f'Veri sahibi başvuruları {a["contact"]} adresine yapılır; silme talebi '
                    'DELETE /api/web/account ucuyla işlenir (X-Harezmi-Confirm: DELETE-MY-DATA).'),
        'ihla': 'Veri ihlali tespitinde 72 saat içinde Kurum’a bildirim planı uygulanır (YAYIN_OPERASYON.md §8).',
    }
