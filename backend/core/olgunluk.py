"""
Araç olgunluk etiketi — A1 iş kolu.
Hiçbir araç etiketsiz kalmayacak. Etiket, rapora ve arayüze yansır.
"""

OLGUNLUK_SEVIYELERI = {
    "taslak": {
        "etiket": "Taslak",
        "renk": "#d97706",  # amber
        "uyari": "Bu hesap akışı geliştirme aşamasındadır. Sonuçlar mühendislik kararı için tek başına kullanılamaz.",
    },
    "kaynak_kontrolu_bekliyor": {
        "etiket": "Kaynak kontrolü bekliyor",
        "renk": "#2563eb",  # blue
        "uyari": "Formül ve standart referansı yazıldı; mühendis doğrulaması tamamlanmadı.",
    },
    "uzman_onayli": {
        "etiket": "Uzman onaylı",
        "renk": "#16a34a",  # green
        "uyari": "V&V tamamlandı, referans örnekler geçti, mühendis onayladı.",
    },
}

def etiket_al(arac_id: str, sema: dict) -> dict:
    """Araç şemasından olgunluk etiketini döndürür."""
    arac = next((a for a in sema["araclar"] if a["id"] == arac_id), None)
    if arac is None:
        raise KeyError(f"Araç şemada yok: {arac_id}")
    seviye = arac.get("olgunluk", "taslak")  # varsayılan: taslak (güvenli taraf)
    return {"arac_id": arac_id, **OLGUNLUK_SEVIYELERI[seviye]}

SORUMLULUK_IBARESI = (
    "Bu rapor, Harezmi Jarvis tarafından danışman niteliğinde üretilmiştir. "
    "Nihai mühendislik sorumluluğu proje müellifi mühendistedir. "
    "Olgunluk etiketi 'uzman onaylı' olmayan hesaplar için bağımsız doğrulama gerekir."
)